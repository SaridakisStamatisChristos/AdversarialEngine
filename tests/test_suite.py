import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from adversarial_engine.suite import build, publish, verify, encode

class SuiteTests(unittest.TestCase):
    def setUp(self):
        self.reports = build(100, 2, 9, 3)

    def test_replay_and_independent_digest(self):
        self.assertEqual(self.reports,build(100,2,9,3))
        m=json.loads(self.reports["manifest.json"])
        for name, entry in m["members"].items():
            self.assertEqual(entry["sha256"],hashlib.sha256(self.reports[name]).hexdigest())
            self.assertEqual(entry["bytes"],len(self.reports[name]))

    def test_publish_verify_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"bundle"
            publish(p,self.reports)
            self.assertEqual(verify(p)["members"],4)
            with self.assertRaises(FileExistsError):
                publish(p,self.reports)
            self.assertEqual(verify(p)["integrity"],"verified")

    def test_corruption_missing_extra(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"bundle"
            publish(p,self.reports)
            f=p/"reference.json"
            f.write_bytes(f.read_bytes()+b" ")
            with self.assertRaises(ValueError):
                verify(p)
            f.write_bytes(self.reports[f.name])
            extra=p/"extra"
            extra.write_text("x")
            with self.assertRaises(ValueError):
                verify(p)
            extra.unlink()
            f.unlink()
            with self.assertRaises(ValueError):
                verify(p)

    def test_manifest_path_and_parameter_mismatch(self):
        for kind in ("traversal","params","fixture"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as root:
                p=Path(root)/"bundle"
                reports=dict(self.reports)
                m=json.loads(reports["manifest.json"])
                if kind=="traversal":
                    m["members"]["../outside"]=m["members"].pop("reference.json")
                elif kind=="params":
                    m["parameters"]["seed"]=10
                else:
                    m["fixture_sha256"]="0"*64
                reports["manifest.json"]=encode(m)
                publish(p,reports)
                with self.assertRaises(ValueError):
                    verify(p)

    def test_invalid_build(self):
        for args in ((0,2,1,5),(100,1,1,5),(100,2,-1,5),(100,2,1,0)):
            with self.assertRaises(ValueError):
                build(*args)
