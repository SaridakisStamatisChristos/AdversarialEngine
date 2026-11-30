"""Local HTTP boundaries and durable experiment acceptance."""
from contextlib import closing, contextmanager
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
from adversarial_engine.studio.contracts import JobError
from adversarial_engine.studio.http import LocalServer
from adversarial_engine.studio.jobs import Jobs
from adversarial_engine.studio.records import Records
from adversarial_engine.studio.registry import validate
from adversarial_engine.studio.service import Service


def req(op="measurement_summary",params=None):
    return {"schema":1,"operation":op,"backend":"python","parameters":params or {}}


def wait(jobs,key):
    until=time.monotonic()+15
    while time.monotonic()<until:
        state=jobs.snapshot(key)
        if state["status"] in ("completed","failed","cancelled"):
            return state
        time.sleep(.025)
    raise AssertionError("job did not terminate")


@contextmanager
def test_database(path):
    # sqlite3's transaction context is not a resource context.
    with closing(sqlite3.connect(path)) as db, db:
        yield db


class Workspace(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store=Records(Path(self.temp.name)/"workspace")

    def test_persistence_and_comparison(self):
        with Jobs(Service(),self.store) as jobs:
            a=jobs.submit(req())
            result=wait(jobs,a)
            self.assertEqual(result["status"],"completed")
            self.assertEqual(result["record_id"],a)
            b=jobs.submit(self.store.rerun_request(a))
            self.assertEqual(wait(jobs,b)["status"],"completed")
            c=jobs.submit(req(params={"case":1}))
            self.assertEqual(wait(jobs,c)["status"],"completed")
            self.assertNotEqual(a,b)
        reopened=Records(self.store.path.parent)
        self.assertEqual(len(reopened.list()),3)
        meta,data=reopened.get(a)
        self.assertEqual(meta["data_sha256"],hashlib.sha256(data).hexdigest())
        self.assertEqual(meta["fingerprint"],validate(req()).fingerprint)
        self.assertEqual(meta["backend"],"python")
        self.assertEqual(meta["verification"],"generated")
        self.assertGreaterEqual(int(meta["execution_ns"]),0)
        self.assertTrue(meta["submitted_utc"] and meta["started_utc"] and meta["finished_utc"])
        self.assertTrue(reopened.compare(a,b)["identical"])
        self.assertFalse(reopened.compare(a,c)["compatible"])
        self.assertEqual(reopened.rerun_request(a),validate(req()).payload())
        with test_database(reopened.path) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE records SET data=? WHERE id=?",(b"bad",a))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM records WHERE id=?",(a,))
        # Simulate externally altered local database, outside service trust boundary.
        with test_database(reopened.path) as db:
            db.execute("DROP TRIGGER immutable_update")
            db.execute("UPDATE records SET data=? WHERE id=?",(b"bad",a))
        with self.assertRaisesRegex(JobError,"integrity"):
            reopened.get(a)
        # Windows rejects moving a database with live SQLite file handles.
        moved = reopened.path.with_suffix(".closed-check")
        reopened.path.rename(moved)
        moved.rename(reopened.path)
        self.assertTrue(reopened.path.is_file())

    def test_connection_lifetime_on_success_and_failure(self):
        for error in (False, True):
            with test_database(self.store.path) as db:
                db.execute("SELECT COUNT(*) FROM records").fetchone()
            with self.assertRaises(sqlite3.ProgrammingError):
                db.execute("SELECT 1")
            if error:
                with self.assertRaisesRegex(RuntimeError, "test failure"):
                    with test_database(self.store.path) as db:
                        raise RuntimeError("test failure")
                with self.assertRaises(sqlite3.ProgrammingError):
                    db.execute("SELECT 1")
        with self.store.connection() as db:
            db.execute("SELECT COUNT(*) FROM records").fetchone()
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")
        with self.assertRaisesRegex(JobError, "database unavailable"):
            with self.store.connection() as db:
                db.execute("SELECT * FROM missing_table")
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")

    def test_full_workspace_fails_without_overwrite(self):
        with Jobs(Service(),self.store) as jobs:
            a=jobs.submit(req())
            self.assertEqual(wait(jobs,a)["status"],"completed")
            with patch("adversarial_engine.studio.records.MAX_RECORDS",1):
                b=jobs.submit(req(params={"case":1}))
                failed=wait(jobs,b)
                self.assertEqual(failed["status"],"failed")
                self.assertIsNone(failed["result"])
                self.assertIsNone(failed["record_id"])
        self.assertEqual([r["id"] for r in self.store.list()],[a])

    def test_uint64_roundtrip(self):
        with Jobs(Service(),self.store) as jobs:
            raw=req("reference",{"sessions":1,"seed":2**64-1})
            key=jobs.submit(raw)
            self.assertEqual(wait(jobs,key)["status"],"completed")
            self.assertEqual(self.store.rerun_request(key)["parameters"]["seed"],2**64-1)

    def test_missing_and_invalid_records(self):
        with self.assertRaises(KeyError):
            self.store.get("0"*32)
        with self.assertRaises(KeyError):
            self.store.get("../outside")


