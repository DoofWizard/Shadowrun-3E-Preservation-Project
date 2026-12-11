#!/usr/bin/env python3
"""FASA7909 Orange project-profile receipt; never a source-ingestion receipt."""
import argparse
import hashlib
import json
from pathlib import Path
import re

DESTINATION = "docs/ingestion/matrix-orange-trigger-step-project-override.json"
BASELINE_PATH = "rules/matrix/matrix-security-sheaf-generation-p112-115.yml"
BASELINE_BLOB = "5aa06f80dc45526188625c9b55ec6d67ec26aa59"
CANDIDATE_SHA = "ecb192ed3fe7fcae731a4a105a0bb243c0daa376513c50f7c421df3a4c3ec165"
REVIEW_SHA = "7b6a7c13cdefa9ae13ab608016dc891dcf6617b3eb68289c767d8e3acd804579"
PROTOCOL = "sr3-matrix-orange-project-profile/v1"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()

def prepare(baseline, candidate, evidence, destination):
    if destination != DESTINATION:
        raise ValueError("not_exact_project_profile_path")
    if blob(baseline) != BASELINE_BLOB:
        raise ValueError("source_baseline_changed")
    if sha(evidence) != REVIEW_SHA:
        raise ValueError("missing_or_changed_owner_decision_evidence")
    if sha(candidate) != CANDIDATE_SHA:
        raise ValueError("project_profile_bytes_changed")
    return {
        "protocol": PROTOCOL, "status": "project_profile_preflight_passed",
        "destination": DESTINATION, "baseline_path": BASELINE_PATH,
        "baseline_blob": BASELINE_BLOB, "candidate_sha256": sha(candidate),
        "evidence_sha256": sha(evidence), "expected_blob_sha": blob(candidate),
        "new_printed_pages": 0, "formal_source_acceptance": False,
        "engine_verified": False,
    }

def confirm(plan, baseline, candidate, evidence, destination, readback,
            readback_baseline, commit_sha, readback_path):
    expected = prepare(baseline, candidate, evidence, destination)
    if plan != expected:
        raise ValueError("missing_or_changed_exact_preflight")
    if not re.fullmatch(r"[a-f0-9]{40}", commit_sha):
        raise ValueError("invalid_readback_commit")
    if readback_path != DESTINATION or readback != candidate:
        raise ValueError("project_profile_readback_mismatch")
    if readback_baseline != baseline:
        raise ValueError("source_baseline_changed_at_readback")
    return {**expected, "status": "project_profile_readback_verified",
            "commit_sha": commit_sha, "readback_blob_sha": blob(readback)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="operation", required=True)
    for op in ("prepare", "confirm"):
        sub = subs.add_parser(op)
        for name in ("baseline", "candidate", "evidence"):
            sub.add_argument(name, type=Path)
        sub.add_argument("destination")
        if op == "confirm":
            for name in ("plan", "readback", "readback_baseline"):
                sub.add_argument(name, type=Path)
            sub.add_argument("commit")
            sub.add_argument("readback_path")
    args = parser.parse_args()
    try:
        inputs = (args.baseline.read_bytes(), args.candidate.read_bytes(),
                  args.evidence.read_bytes(), args.destination)
        if args.operation == "prepare":
            out = prepare(*inputs)
        else:
            out = confirm(json.loads(args.plan.read_bytes()), *inputs,
                          args.readback.read_bytes(), args.readback_baseline.read_bytes(),
                          args.commit, args.readback_path)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc) if isinstance(exc, ValueError) else "missing_input"}))
        return 1
    print(json.dumps(out, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
