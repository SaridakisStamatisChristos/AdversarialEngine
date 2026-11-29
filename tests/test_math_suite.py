import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from adversarial_engine.math_suite import build, encode, verify, MAX_BYTES, MEMBERS
from adversarial_engine.information import diagnostics as information
from adversarial_engine.inference import diagnostics as inference
from adversarial_engine.quality import diagnostics as quality
from adversarial_engine.calibration import diagnostics as calibration


class MathSuiteTests(unittest.TestCase):
    def setUp(self):
        self.bundle = build()
        self.raw = encode(self.bundle)

    def test_independent_members(self):
        expected = dict(information=information(),inference=inference(),
                        quality=quality(),calibration=calibration())
        # JSON normalization accounts for tuple/list representations.
        self.assertEqual(json.loads(self.raw)["reports"],json.loads(encode(expected)))
        for name in MEMBERS:
            independent = (json.dumps(expected[name],sort_keys=True,indent=2,
                                      allow_nan=False,ensure_ascii=True)+"\n").encode()
            self.assertEqual(self.bundle["report_sha256"][name],hashlib.sha256(independent).hexdigest())
        result=verify(self.raw)
        self.assertEqual(result["members"],4)
        self.assertEqual(result["bundle_sha256"],hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(self.raw,encode(build()))

    def test_tampering(self):
        b=build()
        b["reports"]["information"]["scope"]="altered"
        with self.assertRaises(ValueError):
            verify(encode(b))
        # Recomputing a member digest is insufficient for local replay.
        b["report_sha256"]["information"]=hashlib.sha256(encode(b["reports"]["information"])).hexdigest()
        with self.assertRaises(ValueError):
            verify(encode(b))

    def test_manifest_validation(self):
        for kind in ("missing","extra","schema","bool","runtime","scope","hash"):
            with self.subTest(kind=kind):
                b=build()
                if kind=="missing":
                    del b["reports"]["quality"]
                elif kind=="extra":
                    b["reports"]["other"]={}
                elif kind=="schema":
                    b["math_suite_schema"]=2
                elif kind=="bool":
                    b["math_suite_schema"]=True
                elif kind=="runtime":
                    b["runtime"]["python"]="different"
                elif kind=="scope":
                    b["scope"]="unsupported claim"
                else:
                    b["report_sha256"]["quality"]="0"*64
                with self.assertRaises(ValueError):
                    verify(encode(b))

    def test_invalid_encoding(self):
        for raw in (b"",b"null",b"[]",b"{}",b"\xff",b'{"x":NaN}',
                    b'{"math_suite_schema":1,"math_suite_schema":1}',
                    b" "* (MAX_BYTES+1),self.raw+b" "):
            with self.subTest(length=len(raw)),self.assertRaises(ValueError):
                verify(raw)

    def test_cli_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"math.json"
            def cmd(action):
                return subprocess.run([sys.executable,"-m","adversarial_engine.math_suite",
                                       action,str(path)],capture_output=True,text=True,timeout=30)
            self.assertEqual(cmd("verify").returncode,2)
            result=cmd("build")
            self.assertEqual(result.returncode,0,result.stderr)
            before=path.read_bytes()
            self.assertEqual(cmd("build").returncode,2)
            self.assertEqual(path.read_bytes(),before)
            result=cmd("verify")
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)["local_replay"],"verified")
            path.write_bytes(before+b" ")
            self.assertEqual(cmd("verify").returncode,2)