class Http(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.store=Records(Path(self.temp.name)/"workspace")
        self.jobs=Jobs(Service(),self.store)
        self.server=LocalServer(0,self.jobs,False,self.store)
        self.thread=Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(self.jobs.close)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join,5)
        self.addCleanup(self.server.shutdown)

    def request(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=10)
        try:
            c.request(method,path,body=body,headers=headers or {})
            r=c.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally:
            c.close()

    def post(self,path,data,headers=None):
        h={"Origin":self.server.origin,"X-Studio-Token":self.server.token,
           "Content-Type":"application/json"}
        h.update(headers or {})
        body=json.dumps(data).encode() if not isinstance(data,bytes) else data
        return self.request("POST",path,body,h)

    def test_static_and_security(self):
        status,headers,raw=self.request("GET","/")
        self.assertEqual(status,200)
        self.assertIn(b"Research Studio",raw)
        self.assertIn("default-src 'none'",headers["Content-Security-Policy"])
        self.assertEqual(headers["Cache-Control"],"no-store")
        self.assertNotIn("Access-Control-Allow-Origin",headers)
        for path in ("/app.js","/style.css","/api/config","/api/benchmarks"):
            self.assertEqual(self.request("GET",path)[0],200,path)
        for path in ("/../README.md","/%2e%2e/README.md","/api/config?x=1"):
            self.assertEqual(self.request("GET",path)[0],404)
        for headers in ({"Host":"evil.example"},{"Origin":"https://evil.example"},
                        {"Sec-Fetch-Site":"cross-site"}):
            self.assertEqual(self.request("GET","/api/config",headers=headers)[0],403)
        for headers in ({"Origin":"https://evil.example"},{"X-Studio-Token":"wrong"},
                        {"Host":"localhost"},{"Sec-Fetch-Site":"cross-site"}):
            self.assertEqual(self.post("/api/jobs",req(),headers)[0],403)
        self.assertEqual(self.request("POST","/api/jobs",b"{}",{"Content-Type":"application/json"})[0],403)
        for body in (b'{"schema":1,"schema":1}',b"[]" ,b" "*4097,b'{"x":NaN}'):
            self.assertEqual(self.post("/api/jobs",body)[0],400)
        self.assertEqual(self.post("/api/jobs",req(),{"Content-Type":"text/plain"})[0],400)
        # A fully sent rejected body must receive a response, not a TCP reset.
        for _ in range(3):
            self.assertEqual(self.post("/api/jobs",b" "*4097)[0],400)
            self.assertEqual(self.post("/api/jobs",req(),{"Origin":"https://evil.example"})[0],403)
        self.assertEqual(self.store.list(),[])

    def test_run_reopen_compare_rerun(self):
        status,_,raw=self.post("/api/jobs",req())
        self.assertEqual(status,202)
        key=json.loads(raw)["id"]
        self.assertEqual(wait(self.jobs,key)["status"],"completed")
        status,_,raw=self.request("GET","/api/jobs/"+key)
        self.assertEqual(status,200)
        self.assertEqual(json.loads(raw)["record_id"],key)
        self.assertEqual(self.request("GET","/api/records/"+key)[0],200)
        status,_,raw=self.post("/api/rerun",{"id":key})
        self.assertEqual(status,202)
        other=json.loads(raw)["id"]
        self.assertNotEqual(key,other)
        self.assertEqual(wait(self.jobs,other)["status"],"completed")
        status,_,raw=self.request("GET","/api/compare/"+key+"/"+other)
        self.assertEqual(status,200)
        self.assertTrue(json.loads(raw)["identical"])
        self.assertEqual(self.request("GET","/api/records/"+"0"*32)[0],404)
        self.assertEqual(self.request("GET","/api/records")[0],200)


if __name__=="__main__":
    unittest.main()
