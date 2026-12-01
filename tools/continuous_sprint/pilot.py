#!/usr/bin/env python3
"""Local, fail-closed production pilot. No canonical writes or automatic uploads."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

import runner

HERE = Path(__file__).resolve().parent
OWNERS = {
    "magic": ("FASA7907", "sources/manifests/MitS.yml"),
    "augmentation": ("FASA7126", "sources/manifests/M&M.yml"),
}


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, text=True,
        capture_output=True, timeout=30,
    ).stdout.strip()


def snapshot(repo):
    """Require a clean checkout of the operator's fetched main ref."""
    head = git(repo, "rev-parse", "HEAD")
    fetched = git(repo, "rev-parse", "refs/remotes/origin/main")
    if head != fetched:
        raise ValueError("checkout_not_at_fetched_main")
    if git(repo, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("canonical_checkout_dirty")
    return head


def blob(data):
    return hashlib.sha1(
        f"blob {len(data)}\0".encode("ascii") + data
    ).hexdigest()


def load_plan(path):
    jobs = runner.load_queue(path)
    for job in jobs:
        if OWNERS.get(job["shard"]) != (job["catalog_number"], job["manifest"]):
            raise ValueError("pilot_owner_or_manifest_mismatch")
        if not re.fullmatch(r"[0-9a-f]{40}", job.get("manifest_blob", "")):
            raise ValueError("missing_exact_manifest_pin")
        if job.get("mode") not in {"probe", "draft"}:
            raise ValueError("unknown_pilot_mode")
        if job["mode"] == "draft" and not job["original_pdf_pages"]:
            raise ValueError("draft_requires_page_mapping")
    return jobs


def pin(repo, head, job):
    data = (repo / job["manifest"]).read_bytes()
    observed = blob(data)
    tree_blob = git(repo, "rev-parse", f"{head}:{job['manifest']}")
    if observed != tree_blob or observed != job["manifest_blob"]:
        raise ValueError("manifest_changed_owner_requalification_required")
    return observed


def qualify(repo, head, source_dir, job):
    """Actually invoke the existing source verifier, not just compare metadata."""
    began = time.monotonic()
    result = {
        "id": job["id"], "shard": job["shard"], "mode": job["mode"],
        "checkout_commit": head, "canonical_records_accepted": 0,
        "globally_authorized_pages": 0,
    }
    try:
        result["manifest_blob"] = pin(repo, head, job)
        manifest = repo / job["manifest"]
        digest = runner.original_hash(manifest)
        pdf = runner.original_pdf(source_dir, job["catalog_number"], digest)
        result["source_sha256"] = digest
        result["source_bytes"] = pdf.stat().st_size
        result["acquisition_seconds"] = round(time.monotonic() - began, 3)
        start_verify = time.monotonic()
        result["actual_verify_source"] = runner.verify_source(repo, pdf, manifest)
        result["verification_seconds"] = round(time.monotonic() - start_verify, 3)
        if job["mode"] == "draft":
            import fitz
            with fitz.open(pdf) as doc:
                if max(job["original_pdf_pages"]) > len(doc):
                    raise ValueError("original_pdf_page_out_of_range")
        if snapshot(repo) != head:
            raise ValueError("checkout_changed_during_qualification")
        pin(repo, head, job)
        result["status"] = (
            "source_verified_probe_only" if job["mode"] == "probe"
            else "source_verified_draft_candidate"
        )
    except Exception as exc:
        result["status"] = "blocked"
        result["reason"] = str(exc)[:500]
    result["elapsed_seconds"] = round(time.monotonic() - began, 3)
    return result


def fingerprint(job):
    # Stable across unrelated commits; changed job definitions/pins require
    # deliberate owner requalification, not automatic retry of an old attempt.
    return hashlib.sha256(json.dumps(
        job, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as f:
        staged = Path(f.name)
        json.dump(value, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    try:
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


@contextmanager
def exclusive(root):
    """Single local supervisor; an abandoned lock is never auto-stolen."""
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".pilot.lock"
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(str(os.getpid()) + "\n")
        yield
    finally:
        lock.unlink(missing_ok=True)


def inventory(folder):
    records = []
    for path in sorted(folder.glob("*")):
        if path.is_symlink():
            raise ValueError("symlink_in_draft_output")
        if path.is_file() and (path.name == "report.md" or path.suffix == ".yml"):
            data = path.read_bytes()
            records.append({"file": path.name, "bytes": len(data),
                            "sha256": hashlib.sha256(data).hexdigest()})
    return records


def execute_candidate(repo, head, source_dir, root, job, proof, codex):
    if proof.get("status") != "source_verified_draft_candidate":
        return proof
    if job["mode"] != "draft":
        raise ValueError("probe_cannot_execute")
    if (proof.get("id") != job["id"] or proof.get("mode") != "draft"
            or proof.get("checkout_commit") != head
            or proof.get("manifest_blob") != job["manifest_blob"]
            or proof.get("actual_verify_source", {}).get("status") != "source_pdf_hash_verified"):
        raise ValueError("draft_proof_identity_mismatch")
    if snapshot(repo) != head:
        raise ValueError("checkout_changed_before_draft")
    pin(repo, head, job)
    attempt = root / "attempts" / job["id"] / fingerprint(job)
    try:
        attempt.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        # A crash or earlier block is not permission to replay the same job.
        return {**proof, "status": "already_attempted_reconcile_first",
                "attempt": str(attempt), "receipt_exists": (attempt / "receipt.json").is_file()}
    receipt = {**proof, "attempt": str(attempt), "status": "draft_started",
               "job_fingerprint": fingerprint(job), "publication_authorized": False,
               "independent_acceptance": False}
    write_json(attempt / "receipt.json", receipt)
    start = time.monotonic()
    try:
        outcome = runner.process(job, repo, source_dir, attempt, codex)
        receipt["runner_result"] = outcome
        receipt["draft_pipeline_seconds"] = round(time.monotonic() - start, 3)
        if snapshot(repo) != head:
            raise ValueError("checkout_changed_after_draft")
        pin(repo, head, job)
        status = outcome.get("status")
        if status not in {"proposal_prepared", "review_only", "blocked"}:
            raise ValueError("unexpected_draft_runner_status")
        if status != "blocked" and outcome.get("actual_verify_source", {}).get("status") != "source_pdf_hash_verified":
            raise ValueError("draft_runner_source_verification_missing")
        receipt["status"] = {
            "proposal_prepared": "draft_awaiting_independent_owner_review",
            "review_only": "review_only_awaiting_owner_disposition",
            "blocked": "blocked",
        }[status]
        receipt["files"] = inventory(attempt / job["id"])
        if status == "proposal_prepared" and not any(
            item["file"].endswith(".yml") for item in receipt["files"]
        ):
            raise ValueError("missing_draft_yaml")
        if status != "blocked" and not any(
            item["file"] == "report.md" for item in receipt["files"]
        ):
            raise ValueError("missing_draft_report")
    except Exception as exc:
        receipt["status"] = "blocked_needs_reconciliation"
        receipt["reason"] = str(exc)[:500]
    receipt["draft_pipeline_seconds"] = round(time.monotonic() - start, 3)
    # Do not use a runner result to infer canonical acceptance or page credit.
    receipt["canonical_records_accepted"] = 0
    receipt["globally_authorized_pages"] = 0
    write_json(attempt / "receipt.json", receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--results-dir", required=True, type=Path)
    parser.add_argument("--plan", type=Path, default=HERE / "pilot_queue.json")
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--execute", action="store_true",
                        help="Opt in to one local draft pass after actual source verification")
    args = parser.parse_args()
    repo, sources, root = (p.resolve() for p in
                           (args.repo, args.source_dir, args.results_dir))
    if repo == root or repo in root.parents or root in repo.parents:
        parser.error("results-dir must be separate from the canonical checkout")
    if root == sources or sources in root.parents or root in sources.parents:
        parser.error("results-dir must be separate from the original PDF mirror")
    head = snapshot(repo)
    jobs = load_plan(args.plan)

    def run_pass():
        for job in jobs:
            proof = qualify(repo, head, sources, job)
            if args.execute and job["mode"] == "draft":
                proof = execute_candidate(repo, head, sources, root,
                                          job, proof, args.codex)
            print(json.dumps(proof, sort_keys=True, ensure_ascii=False), flush=True)

    if args.execute:
        with exclusive(root):
            run_pass()
    else:
        run_pass()  # No status mutations for a readiness check.


if __name__ == "__main__":
    main()
