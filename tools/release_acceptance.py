"""Offline release evidence checker. Does not publish or authenticate CI claims.

A snapshot must be obtained independently from the trusted CI API. The checker
validates identity and completeness, not signatures or truth of supplied JSON.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
HEX40=re.compile(r"[0-9a-f]{40}")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def load_policy(root=ROOT):
    policy=json.loads((root/"docs/release-gates.json").read_text(encoding="utf-8"))
    require(policy["schema"]==1 and policy["release_version"]=="1.0.0","wrong release policy")
    expected=policy["baseline_workflows"]+policy["additional_workflows"]
    require(len(expected)==21 and len(set(expected))==21,"release workflow count mismatch")
    require(set(expected)==set(policy["required_jobs"]),"job inventory mismatch")
    actual={p.name for p in (root/".github/workflows").iterdir()
            if p.suffix in (".yml",".yaml")}
    require(actual==set(expected),"workflow files differ from frozen policy")
    names=set()
    for path in expected:
        entry=policy["required_jobs"][path]
        require(set(entry)=={"name","jobs"},"invalid workflow policy")
        name=entry["name"]
        require(type(name) is str and name and name not in names,"duplicate workflow name")
        names.add(name)
        content=(root/".github/workflows"/path).read_text(encoding="utf-8")
        require("name: "+name in content.splitlines(),"workflow name mismatch: "+path)
        require("pull_request" in content and "continue-on-error: true" not in content,
                "workflow gate weakened: "+path)
        jobs=entry["jobs"]
        require(type(jobs) is list and jobs and all(type(j) is str and j for j in jobs)
                and len(set(jobs))==len(jobs),"invalid required jobs")
    return policy


def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args])


def source_manifest(root=ROOT):
    policy=load_policy(root)
    commit=git(root,"rev-parse","HEAD").decode().strip()
    tree=git(root,"rev-parse","HEAD^{tree}").decode().strip()
    # Read committed bytes rather than platform-specific checkout line endings.
    paths=git(root,"ls-tree","-r","--name-only","-z",commit).decode("utf-8").split("\0")
    files={}
    for path in filter(None,paths):
        raw=git(root,"show",commit+":"+path)
        files[path]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    require(bool(files),"empty source payload")
    return {"schema":1,"version":policy["release_version"],"checkout_commit":commit,
            "source_tree":tree,"tracked_files":files,
            "required_workflows":len(policy["required_jobs"]),
            "required_jobs":sum(len(v["jobs"]) for v in policy["required_jobs"].values()),
            "scope":"Committed source bytes; not an authenticated or signed release."}


def evaluate(policy,snapshot,expected_head,expected_tree):
    require(type(expected_head) is str and HEX40.fullmatch(expected_head),"invalid expected head")
    require(type(expected_tree) is str and HEX40.fullmatch(expected_tree),"invalid expected tree")
    require(type(snapshot) is dict and set(snapshot)=={"schema","head","tree","runs"},"invalid snapshot")
    require(type(snapshot["schema"]) is int and snapshot["schema"]==1,"unsupported snapshot")
    require(snapshot["head"]==expected_head and snapshot["tree"]==expected_tree,"stale candidate identity")
    runs=snapshot["runs"]
    require(type(runs) is list,"runs must be a list")
    wanted={x["name"]:set(x["jobs"]) for x in policy["required_jobs"].values()}
    require(len(runs)==len(wanted),"incomplete or duplicate workflow runs")
    seen=set()
    run_ids=set()
    job_ids=set()
    total=0
    for run in runs:
        require(type(run) is dict and set(run)=={"name","id","head_sha","event","status","conclusion","jobs"},
                "invalid run fields")
        name=run["name"]
        require(type(name) is str and name in wanted and name not in seen,"unexpected workflow")
        seen.add(name)
        require(type(run["id"]) is int and run["id"]>0 and run["id"] not in run_ids,"invalid run id")
        run_ids.add(run["id"])
        require(run["head_sha"]==expected_head and run["event"]=="pull_request"
                and run["status"]=="completed" and run["conclusion"]=="success",
                "workflow not successful for exact PR head: "+name)
        jobs=run["jobs"]
        require(type(jobs) is list and len(jobs)==len(wanted[name]),"wrong job count: "+name)
        found=set()
        for job in jobs:
            require(type(job) is dict and set(job)=={"name","id","status","conclusion"},
                    "invalid job fields")
            j=job["name"]
            require(type(j) is str and j in wanted[name] and j not in found,"unexpected or duplicate job")
            found.add(j)
            require(type(job["id"]) is int and job["id"]>0 and job["id"] not in job_ids,"invalid job id")
            job_ids.add(job["id"])
            require(job["status"]=="completed" and job["conclusion"]=="success",
                    "required job not successful: "+j)
            total+=1
        require(found==wanted[name],"missing jobs")
    require(seen==set(wanted),"missing workflows")
    return {"schema":1,"head":expected_head,"tree":expected_tree,
            "workflow_count":len(seen),"job_count":total,"ci_snapshot":"complete_success",
            "publication_authorized":False,
            "scope":"Structural acceptance of independently retrieved CI metadata; no authenticity or publication claim."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    m=sub.add_parser("manifest")
    m.add_argument("output",type=Path)
    v=sub.add_parser("verify")
    v.add_argument("snapshot",type=Path)
    v.add_argument("--head",required=True)
    v.add_argument("--tree",required=True)
    a=p.parse_args()
    try:
        if a.action=="manifest":
            result=source_manifest()
            with a.output.open("x",encoding="utf-8") as f:
                json.dump(result,f,indent=2,sort_keys=True)
                f.write("\n")
            print(json.dumps({k:v for k,v in result.items() if k!="tracked_files"},sort_keys=True))
        else:
            with a.snapshot.open("rb") as stream:
                raw=stream.read(2*1024*1024+1)
            require(len(raw)<=2*1024*1024,"snapshot exceeds size limit")
            from adversarial_engine.studio.contracts import decode
            result=evaluate(load_policy(),decode(raw),a.head,a.tree)
            print(json.dumps(result,sort_keys=True))
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
        p.exit(2,"error: "+str(exc)+"\n")


if __name__=="__main__":
    # Direct invocation from tools/ must locate the source package.
    sys.path.insert(0,str(ROOT))
    main()
