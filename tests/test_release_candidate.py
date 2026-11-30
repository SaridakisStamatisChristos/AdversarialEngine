"""G5 release inventory, negative acceptance and legacy evidence compatibility."""
from copy import deepcopy
import importlib.util
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from adversarial_engine import __version__, math_suite, robust_suite, suite
from adversarial_engine.studio import evidence
from adversarial_engine.studio.records import Records
from adversarial_engine.studio.registry import validate
from adversarial_engine.studio.service import Service

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("release_acceptance",ROOT/"tools/release_acceptance.py")
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
HEAD="a"*40
TREE="b"*40
STAMP="2026-01-01T00:00:00+00:00"


class ReleaseCandidate(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__,"1.0.0")

    def snapshot(self):
        # Synthetic metadata for validator tests only; never release evidence.
        policy=gate.load_policy()
        runs=[]
        next_job=1000
        for i,entry in enumerate(policy["required_jobs"].values(),1):
            jobs=[]
            for name in entry["jobs"]:
                next_job+=1
                jobs.append({"name":name,"id":next_job,"status":"completed","conclusion":"success"})
            runs.append({"name":entry["name"],"id":i,"head_sha":HEAD,"event":"pull_request",
                         "status":"completed","conclusion":"success","jobs":jobs})
        return policy,{"schema":1,"head":HEAD,"tree":TREE,"runs":runs}

    def test_complete_inventory_and_rejection(self):
        policy,snapshot=self.snapshot()
        result=gate.evaluate(policy,snapshot,HEAD,TREE)
        self.assertEqual(result["workflow_count"],21)
        self.assertEqual(result["job_count"],sum(len(x["jobs"]) for x in policy["required_jobs"].values()))
        self.assertFalse(result["publication_authorized"])
        for change in (
            lambda x:x.update(head="c"*40),
            lambda x:x.update(tree="c"*40),
            lambda x:x["runs"].pop(),
            lambda x:x["runs"].__setitem__(1,deepcopy(x["runs"][0])),
            lambda x:x["runs"][0].update(head_sha="c"*40),
            lambda x:x["runs"][0].update(event="push"),
            lambda x:x["runs"][0].update(conclusion="failure"),
            lambda x:x["runs"][0]["jobs"].pop(),
            lambda x:x["runs"][0]["jobs"][0].update(conclusion="skipped"),
            lambda x:x["runs"][0]["jobs"][0].update(status="queued"),
            lambda x:x["runs"][0]["jobs"][0].update(name="replacement"),
            lambda x:x["runs"][1]["jobs"][0].update(id=x["runs"][0]["jobs"][0]["id"]),
        ):
            bad=deepcopy(snapshot)
            change(bad)
            with self.assertRaises(ValueError):
                gate.evaluate(policy,bad,HEAD,TREE)

    def test_legacy_evidence_preserved_without_replay_claim(self):
        for kind,module,name in (("c5",math_suite,"mathematics.json"),
                                 ("d5",robust_suite,"robust-evidence.json")):
            with patch.object(module,"__version__","0.1.0"):
                old=module.encode(module.build())
            current=module.encode(module.build())
            self.assertNotEqual(old,current)
            packaged=evidence.pack(kind,{name:old})
            self.assertEqual(evidence.unpack(packaged),(kind,{name:old}))
            self.assertEqual(evidence.inspect(kind,{name:old})["verification"],
                             "hash_consistency_incompatible_runtime")
            self.assertEqual(evidence.inspect(kind,{name:current})["verification"],"local_replay")
            with self.assertRaises(ValueError):
                module.verify(old)
        with patch.object(suite,"__version__","0.1.0"):
            old=suite.build(10,2,7,3)
        self.assertEqual(evidence.unpack(evidence.pack("b4",old)),("b4",old))
        self.assertEqual(evidence.inspect("b4",old)["verification"],"hash_consistency")

    def test_legacy_experiment_reopen(self):
        request=validate({"schema":1,"operation":"measurement_summary","backend":"python","parameters":{}})
        with tempfile.TemporaryDirectory() as root:
            with patch("adversarial_engine.studio.records.__version__","0.1.0"),patch("adversarial_engine.studio.service.__version__","0.1.0"):
                store=Records(root)
                result=Service().execute(request.payload())
                store.save("a"*32,request,result,STAMP,STAMP,STAMP,1)
            oldmeta,olddata=Records(root).get("a"*32)
            self.assertEqual(oldmeta["provenance"]["engine_version"],"0.1.0")
            store=Records(root)
            new=Service().execute(request.payload())
            self.assertEqual(olddata,new.data)
            store.save("b"*32,request,new,STAMP,STAMP,STAMP,1)
            self.assertEqual(store.rerun_request("a"*32),request.payload())
            self.assertFalse(store.compare("a"*32,"b"*32)["compatible"])
            self.assertEqual(store.get("a"*32),(oldmeta,olddata))
