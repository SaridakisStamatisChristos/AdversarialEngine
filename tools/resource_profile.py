"""Isolated Linux resource measurements for fixed offline workloads.

Peak RSS is process high-water mark, not Python heap, not simultaneous
process-tree memory. Child-worker high-water mark is separately recorded.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

CASES=("reference-million","robust-100k","evidence-roundtrip")
REPEATS=3
MAX_WALL_NS=120_000_000_000
MAX_RSS_KIB=512*1024


def require(condition,message):
    if not condition:
        raise RuntimeError(message)


def execute(case):
    from adversarial_engine.studio.service import Service
    from adversarial_engine.studio.contracts import encode
    from adversarial_engine import robust,math_suite
    from adversarial_engine.studio import evidence
    from adversarial_engine.studio.library import Library
    started=time.perf_counter_ns()
    if case=="reference-million":
        result=Service().execute({"schema":1,"operation":"reference","backend":"python",
                                  "parameters":{"sessions":1_000_000,"seed":42}})
        report=json.loads(result.data)
        require(report["aggregate_health"]["exposures"]==1_000_000,"wrong observation count")
        raw=result.data
    elif case=="robust-100k":
        report=robust.summarize(list(range(100_000)))
        require(report["count"]==100_000,"wrong sample count")
        for field in ("mean","median"):
            require(report[field]["numerator"]=="99999" and report[field]["denominator"]=="2","wrong location")
        raw=encode(report)
    elif case=="evidence-roundtrip":
        raw=evidence.pack("c5",{"mathematics.json":math_suite.encode(math_suite.build())})
        with tempfile.TemporaryDirectory() as root:
            library=Library(root)
            key=library.add(raw)["id"]
            require(Library(root).get(key)[0]==raw,"evidence bytes changed")
    else:
        raise ValueError("unknown case")
    elapsed=time.perf_counter_ns()-started
    own=resource.getrusage(resource.RUSAGE_SELF)
    children=resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"case":case,"wall_ns":elapsed,"self_peak_rss_kib":own.ru_maxrss,
            "waited_child_peak_rss_kib":children.ru_maxrss,
            "self_cpu_s":own.ru_utime+own.ru_stime,
            "waited_children_cpu_s":children.ru_utime+children.ru_stime,
            "bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child",choices=CASES)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    require(sys.platform.startswith("linux"),"Linux RSS units required")
    if args.child:
        print(json.dumps(execute(args.child),sort_keys=True,allow_nan=False))
        return 0
    require(args.output is not None,"output required")
    cpu="unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu=line.split(":",1)[1].strip()
                break
    except OSError:
        pass
    report={"schema":1,"scope":"Fixed offline workloads; no comparative or cross-host speed claim.",
            "environment":{"python":platform.python_version(),"platform":platform.platform(),
                           "machine":platform.machine(),"cpu":cpu,"logical_cpus":os.cpu_count(),
                           "github_sha":os.environ.get("GITHUB_SHA"),
                           "github_run_id":os.environ.get("GITHUB_RUN_ID")},
            "limits":{"wall_ns":MAX_WALL_NS,"peak_rss_kib_per_process":MAX_RSS_KIB},
            "cases":[]}
    all_pass=True
    for case in CASES:
        trials=[]
        for _ in range(REPEATS):
            result=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--child",case],
                                  cwd=ROOT,check=True,capture_output=True,text=True,timeout=150)
            row=json.loads(result.stdout)
            require(row["case"]==case and row["bytes"]>0,"invalid measurement")
            trials.append(row)
        identical=len({row["sha256"] for row in trials})==1
        passed=identical and all(0<row["wall_ns"]<=MAX_WALL_NS and
                                 0<row["self_peak_rss_kib"]<=MAX_RSS_KIB and
                                 0<=row["waited_child_peak_rss_kib"]<=MAX_RSS_KIB
                                 for row in trials)
        all_pass=all_pass and passed
        item={"case":case,"trials":trials,"identical":identical,"passed":passed,
              "median_wall_ns":statistics.median(r["wall_ns"] for r in trials),
              "max_self_rss_kib":max(r["self_peak_rss_kib"] for r in trials),
              "max_child_rss_kib":max(r["waited_child_peak_rss_kib"] for r in trials)}
        report["cases"].append(item)
        print(json.dumps(item,sort_keys=True,allow_nan=False),flush=True)
    report["passed"]=all_pass
    with args.output.open("x",encoding="utf-8") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")
    return 0 if all_pass else 1


if __name__=="__main__":
    raise SystemExit(main())
