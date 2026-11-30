import json
from pathlib import Path
import subprocess
import sys
import time
from threading import Event
import unittest
from unittest.mock import patch
from adversarial_engine import core,evaluation,benchmark,defensive,suite,math_suite,robust_suite
from adversarial_engine.studio.contracts import Cancelled, JobError, Result, decode
from adversarial_engine.studio.registry import CAPABILITIES,validate
from adversarial_engine.studio.service import Service,_run
from adversarial_engine.studio.jobs import Jobs,MAX_ACTIVE


def req(op="reference",params=None,backend="python"):
    return {"schema":1,"operation":op,"backend":backend,"parameters":params or {}}


def wait(jobs,key):
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        state=jobs.snapshot(key)
        if state["status"] in ("completed","failed","cancelled"):
            return state
        time.sleep(.01)
    raise AssertionError("job did not terminate")


class Studio(unittest.TestCase):
    def test_registry(self):
        for op,cap in CAPABILITIES.items():
            r=validate(req(op))
            self.assertEqual(r.fingerprint,validate(r.payload()).fingerprint)
            self.assertEqual(r.fingerprint,validate(req(op,dict(r.parameters))).fingerprint)
            with self.assertRaises(ValueError):
                validate(req(op,{"unexpected":1}))
            for name,(lo,hi,_) in cap.fields:
                for value in (True,lo-1,hi+1,"1",None):
                    with self.assertRaises(ValueError):
                        validate(req(op,{name:value}))
            if op!="measurement_summary":
                with self.assertRaises(ValueError):
                    validate(req(op,backend="native"))
        for raw in ({},req("unknown"),req("reference",{"sessions":False}),
                    req("replicated",{"sessions":10_000_000,"replicates":2}),
                    {**req(),"schema":True},{**req(),"backend":[]},
                    {**req(),"parameters":[]}):
            with self.assertRaises(ValueError):
                validate(raw)
        for bad in ('{"x":1,"x":2}','{"x":NaN}'):
            with self.assertRaises(ValueError):
                decode(bad)

    def test_actual_reference_equivalence(self):
        service=Service()
        for op,params,expected in (
            ("reference",{"sessions":10,"seed":3},core.run(10,3)),
            ("replicated",{"sessions":10,"replicates":2,"seed":3},evaluation.evaluate(10,2,3)),
            ("corpus",{"k":2},benchmark.benchmark(2)),
            ("aggregate_diagnostics",{"k":2},defensive.benchmark(2)),
        ):
            r=service.execute(req(op,params))
            self.assertEqual(r.data,suite.encode(expected))
            self.assertEqual(r.verification,"generated")
            self.assertEqual(r.backend,"python")
            self.assertTrue(r.backend_version)
        p={"sessions":10,"replicates":2,"seed":3,"k":2}
        r=service.execute(req("scientific_bundle",p))
        self.assertEqual({k:v.encode() for k,v in json.loads(r.data).items()},suite.build(**p))
        self.assertEqual(r.verification,"hash_consistency")
        for op,module in (("mathematics",math_suite),("robust_statistics",robust_suite)):
            r=service.execute(req(op))
            self.assertEqual(r.data,math_suite.encode(module.build()))
            self.assertEqual(r.verification,"local_replay")
        for case in range(4):
            r=service.execute(req("measurement_summary",{"case":case}))
            q=json.loads(r.data)
            self.assertEqual(q["case"],case)
            self.assertEqual(set(q["values"]),{"mean","median","mad","iqr"})
        with self.assertRaisesRegex(JobError,"unavailable"):
            service.execute(req("measurement_summary",backend="native"))

    def test_worker_failures_and_cancel(self):
        for code in ("raise SystemExit(3)","import sys; sys.stderr.write('x')"):
            with self.assertRaises(JobError):
                _run([sys.executable,"-c",code],b"",5,Event())
        with self.assertRaisesRegex(JobError,"timeout"):
            _run([sys.executable,"-c","import time; time.sleep(10)"],b"",.05,Event())
        cancel=Event()
        cancel.set()
        with self.assertRaises(Cancelled):
            Service().execute(req(),cancel)
        with patch("adversarial_engine.studio.service._run",return_value=b"generated\n"):
            with self.assertRaises(JobError):
                Service().execute(req())
        with patch("adversarial_engine.studio.service._run",return_value=b"generated\n{bad"):
            with self.assertRaises(JobError):
                Service().execute(req())

    def test_cli(self):
        r=subprocess.run([sys.executable,"-m","adversarial_engine.studio","reference",
                          "--parameters",'{"sessions":10,"seed":3}'],capture_output=True,timeout=30)
        self.assertEqual((r.returncode,r.stdout),(0,suite.encode(core.run(10,3))))

    def test_job_lifecycle(self):
        with Jobs(Service()) as jobs:
            key=jobs.submit(req("reference",{"sessions":10}))
            r=wait(jobs,key)
            self.assertEqual(r["status"],"completed")
            self.assertEqual(r["result"].data,suite.encode(core.run(10,42)))
            self.assertFalse(jobs.cancel(key))
            bad=jobs.submit(req("measurement_summary",backend="native"))
            self.assertEqual(wait(jobs,bad)["status"],"failed")
            self.assertIsNone(wait(jobs,bad)["result"])
            self.assertEqual(jobs.snapshot(key)["result"],r["result"])

    def test_queue_and_cancellation(self):
        started=Event()
        class Blocking:
            def execute(self,raw,cancel):
                started.set()
                if not cancel.wait(10):
                    raise JobError("test timed out")
                raise Cancelled("cancelled")
        with Jobs(Blocking()) as jobs:
            first=jobs.submit(req(params={"seed":0}))
            self.assertTrue(started.wait(5))
            with self.assertRaisesRegex(JobError,"duplicate"):
                jobs.submit(req(params={"seed":0}))
            keys=[jobs.submit(req(params={"seed":i})) for i in range(1,MAX_ACTIVE)]
            with self.assertRaisesRegex(JobError,"full"):
                jobs.submit(req(params={"seed":99}))
            for key in keys:
                self.assertTrue(jobs.cancel(key))
                self.assertEqual(jobs.snapshot(key)["status"],"cancelled")
            self.assertTrue(jobs.cancel(first))
            self.assertEqual(wait(jobs,first)["status"],"cancelled")
            self.assertIsNone(jobs.snapshot(first)["result"])


if __name__=="__main__":
    unittest.main()
