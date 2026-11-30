import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from adversarial_engine import suite, math_suite, robust_suite
from adversarial_engine.studio.evidence import (
    inspect, pack, unpack, load, publish, export_csv, export_html,
    bounded_json, MAX_FILE, MAX_DEPTH,
)
from adversarial_engine.studio.contracts import encode

ROOT = Path(__file__).resolve().parents[1]


class EvidenceTests(unittest.TestCase):
    def fixtures(self):
        yield "b4",suite.build(20,2,7,3)
        yield "c5",{"mathematics.json":math_suite.encode(math_suite.build())}
        yield "d5",{"robust-evidence.json":robust_suite.encode(robust_suite.build())}
        for kind,name in (("e4","E4-baseline-observed.json"),("e5","E5-paired-observed.json")):
            yield kind,{"native-evidence.json":(ROOT/"docs"/"evidence"/name).read_bytes()}

    def test_roundtrip_all_legacy_formats(self):
        for kind,members in self.fixtures():
            with self.subTest(kind=kind):
                packed=pack(kind,members)
                self.assertEqual(unpack(packed),(kind,members))
                status=inspect(kind,members)
                expected={"b4":"hash_consistency","c5":"local_replay","d5":"local_replay",
                          "e4":"structural_only","e5":"structural_only"}[kind]
                self.assertEqual(status["verification"],expected)
                self.assertEqual(status["authenticity"],"unverified")
                for name,raw in members.items():
                    self.assertEqual(status["members"][name]["sha256"],hashlib.sha256(raw).hexdigest())

    def test_bad_json_and_complexity(self):
        for raw in (b"",b"[]",b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e999}',
                    b"\xff",b" "*(MAX_FILE+1),
                    b'{"a":'+b'['*(MAX_DEPTH+2)+b'0'+b']'*(MAX_DEPTH+2)+b'}'):
            with self.subTest(size=len(raw)),self.assertRaises(ValueError):
                bounded_json(raw)

    def test_tampering_and_path_members(self):
        members={"mathematics.json":math_suite.encode(math_suite.build())}
        value=json.loads(pack("c5",members))
        value["members"]["mathematics.json"]["base64"]="eA=="
        with self.assertRaises(ValueError):
            unpack(encode(value))
        for name in ("../outside","..\\outside","C:\\outside","/tmp/outside"):
            value=json.loads(pack("c5",members))
            value["members"][name]=value["members"].pop("mathematics.json")
            with self.assertRaises(ValueError):
                unpack(encode(value))
        with self.assertRaises(ValueError):
            unpack(pack("c5",members)[:-10])

    def test_incompatible_and_recomputed_hash(self):
        b=math_suite.build()
        b["runtime"]["python"]="different"
        self.assertEqual(inspect("c5",{"mathematics.json":math_suite.encode(b)})["verification"],
                         "hash_consistency_incompatible_runtime")
        b=math_suite.build()
        b["reports"]["information"]["scope"]="changed"
        b["report_sha256"]["information"]=hashlib.sha256(math_suite.encode(b["reports"]["information"])).hexdigest()
        with self.assertRaises(ValueError):
            inspect("c5",{"mathematics.json":math_suite.encode(b)})

    def test_b4_corruption_and_path_safety(self):
        members=suite.build(10,2,7,3)
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"bundle"
            suite.publish(path,members)
            self.assertEqual(load("b4",path),members)
            (path/"extra").write_text("extra")
            with self.assertRaises(ValueError):
                load("b4",path)
            (path/"extra").unlink()
            (path/"reference.json").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                inspect("b4",load("b4",path))
            (path/"reference.json").unlink()
            outside=Path(root)/"outside"
            outside.write_bytes(members["reference.json"])
            try:
                (path/"reference.json").symlink_to(outside)
            except (OSError,NotImplementedError):
                # Windows accounts without symlink privileges cannot exercise this.
                return
            with self.assertRaises(ValueError):
                load("b4",path)

    def test_native_csv_and_malformed_ledger(self):
        members={"native-evidence.json":(ROOT/"docs/evidence/E5-paired-observed.json").read_bytes()}
        rows=list(csv.DictReader(io.StringIO(export_csv("e5",members).decode())))
        self.assertTrue(rows)
        self.assertTrue(all(r["verification"]=="structural_only" for r in rows))
        for row in rows:
            self.assertEqual(int(row["min_ns"]),min(map(int,row["raw_ns"].split(";"))))
        v=json.loads(members["native-evidence.json"])
        v["cases"][0]["timings"]["native_kernel"]["summary"]["median_ns"]+=1
        with self.assertRaises(ValueError):
            inspect("e5",{"native-evidence.json":encode(v)})
        v=json.loads(members["native-evidence.json"])
        v["cases"][0]["case"]="=FORMULA()"
        with self.assertRaises(ValueError):
            export_csv("e5",{"native-evidence.json":encode(v)})

    def test_publish_exclusive_and_html(self):
        members={"robust-evidence.json":robust_suite.encode(robust_suite.build())}
        raw=pack("d5",members)
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"export.json"
            publish(path,raw)
            self.assertEqual(unpack(path.read_bytes()),("d5",members))
            with self.assertRaises(FileExistsError):
                publish(path,b"replacement")
            self.assertEqual(path.read_bytes(),raw)
            self.assertEqual(list(Path(root).iterdir()),[path])
        page=export_html("d5",members)
        self.assertIn(b"default-src 'none'",page)
        self.assertNotIn(b"<script",page)
        self.assertIn(b"local_replay",page)
