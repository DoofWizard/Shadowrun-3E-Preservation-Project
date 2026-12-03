"""Dependency-free contract tests; actual PDFs/GPU are qualified on MSI."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import night_shift as ns

class NightShiftTests(unittest.TestCase):
    def test_loopback_only(self):
        for url in ("http://127.0.0.1:8080/v1","http://localhost:8000/v1","http://[::1]:8000/v1"):
            self.assertEqual(ns.local_endpoint(url),url)
        for url in ("https://api.openai.com/v1","http://evil.example:8080/v1",
                    "http://localhost:8080/v1?remote=x","http://localhost:8080@evil.example/v1",
                    "http://127.0.0.1:8080/other","http://127.0.0.1/v1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                ns.local_endpoint(url)

    def test_recovery_and_deduplication(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=ns.open_db(Path(tmp)/"queue.sqlite")
            payload={"identity":{"source":"source.synthetic","pdf":1,"sha256":"a"*64},"path":"one.pdf"}
            key=ns.enqueue(db,payload,0)
            ns.set_state(db,key,"extracting")
            ns.recover(db)
            self.assertEqual(db.execute("SELECT status FROM jobs").fetchone()[0],"pending")
            ns.set_state(db,key,"inferring")
            ns.recover(db)
            self.assertEqual(db.execute("SELECT status FROM jobs").fetchone()[0],"extracted")
            ns.set_state(db,key,"proposal_prepared")
            self.assertEqual(ns.enqueue(db,payload,0),key)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT status FROM jobs").fetchone()[0],"proposal_prepared")
            other={"identity":dict(payload["identity"],sha256="b"*64),"path":"two.pdf"}
            self.assertNotEqual(ns.enqueue(db,other,0),key)
            db.close()

    def test_original_physical_page_mapping(self):
        self.assertEqual(ns.pdf_numbers("2-4"),{2,3,4})
        self.assertEqual(ns.pdf_numbers([2,4]),{2,3,4})
        for x in ("p2","unnumbered","1,3","4-2",True,0,1000000):
            self.assertEqual(ns.pdf_numbers(x),set())

    def test_private_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            repo=root/"repo"
            with self.assertRaises(ValueError):ns.external(repo,repo/"results")
            self.assertEqual(ns.external(repo,root/"private"),root/"private")

    def test_strict_json(self):
        for invalid in ('{"x":1,"x":2}','{"x":NaN}'):
            with self.assertRaises(ValueError):ns.read_json(invalid)

    def item(self, value=4, evidence="b001",disposition="new",existing=None):
        return {"label":"Test roll","record_type":"rule","content_class":"rule_exact",
                "disposition":disposition,"data":{"target_number":value},
                "evidence_ids":[evidence],"existing_ids":existing or []}

    def test_numeric_guard_is_not_acceptance(self):
        seg=[{"id":"b001","text":"Roll against target number 4."}]
        good=ns.validate_output({"items":[self.item()],"unresolved":[]},seg,[])
        self.assertEqual(len(good["items"]),1)
        self.assertFalse(good["formal_acceptance"])
        self.assertEqual(good["page_credit"],0)
        bad=ns.validate_output({"items":[self.item(9)],"unresolved":[]},seg,[])
        self.assertEqual(bad["items"],[])
        self.assertTrue(bad["unresolved"])
        with self.assertRaises(ValueError):
            ns.validate_output({"items":[self.item(evidence="fake")],"unresolved":[]},seg,[])

    def test_existing_record_comparison(self):
        seg=[{"id":"b001","text":"Roll against 4."}]
        item=self.item(disposition="already_represented",existing=["rule.synthetic.known"])
        with self.assertRaises(ValueError):ns.validate_output({"items":[item],"unresolved":[]},seg,[])
        good=ns.validate_output({"items":[item],"unresolved":[]},seg,[{"id":"rule.synthetic.known"}])
        self.assertTrue(good["independent_review_required"])

    def test_atomic_report_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"sub"/"out.json"
            ns.atomic(f,{"n":1});ns.atomic(f,{"n":2})
            self.assertEqual(json.loads(f.read_text()),{"n":2})
            self.assertEqual(len(list(f.parent.iterdir())),1)

    def test_local_model_contract(self):
        result={"items":[self.item()],"unresolved":[]}
        mock={"choices":[{"finish_reason":"stop","message":{"content":json.dumps(result)}}]}
        with patch.object(ns,"request_json",return_value=mock) as call:
            got=ns.call_model("http://127.0.0.1:8080/v1","local",[],[],{},1,1024)
            self.assertEqual(got,result)
            self.assertEqual(call.call_args.args[0],"http://127.0.0.1:8080/v1/chat/completions")
        with patch.object(ns,"request_json",return_value={"choices":[{"finish_reason":"length"}]}):
            with self.assertRaises(ValueError):
                ns.call_model("http://127.0.0.1:8080/v1","local",[],[],{},1,1024)

    def test_actual_synthetic_pdf(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF installed by MSI setup")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"synthetic.pdf"
            doc=fitz.open()
            page=doc.new_page()
            page.insert_text((72,72),"Synthetic rule: roll 4 dice. A success needs 5. This is only a test fixture.")
            doc.save(p);doc.close()
            st=p.stat()
            payload={"identity":{"source":"source.synthetic","pdf":1,"sha256":ns.file_sha(p)},
                     "path":str(p),"total":1,"size":st.st_size,"mtime":st.st_mtime_ns}
            result=ns.extract(payload,False,False)
            self.assertTrue(any("roll 4 dice" in x["text"] for x in result["segments"]))
            self.assertFalse(result["formal_acceptance"])
            self.assertEqual(result["page_credit"],0)

if __name__=="__main__":
    unittest.main()
