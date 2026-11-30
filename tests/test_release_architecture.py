"""G1 regression witnesses and release inventory checks."""
from contextlib import closing
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from adversarial_engine.studio.contracts import JobError, decode, encode
from adversarial_engine.studio.records import Records
from adversarial_engine.studio.library import Library
from adversarial_engine.studio.registry import validate
from adversarial_engine.studio.service import Service

ROOT=Path(__file__).resolve().parents[1]
KEY="a"*32
STAMP="2026-01-01T00:00:00+00:00"


class ReleaseArchitecture(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store=Records(self.temp.name)
        request=validate({"schema":1,"operation":"measurement_summary","backend":"python","parameters":{}})
        result=Service().execute(request.payload())
        self.store.save(KEY,request,result,STAMP,STAMP,STAMP,5)
        self.meta,self.data=self.store.get(KEY)

    def alter(self,meta=None,data=None):
        meta=self.meta if meta is None else meta
        data=self.data if data is None else data
        raw=encode(meta)
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute("DROP TRIGGER IF EXISTS immutable_update")
            db.execute("UPDATE records SET metadata=?,metadata_sha=?,data=?,data_sha=? WHERE id=?",
                       (raw,hashlib.sha256(raw).hexdigest(),data,hashlib.sha256(data).hexdigest(),KEY))

    def test_strict_metadata_even_with_recomputed_hash(self):
        changes=[
            ("schema",True),("bytes",True),("bytes",0),("verification","exact_reference"),
            ("data_sha256","garbage"),("backend_version","wrong"),("execution_ns","-1"),
            ("execution_ns","01"),("submitted_utc","not UTC"),("finished_utc","2026-01-01"),
            ("request_json",self.meta["request_json"]+" ")]
        for field,value in changes:
            with self.subTest(field=field,value=value):
                bad=deepcopy(self.meta)
                bad[field]=value
                self.alter(bad)
                with self.assertRaises(JobError):
                    self.store.list()
                with self.assertRaises(JobError):
                    self.store.get(KEY)
        for field,value in (("native_sha256","b"*64),("source_sha256","x"),("python",[])):
            bad=deepcopy(self.meta)
            bad["provenance"][field]=value
            self.alter(bad)
            with self.assertRaises(JobError):
                self.store.get(KEY)
        bad=deepcopy(self.meta)
        del bad["provenance"]["machine"]
        self.alter(bad)
        with self.assertRaises(JobError):
            self.store.compare(KEY,KEY)
        self.alter()
        self.assertEqual(self.store.get(KEY),(self.meta,self.data))

    def test_result_json_validation(self):
        for raw in (b"[]",b'{"x":1e999}',b'{"x":NaN}',b'{"x":1,"x":2}',b"not-json"):
            with self.subTest(raw=raw):
                bad=deepcopy(self.meta)
                bad["bytes"]=len(raw)
                bad["data_sha256"]=hashlib.sha256(raw).hexdigest()
                self.alter(bad,raw)
                with self.assertRaises(JobError):
                    self.store.get(KEY)
        for raw in ('{"x":1e999}','{"x":-1e999}'):
            with self.assertRaises(ValueError):
                decode(raw)
        self.assertEqual(decode('{"x":1.5}'),{"x":1.5})

    def test_bounded_sql_projection_and_connect_errors(self):
        with patch("adversarial_engine.studio.records.MAX_META",10):
            with self.assertRaises(JobError):
                self.store.list()
            with self.assertRaises(JobError):
                self.store.get(KEY)
        with patch("adversarial_engine.studio.records.MAX_OUTPUT",1):
            with self.assertRaises(JobError):
                self.store.get(KEY)
        library=Library(self.temp.name)
        for obj,module in ((self.store,"records"),(library,"library")):
            with patch("adversarial_engine.studio."+module+".sqlite3.connect",side_effect=sqlite3.OperationalError("private path")):
                with self.assertRaisesRegex(JobError,"database unavailable"):
                    obj.list()

    def test_release_inventory(self):
        manifest=json.loads((ROOT/"docs/release-gates.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema"],1)
        self.assertEqual(set(manifest["campaigns"]),{"A","B","C","D","E","F","G1","G2","G3","G4","G5"})
        for gate in manifest["baseline_workflows"]:
            path=ROOT/".github/workflows"/gate
            self.assertTrue(path.is_file(),gate)
            text=path.read_text(encoding="utf-8")
            self.assertIn("pull_request",text,gate)
            self.assertNotIn("continue-on-error: true",text,gate)
        self.assertGreaterEqual(len(manifest["baseline_workflows"]),17)
