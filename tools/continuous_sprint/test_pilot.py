"""Production pilot tests using synthetic source bytes; no actual PDFs or Codex."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import pilot


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.src = self.root / "pdfs"
        self.src.mkdir()
        self.results = self.root / "results"
        self.pdf = self.src / "FASA7907-original.pdf"
        self.pdf.write_bytes(b"synthetic test original")
        self.manifest = self.repo / "sources/manifests/MitS.yml"
        self.manifest.parent.mkdir(parents=True)
        self.manifest.write_text("source_pdf_sha256: " +
                                 hashlib.sha256(self.pdf.read_bytes()).hexdigest() + "\n")
        gate = self.repo / "tools/ingestion/preservation_method.py"
        gate.parent.mkdir(parents=True)
        gate.write_text('import json\nprint(json.dumps({"status":"source_pdf_hash_verified"}))\n')
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Pilot Tests")
        self.git("config", "user.email", "pilot@example.invalid")
        self.git("add", ".")
        self.git("commit", "-m", "synthetic fixture")
        self.head = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", self.head)
        self.job = {
            "id": "magic-synthetic-probe", "shard": "magic",
            "catalog_number": "FASA7907", "manifest": "sources/manifests/MitS.yml",
            "manifest_blob": pilot.blob(self.manifest.read_bytes()),
            "mode": "probe", "section": "synthetic probe only",
            "original_printed_pages": "probe", "original_pdf_pages": [],
        }

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args],
                              capture_output=True, text=True, check=True).stdout.strip()

    def test_probes_run_verifier_without_result_mutation(self):
        self.assertEqual(pilot.snapshot(self.repo), self.head)
        result = pilot.qualify(self.repo, self.head, self.src, self.job)
        self.assertEqual(result["status"], "source_verified_probe_only")
        self.assertEqual(result["actual_verify_source"]["status"], "source_pdf_hash_verified")
        self.assertEqual(result["canonical_records_accepted"], 0)
        self.assertFalse(self.results.exists())

    def test_changed_pin_blocks(self):
        result = pilot.qualify(self.repo, self.head, self.src,
                               {**self.job, "manifest_blob": "0" * 40})
        self.assertEqual(result["status"], "blocked")
        self.assertIn("owner_requalification", result["reason"])

    def test_corrupt_original_blocks(self):
        self.pdf.write_bytes(b"changed original")
        result = pilot.qualify(self.repo, self.head, self.src, self.job)
        self.assertEqual(result["status"], "blocked")
        self.assertNotIn("actual_verify_source", result)

    def test_dirty_checkout_rejected(self):
        self.manifest.write_text("changed")
        with self.assertRaisesRegex(ValueError, "canonical_checkout_dirty"):
            pilot.snapshot(self.repo)

    def test_fetched_head_mismatch_rejected(self):
        self.git("commit", "--allow-empty", "-m", "local divergence")
        with self.assertRaisesRegex(ValueError, "checkout_not_at_fetched_main"):
            pilot.snapshot(self.repo)

    def test_source_probe_never_enters_draft_runner(self):
        proof = pilot.qualify(self.repo, self.head, self.src, self.job)
        with patch.object(pilot.runner, "process") as run:
            self.assertEqual(pilot.execute_candidate(
                self.repo, self.head, self.src, self.results, self.job, proof, "codex"
            ), proof)
            run.assert_not_called()

    def test_draft_receipt_and_duplicate_prevention(self):
        job = {**self.job, "mode": "draft", "original_pdf_pages": [1],
               "id": "magic-synthetic-draft", "original_printed_pages": "1"}
        proof = {**pilot.qualify(self.repo, self.head, self.src, self.job),
                 "id": job["id"], "mode": "draft",
                 "status": "source_verified_draft_candidate"}
        def fake_process(job, repo, source_dir, dest, codex):
            folder = dest / job["id"]
            folder.mkdir()
            (folder / "report.md").write_text("Synthetic proposal")
            (folder / "rule.yml").write_text("id: synthetic")
            return {"status": "proposal_prepared", "canonical_records_accepted": 99,
                    "actual_verify_source": {"status": "source_pdf_hash_verified"}}
        with patch.object(pilot.runner, "process", side_effect=fake_process) as run:
            result = pilot.execute_candidate(self.repo, self.head, self.src,
                                             self.results, job, proof, "codex")
            self.assertEqual(result["status"], "draft_awaiting_independent_owner_review")
            self.assertEqual(result["canonical_records_accepted"], 0)
            self.assertFalse(result["publication_authorized"])
            self.assertEqual(len(result["files"]), 2)
            self.assertTrue(Path(result["attempt"], "receipt.json").exists())
            again = pilot.execute_candidate(self.repo, self.head, self.src,
                                            self.results, job, proof, "codex")
            self.assertEqual(again["status"], "already_attempted_reconcile_first")
            self.assertEqual(run.call_count, 1)

    def test_lock_rejects_second_supervisor(self):
        with pilot.exclusive(self.results):
            with self.assertRaises(FileExistsError):
                with pilot.exclusive(self.results):
                    self.fail("duplicate supervisor entered")
        self.assertFalse((self.results / ".pilot.lock").exists())

    def test_seed_plan_only_approved_source_owners(self):
        jobs = pilot.load_plan(pilot.HERE / "pilot_queue.json")
        self.assertEqual({j["shard"] for j in jobs}, {"magic", "augmentation"})
        self.assertEqual(next(j for j in jobs if j["shard"] == "magic")["mode"], "probe")

    def test_invalid_owner_manifest_pair_rejected(self):
        plan = self.root / "plan.json"
        plan.write_text(json.dumps({"version": 1, "jobs": [
            {**self.job, "manifest": "sources/manifests/M&M.yml"}
        ]}))
        with self.assertRaisesRegex(ValueError, "pilot_owner_or_manifest_mismatch"):
            pilot.load_plan(plan)


if __name__ == "__main__":
    unittest.main()
