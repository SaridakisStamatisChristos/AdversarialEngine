"""Verify the exact wheel payload, then install and exercise it outside the checkout."""
import argparse
import base64
import csv
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import venv
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def require(condition,message):
    if not condition:
        raise RuntimeError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_wheel(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        require(len(names)==len(set(names)),"duplicate wheel members")
        require(all(not n.startswith("/") and ".." not in n.split("/") and "\\" not in n for n in names),
                "unsafe wheel member")
        records=[n for n in names if n.endswith(".dist-info/RECORD")]
        require(len(records)==1,"missing wheel RECORD")
        record=records[0]
        rows=list(csv.reader(io.StringIO(z.read(record).decode("utf-8"))))
        require(all(len(row)==3 for row in rows),"invalid wheel RECORD row")
        require(len(rows)==len(names) and {r[0] for r in rows}==set(names),"wheel RECORD coverage mismatch")
        for name,checksum,size in rows:
            if name==record:
                require(not checksum and not size,"RECORD self entry")
                continue
            raw=z.read(name)
            wanted="sha256="+base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode("ascii").rstrip("=")
            require(checksum==wanted and size==str(len(raw)),"wheel RECORD mismatch: "+name)
        source=ROOT/"adversarial_engine"
        expected={p.relative_to(ROOT).as_posix():p.read_bytes() for p in source.rglob("*")
                  if p.is_file() and p.suffix in (".py",".html",".css",".js",".json")
                  and "__pycache__" not in p.parts}
        installed={n for n in names if n.startswith("adversarial_engine/")}
        require(installed==set(expected),"missing or unexpected application wheel payload")
        for name,raw in expected.items():
            require(z.read(name)==raw,"application payload differs from checkout: "+name)
        info=record.rsplit("/",1)[0]
        meta=z.read(info+"/METADATA").decode("utf-8")
        require(not any(line.startswith("Requires-Dist:") for line in meta.splitlines()),
                "unexpected runtime dependency")
        require("Tag: py3-none-any" in z.read(info+"/WHEEL").decode("utf-8"),
                "unexpected platform dependency")
        return {"wheel_sha256":digest(path.read_bytes()),
                "payload_sha256":{n:digest(raw) for n,raw in sorted(expected.items())},
                "wheel_members":len(names)}


def run(args,cwd,env,timeout=60):
    r=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
    if r.returncode:
        raise RuntimeError(str(args)+" failed: "+r.stderr.decode("utf-8",errors="replace"))
    return r.stdout


def smoke(path):
    with tempfile.TemporaryDirectory() as temp:
        base=Path(temp)
        outside=base/"outside"
        outside.mkdir()
        environment=base/"venv"
        venv.EnvBuilder(with_pip=True,clear=False).create(environment)
        bindir=environment/("Scripts" if os.name=="nt" else "bin")
        python=bindir/("python.exe" if os.name=="nt" else "python")
        env=dict(os.environ)
        for key in ("PYTHONPATH","PYTHONHOME"):
            env.pop(key,None)
        env.update({"PIP_NO_INDEX":"1","PIP_DISABLE_PIP_VERSION_CHECK":"1",
                    "PYTHONNOUSERSITE":"1"})
        run([python,"-m","pip","install","--no-index","--no-deps",path],outside,env)
        run([python,"-m","pip","check"],outside,env)
        module=run([python,"-I","-c","import adversarial_engine; print(adversarial_engine.__file__)"],outside,env).decode().strip()
        require(Path(module).resolve().is_relative_to(environment.resolve()),"not importing installed wheel")
        for command in ("ae-research","ae-experiment","ae-studio","ae-evidence"):
            exe=bindir/(command+(".exe" if os.name=="nt" else ""))
            run([exe,"--help"],outside,env)
        report=json.loads(run([python,"-I","-m","adversarial_engine","--sessions","20"],outside,env))
        require(report["aggregate_health"]["exposures"]==20,"reference mismatch")
        exact=json.loads(run([python,"-I","-m","adversarial_engine.studio","measurement_summary"],outside,env))
        require(exact["values"]["median"]=={"numerator":"12","denominator":"1"},"exact summary mismatch")
        workspace=outside/"workspace"
        with tempfile.TemporaryFile() as logs:
            server=subprocess.Popen([str(python),"-I","-m","adversarial_engine.studio.http",
                                     "--port","0","--workspace",str(workspace)],cwd=outside,
                                    env=env,stdout=logs,stderr=logs)
            try:
                deadline=time.monotonic()+15
                origin=None
                while time.monotonic()<deadline and server.poll() is None:
                    logs.seek(0)
                    lines=logs.read().decode("utf-8",errors="replace").splitlines()
                    origin=next((x for x in lines if x.startswith("http://127.0.0.1:")),None)
                    if origin:
                        break
                    time.sleep(.05)
                require(origin is not None,"installed studio did not start")
                port=int(origin.rsplit(":",1)[1])
                def request(method,url,body=None,token=None):
                    c=http.client.HTTPConnection("127.0.0.1",port,timeout=10)
                    try:
                        headers={} if token is None else {"Content-Type":"application/json",
                            "Origin":origin,"X-Studio-Token":token}
                        c.request(method,url,body=body,headers=headers)
                        r=c.getresponse()
                        return r.status,r.read()
                    finally:
                        c.close()
                for url in ("/","/app.js","/style.css","/api/benchmarks",
                            "/api/evidence/ledger/e4/portable","/api/evidence/ledger/e5/csv"):
                    status,raw=request("GET",url)
                    require(status==200 and raw,"installed route failed: "+url)
                status,raw=request("GET","/api/config")
                require(status==200,"configuration failed")
                token=json.loads(raw)["token"]
                payload=json.dumps({"schema":1,"operation":"measurement_summary",
                                    "backend":"python","parameters":{}}).encode()
                status,raw=request("POST","/api/jobs",payload,token)
                require(status==202,"job rejected")
                key=json.loads(raw)["id"]
                deadline=time.monotonic()+15
                state={}
                while time.monotonic()<deadline:
                    status,raw=request("GET","/api/jobs/"+key)
                    require(status==200,"job lookup failed")
                    state=json.loads(raw)
                    if state["status"] in ("completed","failed","cancelled"):
                        break
                    time.sleep(.05)
                require(state.get("status")=="completed","installed worker failed")
                require(json.loads(state["result"]["text"])==exact,"installed worker output mismatch")
                status,raw=request("GET","/api/evidence/ledger/e5/portable")
                require(status==200,"ledger export failed")
                status,reply=request("POST","/api/evidence/import",raw,token)
                require(status==201,"installed import failed")
                item=json.loads(reply)["id"]
                status,copy=request("GET","/api/evidence/item/"+item+"/portable")
                require(status==200 and copy==raw,"installed evidence bytes differ")
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
        return {"clean_environment":"passed","runtime_dependencies":0,
                "reference_observations":20,"exact_worker":"passed",
                "studio_http":"passed","portable_evidence":"byte_identical"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("wheel_dir",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    wheels=list(a.wheel_dir.resolve().glob("*.whl"))
    require(len(wheels)==1,"expected one wheel")
    report={"schema":1,"wheel":wheels[0].name,"commit":os.environ.get("GITHUB_SHA"),
            "python":sys.version.split()[0],**verify_wheel(wheels[0]),**smoke(wheels[0])}
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k!="payload_sha256"},sort_keys=True))


if __name__=="__main__":
    main()
