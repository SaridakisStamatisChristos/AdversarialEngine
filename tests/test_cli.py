import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

class CLITests(unittest.TestCase):
    def cmd(self,*args):
        return subprocess.run([sys.executable,"-m",*args],capture_output=True,
                              text=True,timeout=30)

    def test_stdout(self):
        p=self.cmd("adversarial_engine","--sessions","100")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["sessions"],100)

    def test_bad_arguments(self):
        for v in ("0","-1","nan","10000001"):
            p=self.cmd("adversarial_engine","--sessions",v)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stdout,"")

    def test_report_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            data, page = Path(d)/"report.json",Path(d)/"report.html"
            args=("adversarial_engine","--sessions","100","--output",str(data))
            self.assertEqual(self.cmd(*args).returncode,0)
            before=data.read_bytes()
            self.assertEqual(self.cmd(*args).returncode,2)
            self.assertEqual(data.read_bytes(),before)
            args=("adversarial_engine.report",str(data),str(page))
            self.assertEqual(self.cmd(*args).returncode,0)
            self.assertIn("NDCG@5",page.read_text(encoding="utf-8"))
            self.assertEqual(self.cmd(*args).returncode,2)

    def test_malformed_report(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.json",Path(d)/"b.html"
            for bad in ("{}", "null","["," "*1048577):
                a.write_text(bad,encoding="utf-8")
                self.assertEqual(self.cmd("adversarial_engine.report",str(a),str(b)).returncode,2)
                self.assertFalse(b.exists())
