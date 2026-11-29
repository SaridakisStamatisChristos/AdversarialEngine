"""Reproducible, offline consolidation of the fictional research diagnostics."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform

from . import __version__
from .core import run
from .evaluation import evaluate
from .benchmark import benchmark as lexical
from .defensive import benchmark as defensive

SCHEMA = 1
MAX_BYTES = 16 * 1024 * 1024
MEMBERS = ("reference.json", "replicated.json", "lexical.json", "defensive.json")


def encode(data: dict) -> bytes:
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build(sessions: int = 10000, replicates: int = 20, seed: int = 42, k: int = 5) -> dict[str, bytes]:
    """Return canonical report bytes and a manifest. No filesystem mutation."""
    # Validate via the bounded evaluators before publishing any output.
    results = (run(sessions, seed), evaluate(sessions, replicates, seed), lexical(k), defensive(k))
    if results[2]["fixture_sha256"] != results[3]["fixture_sha256"]:
        raise ValueError("fixture identity mismatch")
    reports = {name: encode(data) for name, data in zip(MEMBERS, results)}
    manifest = {
        "suite_schema": SCHEMA, "engine_version": __version__,
        "runtime": {"implementation": platform.python_implementation(),
                    "python": platform.python_version(), "system": platform.system(),
                    "machine": platform.machine()},
        "parameters": {"sessions": sessions, "replicates": replicates, "seed": seed, "k": k},
        "fixture_sha256": results[2]["fixture_sha256"],
        "members": {name: {"sha256": digest(raw), "bytes": len(raw)}
                    for name, raw in reports.items()},
        "scope": "Offline fictional diagnostic evidence; no claims about real search services.",
    }
    reports["manifest.json"] = encode(manifest)
    return reports


def publish(path: Path, reports: dict[str, bytes]) -> None:
    """Exclusive output directory; manifest written last as completion marker.

    A failed publication may leave an incomplete directory, never an overwritten
    prior bundle. Verification rejects missing or altered members.
    """
    if set(reports) != set(MEMBERS) | {"manifest.json"}:
        raise ValueError("unexpected report set")
    path.mkdir(exist_ok=False)
    for name in (*MEMBERS, "manifest.json"):
        with (path / name).open("xb") as f:
            f.write(reports[name])


def read_bounded(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected regular non-symlink file")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("report exceeds size limit")
    return raw


def verify(path: Path) -> dict:
    """Check integrity and manifest shape, not authenticity or scientific validity."""
    if path.is_symlink() or not path.is_dir():
        raise ValueError("expected bundle directory")
    if {p.name for p in path.iterdir()} != set(MEMBERS) | {"manifest.json"}:
        raise ValueError("missing or unexpected bundle members")
    manifest = json.loads(read_bounded(path / "manifest.json"))
    if not isinstance(manifest, dict) or type(manifest.get("suite_schema")) is not int or manifest["suite_schema"] != SCHEMA:
        raise ValueError("unsupported manifest schema")
    members = manifest.get("members")
    if not isinstance(members, dict) or set(members) != set(MEMBERS):
        raise ValueError("invalid manifest member set")
    parsed = {}
    for name in MEMBERS:
        entry = members[name]
        raw = read_bounded(path / name)
        if not isinstance(entry, dict) or type(entry.get("bytes")) is not int or entry["bytes"] != len(raw) or entry.get("sha256") != digest(raw):
            raise ValueError(f"integrity mismatch: {name}")
        data = json.loads(raw, parse_constant=_reject_constant)
        if not isinstance(data, dict):
            raise ValueError(f"invalid report object: {name}")
        parsed[name] = data
    fixtures = manifest.get("fixture_sha256")
    if not isinstance(fixtures,str) or len(fixtures) != 64 or any(c not in "0123456789abcdef" for c in fixtures):
        raise ValueError("invalid fixture digest")
    if any(parsed[name].get("fixture_sha256") != fixtures for name in ("lexical.json","defensive.json")):
        raise ValueError("fixture identity mismatch")
    params = manifest.get("parameters")
    if not isinstance(params,dict) or set(params) != {"sessions","replicates","seed","k"} or any(type(v) is not int for v in params.values()):
        raise ValueError("invalid parameters")
    r, e, l, d = (parsed[name] for name in MEMBERS)
    if (r.get("sessions"),r.get("seed"),e.get("sessions_per_replicate"),e.get("replicates"),e.get("master_seed"),d.get("cutoff")) != (params["sessions"],params["seed"],params["sessions"],params["replicates"],params["seed"],params["k"]):
        raise ValueError("parameter mismatch")
    if not isinstance(l.get("collections"),list) or not l["collections"] or any(not isinstance(c,dict) or c.get("cutoff") != params["k"] for c in l["collections"]):
        raise ValueError("lexical cutoff mismatch")
    return {"integrity": "verified", "members": len(MEMBERS), "fixture_sha256": fixtures,
            "note": "Unsigned manifest: consistency check, not proof of origin or validity."}


def _reject_constant(value):
    raise ValueError(f"nonfinite JSON constant: {value}")


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action",required=True)
    b = sub.add_parser("build")
    b.add_argument("directory",type=Path)
    b.add_argument("--sessions",type=int,default=10000)
    b.add_argument("--replicates",type=int,default=20)
    b.add_argument("--seed",type=int,default=42)
    b.add_argument("--k",type=int,default=5)
    v = sub.add_parser("verify")
    v.add_argument("directory",type=Path)
    a = p.parse_args(argv)
    try:
        if a.action == "build":
            reports = build(a.sessions,a.replicates,a.seed,a.k)
            publish(a.directory,reports)
        print(json.dumps(verify(a.directory),sort_keys=True,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        p.exit(2,f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
