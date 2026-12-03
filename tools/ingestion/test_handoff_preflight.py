import hashlib
import tempfile
import unittest
from pathlib import Path

from handoff_preflight import check, chronology, interval


def source(key, when, basis="publisher_release", edition="SR3"):
    return {"printing_id": key, "date": when, "date_basis": basis,
            "edition": edition, "evidence": "publisher credits fixture", "folio": "5"}


class ChronologyTests(unittest.TestCase):
    def test_verified_later_same_scope(self):
        self.assertEqual(chronology({"relation": "revision_same_scope",
            "left": source("old", "1998"), "right": source("new", "2000")}), "right_newer_candidate")

    def test_same_year_no_inferred_order(self):
        self.assertEqual(chronology({"relation": "revision_same_scope",
            "left": source("old", "2000"), "right": source("new", "2000-09")}), "unresolved")

    def test_same_printing_conflict(self):
        self.assertEqual(chronology({"relation": "revision_same_scope",
            "left": source("same", "2000"), "right": source("same", "2005")}), "unresolved")

    def test_optional_stays_narrow(self):
        self.assertEqual(chronology({"relation": "optional"}), "scope_specific_review")

    def test_copyright_only_does_not_rank(self):
        self.assertEqual(chronology({"relation": "revision_same_scope",
            "left": source("old", "1998"), "right": source("new", "2000", "copyright")}), "unresolved")

    def test_cross_edition_does_not_autopromote(self):
        self.assertEqual(chronology({"relation": "revision_same_scope",
            "left": source("old", "2000"), "right": source("new", "2005", edition="SR4")}), "edition_review")

    def test_invalid_date(self):
        self.assertIsNone(interval("1999-02-29"))


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        body = b"synthetic test artifact only"
        (self.root / "proof").write_bytes(body)
        self.evidence = {"path": "proof", "sha256": hashlib.sha256(body).hexdigest()}
        self.item = {"scope_id": "fixture", "next_action": "review exact candidate",
            "next_phase": "registered", "publication_authority": "confirmed",
            "stages": {"extracted": "verified", "registered": "open",
                       "accepted": "open", "playtested": "open"},
            "source": {"catalog": "FIXTURE", "edition": "SR3", "printing_id": "A",
                       "printed_folio": "unnumbered", "pdf_folio": 128},
            "owners": {"publisher": "combat", "reviewer": "acceptance", "next_owner": "combat"},
            "evidence": {"source_or_verified_page_bundle": self.evidence}}

    def test_ready_is_not_acceptance(self):
        r = check(self.item, self.root)
        self.assertEqual(r["status"], "logistics_checked")
        self.assertFalse(r["acceptance_or_authority_granted"])

    def test_missing_receipts_only_hold_acceptance(self):
        self.item["next_phase"] = "accepted"
        r = check(self.item, self.root)
        self.assertEqual(r["blockers"], ["missing exact prewrite", "missing exact confirm", "missing exact index"])

    def test_recipient_missing_bytes(self):
        (self.root / "proof").unlink()
        self.assertIn("inaccessible: source_or_verified_page_bundle", check(self.item, self.root)["blockers"])

    def test_wrong_bytes(self):
        (self.root / "proof").write_bytes(b"different")
        self.assertIn("hash mismatch: source_or_verified_page_bundle", check(self.item, self.root)["blockers"])

    def test_no_implicit_publication_authority(self):
        self.item["publication_authority"] = "pending"
        self.assertIn("existing publication authority not confirmed", check(self.item, self.root)["blockers"])

    def test_cannot_self_review(self):
        self.item["owners"]["reviewer"] = "combat"
        self.assertIn("publisher and independent reviewer must differ", check(self.item, self.root)["blockers"])

    def test_cannot_use_absolute_path(self):
        self.evidence["path"] = str(self.root / "proof")
        self.assertIn("inaccessible: source_or_verified_page_bundle", check(self.item, self.root)["blockers"])


if __name__ == "__main__":
    unittest.main()
