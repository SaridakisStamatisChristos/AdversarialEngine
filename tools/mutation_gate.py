"""Targeted source mutation campaign; never edit the checked-out tree.

A mutant is killed only by the designated assertion test failing. Syntax,
import, runtime errors and timeout are distinct infrastructure failures.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
# Frozen, one-site mutations against the documented contracts.
# (id, module path, old source, replacement, designated test)
MUTANTS=(
    ("M01-even-median","robust.py",
     "return (sorted_values[middle-1]+sorted_values[middle])/2",
     "return sorted_values[middle]","test_exact_median_and_trim"),
    ("M02-trim-tail","estimators.py",
     "return sum(xs[trim:n-trim], Fraction(0)) / (n-2*trim)",
     "return sum(xs[trim:n-trim], Fraction(0)) / n","test_exact_median_and_trim"),
    ("M03-retained-upper","bounds.py",
     "(xs[j+uncertain]+xs[k+uncertain])/2",
     "(xs[j]+xs[k])/2","test_retained_bounds_enumeration"),
    ("M04-binomial-tail","inference.py",
     "2 * sum(comb(n,k) for k in range(min(successes,n-successes)+1))",
     "sum(comb(n,k) for k in range(min(successes,n-successes)+1))","test_binomial_enumeration"),
    ("M05-fisher-tie","inference.py",
     "if (w := weight(x)) <= observed",
     "if (w := weight(x)) < observed","test_fisher_enumeration"),
    ("M06-holm-running","inference.py",
     "running = max(running, min(Fraction(1),(len(values)-i)*values[index]))",
     "running = min(Fraction(1),(len(values)-i)*values[index])","test_holm_oracle"),
    ("M07-bool-parameter","studio/registry.py",
     "if type(value) is not int or not lo <= value <= hi:",
     "if not isinstance(value,int) or not lo <= value <= hi:","test_request_boundaries"),
    ("M08-duplicate-json","studio/contracts.py",
     'if k in result:\n                raise ValueError("duplicate JSON field")',
     "if k in result:\n                pass","test_strict_json"),
    ("M09-portable-digest","studio/evidence.py",
     'and digest(data)==entry["sha256"]',
     "and True","test_portable_hash_and_members"),
    ("M10-depth-budget","studio/evidence.py",
     "count <= MAX_NODES and depth <= MAX_DEPTH",
     "count <= MAX_NODES","test_depth_budget"),
)


def run_test(root,method=None):
    target="test_g2_adversarial"+(".Adversarial."+method if method else "")
    env=dict(os.environ)
    env["PYTHONPATH"]=str(root)
    env["PYTHONDONTWRITEBYTECODE"]="1"
    return subprocess.run([sys.executable,"-m","unittest","-v",target],
                          cwd=root/"tests",env=env,capture_output=True,text=True,timeout=90)


def main():
    report={"schema":1,"scope":"Ten fixed single-site mutations; not a whole-project mutation score.",
            "baseline":"pending","mutants":[]}
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        shutil.copytree(ROOT/"adversarial_engine",root/"adversarial_engine",
                        ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        (root/"tests").mkdir()
        shutil.copy2(ROOT/"tests/test_g2_adversarial.py",root/"tests/test_g2_adversarial.py")
        baseline=run_test(root)
        if baseline.returncode:
            print(baseline.stdout+baseline.stderr,file=sys.stderr)
            raise SystemExit("baseline failed")
        report["baseline"]="passed"
        for mid,relative,old,new,method in MUTANTS:
            path=root/"adversarial_engine"/relative
            original=path.read_text(encoding="utf-8")
            if original.count(old)!=1:
                raise SystemExit("mutation anchor not unique: "+mid)
            changed=original.replace(old,new,1)
            compile(changed,str(path),"exec")
            try:
                path.write_text(changed,encoding="utf-8")
                result=run_test(root,method)
            finally:
                path.write_text(original,encoding="utf-8")
            log=result.stdout+result.stderr
            if result.returncode==0:
                status="survived"
            elif result.returncode==1 and "FAIL: "+method+" (" in log and "ERROR:" not in log and "AssertionError" in log:
                status="killed"
            else:
                status="invalid"
            report["mutants"].append({"id":mid,"test":method,"status":status,
                                     "module":relative})
            print(mid,status,flush=True)
            if status!="killed":
                print(log,file=sys.stderr)
        restored=run_test(root)
        report["restored_baseline"]="passed" if restored.returncode==0 else "failed"
    report["killed"]=sum(m["status"]=="killed" for m in report["mutants"])
    report["total"]=len(MUTANTS)
    out=Path(sys.argv[1]) if len(sys.argv)==2 else None
    if out is not None:
        with out.open("x",encoding="utf-8") as stream:
            json.dump(report,stream,indent=2,sort_keys=True)
            stream.write("\n")
    print(json.dumps(report,sort_keys=True))
    return 0 if report["killed"]==len(MUTANTS) and report["restored_baseline"]=="passed" else 1


if __name__=="__main__":
    raise SystemExit(main())
