from unittest import TestCase, mock
import matrix_project_profile_gate as gate

class MatrixProjectProfileTests(TestCase):
    def setUp(self):
        self.baseline = b"archive"
        self.candidate = b"owner-reviewed game profile"
        self.evidence = b"private evidence"
        p = mock.patch.multiple(gate, BASELINE_BLOB=gate.blob(self.baseline),
                                  CANDIDATE_SHA=gate.sha(self.candidate),
                                  REVIEW_SHA=gate.sha(self.evidence))
        p.start()
        self.addCleanup(p.stop)
        self.inputs = (self.baseline, self.candidate, self.evidence, gate.DESTINATION)

    def test_exact_prepare_is_not_source_acceptance(self):
        p = gate.prepare(*self.inputs)
        self.assertEqual(("project_profile_preflight_passed", 0, False, False),
                         (p["status"], p["new_printed_pages"], p["formal_source_acceptance"], p["engine_verified"]))
        self.assertNotEqual("sr3-gate/v1", p["protocol"])

    def test_rejects_changed_path_archive_decision_candidate(self):
        for i, label in enumerate(("baseline_changed", "bytes_changed", "decision_evidence", "profile_path")):
            inputs = list(self.inputs)
            inputs[i] = "rules/matrix/alternate.yml" if i == 3 else b"changed"
            with self.subTest(i=i), self.assertRaisesRegex(ValueError, label):
                gate.prepare(*inputs)

    def test_confirm_requires_exact_commit_readback_and_unchanged_source(self):
        p = gate.prepare(*self.inputs)
        values = (self.candidate, self.baseline, "a"*40, gate.DESTINATION)
        r = gate.confirm(p, *self.inputs, *values)
        self.assertEqual(r["expected_blob_sha"], r["readback_blob_sha"])
        self.assertEqual("project_profile_readback_verified", r["status"])
        for i, value in enumerate((b"changed", b"edited source", "main", gate.BASELINE_PATH)):
            bad = list(values)
            bad[i] = value
            with self.subTest(i=i), self.assertRaises(ValueError):
                gate.confirm(p, *self.inputs, *bad)
        with self.assertRaises(ValueError):
            gate.confirm(dict(p, new_printed_pages=113), *self.inputs, *values)
