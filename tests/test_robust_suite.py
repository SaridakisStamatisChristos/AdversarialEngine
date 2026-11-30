import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from adversarial_engine.robust_suite import build, encode, verify, MAX_BYTES
from adversarial_engine.robust import diagnostics as descriptive
from adversarial_engine.robust_benchmark import diagnostics as comparison


class SuiteTests(unittest.TestCase):
    def test_reports_and_hashes(self):
        b = build()
        raw = encode(b)
        for name,expected in (("descriptive",descriptive()),("comparison",comparison())):
            self.assertEqual(b["reports"][name],expected)
            canonical = (json.dumps(expected,sort_keys=True,indent=2,allow_nan=False,
                                    ensure_ascii=True)+"\n").encode()
            self.assertEqual(b["report_sha256"][name],hashlib.sha256(canonical).hexdigest())
        self.assertEqual(raw,encode(build()))
        self.assertEqual(verify(raw)["bundle_sha256"],hashlib.sha256(raw).hexdigest())

    def test_tampering_and_recomputed_hash(self):
        b = build()
        b["reports"]["comparison"]["scope"]="altered"
        with self.assertRaises(ValueError):
            verify(encode(b))
        b["report_sha256"]["comparison"]=hashlib.sha256(encode(b["reports"]["comparison"])).hexdigest()
        with self.assertRaises(ValueError):
            verify(encode(b))

    def test_malformed_and_bounds(self):
        for raw in (b"",b"null",b"[]",b"{}",b"\xff",b'{"x":Infinity}',
                    b'{"a":1,"a":2}',b" "*(MAX_BYTES+1),encode(build())+b" "):
            with self.assertRaises(ValueError):
                verify(raw)
        for key,value in (("robust_suite_schema",True),("runtime",{}),("scope","changed"),
                          ("reports",{}),("report_sha256",{})):
            b=build()
            b[key]=value
            with self.assertRaises(ValueError):
                verify(encode(b))

    def test_cli_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"robust.json"
            def cmd(action):
                return subprocess.run([sys.executable,"-m","adversarial_engine.robust_suite",
                                       action,str(path)],capture_output=True,text=True,timeout=30)
            self.assertEqual(cmd("verify").returncode,2)
            result=cmd("build")
            self.assertEqual(result.returncode,0,result.stderr)
            before=path.read_bytes()
            self.assertEqual(cmd("build").returncode,2)
            self.assertEqual(before,path.read_bytes())
            self.assertEqual(cmd("verify").returncode,0)
            path.write_bytes(before+b" ")
            self.assertEqual(cmd("verify").returncode,2)
