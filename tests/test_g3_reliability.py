"""G3 lifetime, fault injection and recovery. No external network."""
from contextlib import closing
import http.client
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time
import unittest
from unittest.mock import patch

from adversarial_engine.studio.contracts import Cancelled, JobError
from adversarial_engine.studio.http import LocalServer
from adversarial_engine.studio.jobs import Jobs
from adversarial_engine.studio.records import Records
from adversarial_engine.studio.library import Library
from adversarial_engine.studio.service import Service, _run


def request():
    return {"schema":1,"operation":"measurement_summary","backend":"python","parameters":{}}


def terminal(jobs,key):
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        state=jobs.snapshot(key)
        if state["status"] in ("completed","failed","cancelled"):
            return state
        time.sleep(.02)
    raise AssertionError("job did not terminate")


class Reliability(unittest.TestCase):
    def test_partial_connection_deadline_and_recovery(self):
        with tempfile.TemporaryDirectory() as root:
            records=Records(root)
            with Jobs(Service(),records) as jobs, LocalServer(0,jobs,False,records) as server:
                # The test deadline is distinct from the production constant.
                server.connection_io_seconds=.5
                entered=Event()
                original=server.finish_request
                def observed(*args):
                    entered.set()
                    return original(*args)
                server.finish_request=observed
                thread=Thread(target=server.serve_forever,daemon=True)
                thread.start()
                try:
                    with socket.create_connection(("127.0.0.1",server.server_port),timeout=3) as sock:
                        sock.sendall(b"GET /api/config HTTP/1.1\r\n")
                        self.assertTrue(entered.wait(2))
                        started=time.monotonic()
                        try:
                            self.assertEqual(sock.recv(1024),b"")
                        except ConnectionResetError:
                            pass
                        self.assertLess(time.monotonic()-started,3)
                    server.connection_io_seconds=30
                    with closing(http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)) as c:
                        c.request("GET","/api/config")
                        response=c.getresponse()
                        self.assertEqual(response.status,200)
                        response.read()
                    self.assertEqual(records.list(),[])
                finally:
                    server.shutdown()
                    thread.join(5)
                self.assertFalse(thread.is_alive())

    def test_worker_failure_and_followup(self):
        cancel=Event()
        with patch("adversarial_engine.studio.service.MAX_OUTPUT",64):
            with self.assertRaises(JobError):
                _run([sys.executable,"-c","import sys; sys.stdout.buffer.write(b'x'*4096)"],b"",5,cancel)
        with self.assertRaisesRegex(JobError,"timeout"):
            _run([sys.executable,"-c","import time; time.sleep(20)"],b"",.1,cancel)
        cancel.set()
        with self.assertRaises(Cancelled):
            _run([sys.executable,"-c","raise SystemExit(99)"],b"",5,cancel)
        self.assertEqual(_run([sys.executable,"-c","print('ok')"],b"",5,Event()).strip(),b"ok")

    def test_publication_failure_no_ghost_and_retry(self):
        with tempfile.TemporaryDirectory() as root:
            records=Records(root)
            with Jobs(Service(),records) as jobs:
                with patch.object(records,"save",side_effect=JobError("injected")):
                    bad=jobs.submit(request())
                    state=terminal(jobs,bad)
                    self.assertEqual(state["status"],"failed")
                    self.assertIsNone(state["result"])
                    self.assertIsNone(state["record_id"])
                self.assertEqual(records.list(),[])
                good=jobs.submit(request())
                self.assertEqual(terminal(jobs,good)["status"],"completed")
            reopened=Records(root)
            self.assertEqual([x["id"] for x in reopened.list()],[good])

    def test_abrupt_uncommitted_database_writer_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            records=Records(root)
            library=Library(root)
            with Jobs(Service(),records) as jobs:
                key=jobs.submit(request())
                self.assertEqual(terminal(jobs,key)["status"],"completed")
            before=records.get(key)
            # Child exits without closing or committing SQLite. This tests
            # process loss, not power-loss guarantees or hostile DB writers.
            code=("import os,sqlite3,sys; db=sqlite3.connect(sys.argv[1]); "
                  "db.execute('BEGIN IMMEDIATE'); "
                  "db.execute(sys.argv[2]); os._exit(17)")
            for path,sql in ((records.path,"INSERT INTO records VALUES ('uncommitted',x'00','x',x'00','x')"),
                             (library.path,"INSERT INTO items VALUES ('uncommitted',x'00')")):
                child=subprocess.run([sys.executable,"-c",code,str(path),sql],timeout=10)
                self.assertEqual(child.returncode,17)
            self.assertEqual(Records(root).get(key),before)
            self.assertEqual(len(Records(root).list()),1)
            self.assertEqual(Library(root).list(),[])
            with Jobs(Service(),Records(root)) as jobs:
                new=jobs.submit(request())
                self.assertEqual(terminal(jobs,new)["status"],"completed")
            self.assertEqual(len(Records(root).list()),2)
