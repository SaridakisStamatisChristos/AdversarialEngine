"""Offline evidence lifecycle, independent byte checks and HTTP boundaries."""
from contextlib import closing
import hashlib
import http.client
import json
from pathlib import Path
import sqlite3
import tempfile
from threading import Thread
import time
import unittest
from unittest.mock import patch

from adversarial_engine import math_suite
from adversarial_engine.studio import evidence
from adversarial_engine.studio.contracts import JobError
from adversarial_engine.studio.http import LocalServer
from adversarial_engine.studio.jobs import Jobs
from adversarial_engine.studio.library import Library
from adversarial_engine.studio.records import Records
from adversarial_engine.studio.service import Service


class Integration(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.records=Records(self.root)
        self.library=Library(self.root)
        self.raw=evidence.pack("c5",{"mathematics.json":math_suite.encode(math_suite.build())})

    def test_library_persistence_and_separation(self):
        first=self.library.add(self.raw)
        key=first["id"]
        self.assertTrue(first["created"])
        self.assertEqual(key,hashlib.sha256(self.raw).hexdigest())
        self.assertFalse(self.library.add(self.raw)["created"])
        reopened=Library(self.root)
        self.assertEqual(reopened.list(),[{"id":key,"bytes":len(self.raw)}])
        self.assertEqual(reopened.get(key)[0],self.raw)
        self.assertEqual(self.records.list(),[])
        with closing(sqlite3.connect(reopened.path)) as db, db:
            for sql in ("UPDATE items SET data=x'00'","DELETE FROM items"):
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql)
        with closing(sqlite3.connect(reopened.path)) as db, db:
            db.execute("DROP TRIGGER immutable_update")
            db.execute("UPDATE items SET data=x'00'")
        with self.assertRaisesRegex(JobError,"integrity"):
            reopened.get(key)
        moved=reopened.path.with_suffix(".closed")
        reopened.path.rename(moved)
        moved.rename(reopened.path)

    def test_reject_and_quota(self):
        for raw in (b"",b"{}",self.raw[:-10],b" "*(12*1024*1024+1)):
            with self.assertRaises(ValueError):
                self.library.add(raw)
        self.assertEqual(self.library.list(),[])
        key=self.library.add(self.raw)["id"]
        # The envelope ID covers exact bytes, not just parsed JSON.
        with patch("adversarial_engine.studio.library.MAX_ITEMS",1):
            with self.assertRaisesRegex(JobError,"full"):
                self.library.add(self.raw+b" ")
        with patch("adversarial_engine.studio.library.MAX_ARCHIVE_BYTES",len(self.raw)):
            with self.assertRaisesRegex(JobError,"full"):
                self.library.add(self.raw+b" ")
        self.assertEqual(self.library.get(key)[0],self.raw)
        self.assertEqual(len(self.library.list()),1)

    def test_record_exports_and_http_restart(self):
        def run_server(first,record_ids=None,portable_id=None):
            records=Records(self.root)
            with Jobs(Service(),records) as jobs, LocalServer(0,jobs,False,records) as server:
                thread=Thread(target=server.serve_forever,daemon=True)
                thread.start()
                try:
                    def request(method,path,body=None,headers=None):
                        c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=10)
                        try:
                            c.request(method,path,body=body,headers=headers or {})
                            r=c.getresponse()
                            return r.status,dict(r.getheaders()),r.read()
                        finally:
                            c.close()
                    def post(path,raw,extra=None):
                        h={"Origin":server.origin,"X-Studio-Token":server.token,
                           "Content-Type":"application/json"}
                        h.update(extra or {})
                        return request("POST",path,raw,h)
                    if first:
                        ids=[]
                        for op,params in (("scientific_bundle",{"sessions":10,"replicates":2}),
                                          ("mathematics",{}),("robust_statistics",{}),
                                          ("measurement_summary",{})):
                            status,_,body=post("/api/jobs",json.dumps({"schema":1,"operation":op,
                                "backend":"python","parameters":params}).encode())
                            self.assertEqual(status,202)
                            key=json.loads(body)["id"]
                            deadline=time.monotonic()+15
                            while time.monotonic()<deadline and jobs.snapshot(key)["status"] not in ("completed","failed","cancelled"):
                                time.sleep(.025)
                            self.assertEqual(jobs.snapshot(key)["status"],"completed")
                            ids.append(key)
                        for key,kind in zip(ids,("b4","c5","d5")):
                            status,h,raw=request("GET","/api/evidence/record/"+key+"/portable")
                            self.assertEqual(status,200)
                            self.assertIn("attachment",h["Content-Disposition"])
                            self.assertEqual(h["Content-Type"],"application/octet-stream")
                            actual,members=evidence.unpack(raw)
                            self.assertEqual(actual,kind)
                            meta,saved=records.get(key)
                            expected=({name:v.encode("utf-8") for name,v in json.loads(saved).items()}
                                      if kind=="b4" else {evidence.member_names(kind)[0]:saved})
                            self.assertEqual(members,expected)
                            status,_,raw=request("GET","/api/evidence/record/"+key+"/metadata")
                            self.assertEqual(status,200)
                            self.assertEqual(json.loads(raw),meta)
                        self.assertEqual(request("GET","/api/evidence/record/"+ids[3]+"/portable")[0],400)
                        self.assertEqual(post("/api/evidence/import",b"{}",{"X-Studio-Token":"wrong"})[0],403)
                        self.assertEqual(post("/api/evidence/import",b"{}",{"Origin":"https://other.invalid"})[0],403)
                        self.assertEqual(post("/api/evidence/import",b"{}")[0],400)
                        with patch("adversarial_engine.studio.http.MAX_UPLOAD",16):
                            self.assertEqual(post("/api/evidence/import",b" "*17)[0],400)
                        self.assertEqual(post("/api/jobs",b" "*4097)[0],400)
                        self.assertEqual(server.library.list(),[])
                        status,_,body=post("/api/evidence/import",self.raw)
                        self.assertEqual(status,201)
                        key=json.loads(body)["id"]
                        self.assertEqual(post("/api/evidence/import",self.raw)[0],200)
                        self.assertEqual(len(records.list()),4)
                        return ids,key
                    self.assertEqual(len(records.list()),4)
                    self.assertEqual({m["id"] for m in records.list()},set(record_ids))
                    status,_,body=request("GET","/api/evidence/list")
                    self.assertEqual(status,200)
                    self.assertEqual(json.loads(body)["items"][0]["id"],portable_id)
                    status,_,body=request("GET","/api/evidence/item/"+portable_id)
                    self.assertEqual(status,200)
                    self.assertEqual(json.loads(body)["verification"],"local_replay")
                    status,_,body=request("GET","/api/evidence/item/"+portable_id+"/portable")
                    self.assertEqual((status,body),(200,self.raw))
                    for kind in ("e4","e5"):
                        for fmt in ("portable","csv","html"):
                            status,headers,raw=request("GET",f"/api/evidence/ledger/{kind}/{fmt}")
                            self.assertEqual(status,200)
                            self.assertIn("attachment",headers["Content-Disposition"])
                            if fmt=="portable":
                                self.assertEqual(evidence.unpack(raw)[0],kind)
                    self.assertEqual(request("GET","/api/evidence/item/../outside")[0],404)
                    self.assertEqual(request("GET","/api/evidence/list",headers={"Origin":"https://other.invalid"})[0],403)
                finally:
                    server.shutdown()
                    thread.join(5)
        ids,key=run_server(True)
        run_server(False,ids,key)
