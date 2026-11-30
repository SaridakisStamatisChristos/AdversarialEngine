"""Read-only evidence adapters and byte-preserving offline portability.

Imported files are never executed or placed in the executable job store.
Explicit owner-selected local paths only; no HTTP uploads or archive extraction.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import csv
import hashlib
import html
import io
import json
import math
import os
from pathlib import Path
import re
import statistics
import tempfile

from .contracts import decode, encode
from .. import suite, math_suite, robust_suite

MAX_FILE = 16 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024
MAX_PORTABLE = 46 * 1024 * 1024
MAX_NODES = 500_000
MAX_DEPTH = 32
B4_NAMES = (*suite.MEMBERS, "manifest.json")
SINGLE = {"c5": "mathematics.json", "d5": "robust-evidence.json",
          "e4": "native-evidence.json", "e5": "native-evidence.json"}
KINDS = ("b4", *SINGLE)
NOTE = "Unsigned evidence; neither authenticity nor independent scientific validity established."


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def object_keys(value, keys):
    require(type(value) is dict and set(value) == set(keys), "unexpected object fields")


def hex_digest(value, size=64):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{%d}" % size, value) is not None


def integer(value, lo=0, hi=2**64-1):
    return type(value) is int and lo <= value <= hi


def bounded_json(raw, limit=MAX_FILE):
    require(type(raw) is bytes and 0 < len(raw) <= limit, "invalid JSON byte length")
    try:
        value = decode(raw.decode("utf-8"))
    except (RecursionError, OverflowError) as exc:
        raise ValueError("JSON parser bounds exceeded") from exc
    stack = [(value, 0)]
    count = 0
    while stack:
        item, depth = stack.pop()
        count += 1
        require(count <= MAX_NODES and depth <= MAX_DEPTH, "JSON complexity exceeded")
        if type(item) is dict:
            require(len(item) <= MAX_NODES-count-len(stack), "JSON complexity exceeded")
            stack.extend((v, depth+1) for v in item.values())
        elif type(item) is list:
            require(len(item) <= MAX_NODES-count-len(stack), "JSON complexity exceeded")
            stack.extend((v, depth+1) for v in item)
        elif type(item) is float:
            require(math.isfinite(item), "nonfinite numeric value")
    require(type(value) is dict, "JSON object required")
    return value


def safe_path(path):
    path = Path(path).absolute()
    for part in (path, *path.parents):
        require(not part.is_symlink() and not getattr(part, "is_junction", lambda:False)(),
                "symlink or junction path unsupported")
    return path


def read_file(path, limit=MAX_FILE):
    path = safe_path(path)
    require(path.is_file(), "regular evidence file required")
    with path.open("rb") as stream:
        raw = stream.read(limit+1)
    require(0 < len(raw) <= limit, "evidence file exceeds bounds or is empty")
    return raw


def member_names(kind):
    if kind == "b4":
        return B4_NAMES
    require(kind in SINGLE, "unsupported evidence kind")
    return (SINGLE[kind],)


def load(kind, source):
    source = safe_path(source)
    if kind == "b4":
        require(source.is_dir(), "B4 directory required")
        # Stop on the first extra member; do not enumerate arbitrary directories.
        seen = set()
        for p in source.iterdir():
            require(p.name in B4_NAMES, "unexpected B4 member")
            seen.add(p.name)
        require(seen == set(B4_NAMES), "missing B4 member")
        members = {name:read_file(source/name) for name in B4_NAMES}
    else:
        members = {member_names(kind)[0]:read_file(source)}
    return members


def _b4(members, parsed):
    m = parsed["manifest.json"]
    object_keys(m, ("suite_schema","engine_version","runtime","parameters",
                    "fixture_sha256","members","scope"))
    require(type(m["suite_schema"]) is int and m["suite_schema"] == 1, "unsupported B4 schema")
    object_keys(m["members"], suite.MEMBERS)
    for name in suite.MEMBERS:
        object_keys(m["members"][name], ("sha256","bytes"))
    # Only fixed local names, no imported paths. Original verifier is unchanged.
    with tempfile.TemporaryDirectory() as root:
        path = Path(root)
        for name in B4_NAMES:
            (path/name).write_bytes(members[name])
        suite.verify(path)
    return {"verification":"hash_consistency", "schema":1,
            "fixture_sha256":m["fixture_sha256"]}


def _replay(kind, raw, parsed):
    module = math_suite if kind == "c5" else robust_suite
    key = "math_suite_schema" if kind == "c5" else "robust_suite_schema"
    object_keys(parsed, (key,"engine_version","runtime","scope","reports","report_sha256"))
    require(type(parsed[key]) is int and parsed[key] == 1, "unsupported replay schema")
    require(len(raw) <= module.MAX_BYTES, "replay evidence exceeds limit")
    object_keys(parsed["reports"], module.MEMBERS)
    object_keys(parsed["report_sha256"], module.MEMBERS)
    object_keys(parsed["runtime"], ("implementation","python","system","machine"))
    require(all(type(v) is str and len(v) <= 256 for v in parsed["runtime"].values()),
            "invalid runtime metadata")
    require(type(parsed["engine_version"]) is str and len(parsed["engine_version"]) <= 256,
            "invalid engine version")
    require(parsed["scope"] == module.build()["scope"], "unexpected evidence scope")
    for name in module.MEMBERS:
        report = parsed["reports"][name]
        require(type(report) is dict and parsed["report_sha256"][name] == digest(module.encode(report)),
                "member hash mismatch")
    require(raw == module.encode(parsed), "noncanonical replay evidence")
    expected = module.build()
    if any(parsed[k] != expected[k] for k in ("engine_version","runtime")):
        return {"verification":"hash_consistency_incompatible_runtime", "schema":1}
    module.verify(raw)
    return {"verification":"local_replay", "schema":1}


def _timing(value):
    object_keys(value, ("min_ns","median_ns","max_ns","raw_ns"))
    raw = value["raw_ns"]
    require(type(raw) is list and len(raw)==5 and all(integer(x,1) for x in raw),
            "invalid timing trials")
    for name,expected in (("min_ns",min(raw)),("median_ns",statistics.median(raw)),("max_ns",max(raw))):
        require(integer(value[name],1) and value[name]==expected, "inconsistent timing summary")


def _native(kind, value):
    version = 1 if kind=="e4" else 2
    object_keys(value, ("schema","source_commit","source_tree","workflow_run","job",
                        "artifact","artifact_archive_sha256","source","cases"))
    require(type(value["schema"]) is int and value["schema"]==version, "unsupported native ledger")
    require(hex_digest(value["source_commit"],40) and hex_digest(value["source_tree"],40)
            and hex_digest(value["artifact_archive_sha256"]), "invalid source digests")
    require(all(integer(value[k],1) for k in ("workflow_run","job","artifact")),
            "invalid evidence identifiers")
    require(type(value["source"]) is str and 0 < len(value["source"]) <= 4096,
            "invalid evidence description")
    cases = value["cases"]
    require(type(cases) is list and 1 <= len(cases) <= 100, "invalid cases")
    names = set()
    for case in cases:
        object_keys(case, ("case","n","timings"))
        name = case["case"]
        require(type(name) is str and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,63}",name)
                and name not in names and integer(case["n"],1,100000), "invalid case")
        names.add(name)
        keys = ["case","native_four_cli_processes","native_kernel","python_four_scalar_api_calls"]
        kernels = ["mean","median","mad","iqr","serial"]
        if version==2:
            keys.append("native_one_summary_cli_process")
            kernels.append("summary")
        t = case["timings"]
        object_keys(t, keys)
        require(t["case"] == name, "case identity mismatch")
        object_keys(t["native_kernel"], kernels)
        for k in kernels:
            _timing(t["native_kernel"][k])
        for k in keys:
            if k not in ("case","native_kernel"):
                _timing(t[k])
    return {"verification":"structural_only", "schema":version,
            "source_commit":value["source_commit"],
            "note":"Timing arithmetic checked; original artifact and execution not independently authenticated."}


def inspect(kind, members):
    require(type(members) is dict and set(members)==set(member_names(kind)), "invalid member set")
    require(all(type(raw) is bytes for raw in members.values()) and
            sum(map(len,members.values()))<=MAX_TOTAL, "evidence total exceeds limit")
    parsed = {name:bounded_json(raw) for name,raw in members.items()}
    if kind=="b4":
        status = _b4(members,parsed)
    elif kind in ("c5","d5"):
        name = member_names(kind)[0]
        status = _replay(kind,members[name],parsed[name])
    else:
        status = _native(kind,parsed[member_names(kind)[0]])
    return {"kind":kind, **status, "members":{name:{"bytes":len(raw),"sha256":digest(raw)}
                    for name,raw in sorted(members.items())},
            "authenticity":"unverified", "scope":NOTE}


def pack(kind, members):
    inspect(kind,members)
    return encode({"portable_schema":1,"kind":kind,
                   "members":{name:{"sha256":digest(raw),
                                    "base64":base64.b64encode(raw).decode("ascii")}
                              for name,raw in members.items()}})


def unpack(raw):
    value = bounded_json(raw,MAX_PORTABLE)
    object_keys(value, ("portable_schema","kind","members"))
    require(type(value["portable_schema"]) is int and value["portable_schema"]==1,
            "unsupported portable schema")
    kind = value["kind"]
    require(type(kind) is str and kind in KINDS, "unsupported portable evidence kind")
    object_keys(value["members"],member_names(kind))
    members = {}
    total = 0
    for name,entry in value["members"].items():
        object_keys(entry, ("sha256","base64"))
        encoded = entry["base64"]
        require(type(encoded) is str and len(encoded)<=4*((MAX_FILE+2)//3), "invalid encoded size")
        try:
            data = base64.b64decode(encoded,validate=True)
        except (ValueError,binascii.Error) as exc:
            raise ValueError("invalid base64") from exc
        total += len(data)
        require(len(data)<=MAX_FILE and total<=MAX_TOTAL and digest(data)==entry["sha256"]
                and base64.b64encode(data).decode("ascii")==encoded, "portable member integrity mismatch")
        members[name] = data
    inspect(kind,members)
    return kind,members


def publish(path, raw):
    """Stage in destination parent, publish via exclusive hard link.

    Filesystems without hard links fail closed. No existing file overwritten.
    Abrupt interruption may leave an unlinked staging filename, never a partial
    destination. Concurrent hostile filesystem mutation is outside scope.
    """
    path = safe_path(path)
    require(path.parent.is_dir(), "destination parent must exist")
    fd, temp = tempfile.mkstemp(prefix=".ae-stage-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp,path)
    finally:
        os.unlink(temp)


def export_csv(kind,members):
    status = inspect(kind,members)
    require(kind in ("e4","e5"), "CSV supported only for native timing tables")
    v = bounded_json(members[member_names(kind)[0]])
    out = io.StringIO(newline="")
    w = csv.writer(out,lineterminator="\n")
    w.writerow(("case","n","metric","min_ns","median_ns","max_ns","raw_ns",
                "source_commit","verification","scope"))
    for c in v["cases"]:
        t = c["timings"]
        series = [(f"kernel_{k}",x) for k,x in sorted(t["native_kernel"].items())]
        series += [(k,x) for k,x in sorted(t.items()) if k not in ("case","native_kernel")]
        for k,x in series:
            w.writerow((c["case"],c["n"],k,x["min_ns"],x["median_ns"],x["max_ns"],
                        ";".join(map(str,x["raw_ns"])),v["source_commit"],status["verification"],NOTE))
    return out.getvalue().encode("utf-8")


def export_html(kind,members):
    summary = inspect(kind,members)
    text = html.escape(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False))
    return ("<!doctype html><html lang='en'><meta charset='utf-8'>"
            "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; base-uri 'none'; form-action 'none'\">"
            "<title>Offline evidence inspection</title><h1>Offline evidence inspection</h1>"
            "<p>Inspection summary only. Original bytes are in the portable JSON package.</p>"
            "<pre>"+text+"</pre></html>\n").encode("utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action",required=True)
    for action in ("inspect","export","csv","html"):
        a = sub.add_parser(action)
        a.add_argument("kind",choices=KINDS)
        a.add_argument("source",type=Path)
        if action!="inspect":
            a.add_argument("destination",type=Path)
    a = sub.add_parser("import")
    a.add_argument("source",type=Path)
    a.add_argument("destination",type=Path)
    try:
        args = p.parse_args(argv)
        if args.action=="import":
            kind,members = unpack(read_file(args.source,MAX_PORTABLE))
            # Import creates a new portable library file, not executable records.
            publish(args.destination,pack(kind,members))
        else:
            kind = args.kind
            members = load(kind,args.source)
            if args.action!="inspect":
                fn = {"export":pack,"csv":export_csv,"html":export_html}[args.action]
                publish(args.destination,fn(kind,members))
        print(json.dumps(inspect(kind,members),sort_keys=True,allow_nan=False))
    except (ValueError,OSError,TypeError,KeyError,RecursionError) as exc:
        p.exit(2,f"error: {exc}\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
