"""Source and installed resource contract; frozen historical bytes must match."""
from pathlib import Path
import unittest
from adversarial_engine.studio import http, evidence

ROOT=Path(__file__).resolve().parents[1]


class PackageResources(unittest.TestCase):
    def test_exact_frozen_ledgers(self):
        names={"e4":"E4-baseline-observed.json","e5":"E5-paired-observed.json"}
        self.assertEqual({p.name for p in http.LEDGERS.glob("*.json")},set(names.values()))
        for kind,name in names.items():
            raw=(http.LEDGERS/name).read_bytes()
            self.assertEqual(raw,(ROOT/"docs"/"evidence"/name).read_bytes())
            self.assertEqual(evidence.inspect(kind,{"native-evidence.json":raw})["verification"],
                             "structural_only")

    def test_static_assets(self):
        self.assertEqual({p.name for p in http.ASSETS.iterdir() if p.is_file()},
                         {"index.html","style.css","app.js"})
        for filename,_ in http.STATIC.values():
            self.assertTrue((http.ASSETS/filename).is_file())
