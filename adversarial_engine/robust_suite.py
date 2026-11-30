"""Consolidated evidence for fixed offline measurement statistics.

The earlier science and mathematical evidence formats remain unchanged.
Verification checks canonical local replay, not historical authenticity.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform

from . import __version__
from .robust import diagnostics as descriptive
from .robust_benchmark import diagnostics as comparison
from .math_suite import encode

SCHEMA = 1
MAX_BYTES = 2 * 1024 * 1024
MEMBERS = ("descriptive", "comparison")
SCOPE = "Fixed fictional instrument measurements; descriptive evidence only."


def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def build() -> dict:
    reports = {"descriptive": descriptive(), "comparison": comparison()}
    return {
        "robust_suite_schema": SCHEMA,
        "engine_version": __version__,
        "runtime": {"implementation": platform.python_implementation(),
                    "python": platform.python_version(),
                    "system": platform.system(), "machine": platform.machine()},
        "scope": SCOPE,
        "reports": reports,
        "report_sha256": {name: _digest(encode(reports[name])) for name in MEMBERS},
    }


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _nonfinite(value):
    raise ValueError(f"nonfinite JSON constant: {value}")


def verify(raw: bytes) -> dict:
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise ValueError("invalid or oversized bundle")
    try:
        bundle = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                            parse_constant=_nonfinite)
        if not isinstance(bundle, dict) or set(bundle) != {
            "robust_suite_schema", "engine_version", "runtime", "scope",
            "reports", "report_sha256"
        }:
            raise ValueError("invalid bundle fields")
        if type(bundle["robust_suite_schema"]) is not int or bundle["robust_suite_schema"] != SCHEMA:
            raise ValueError("unsupported schema")
        reports, hashes = bundle["reports"], bundle["report_sha256"]
        if not isinstance(reports, dict) or not isinstance(hashes, dict):
            raise ValueError("invalid report map")
        if set(reports) != set(MEMBERS) or set(hashes) != set(MEMBERS):
            raise ValueError("invalid member set")
        for name in MEMBERS:
            if not isinstance(reports[name], dict) or hashes[name] != _digest(encode(reports[name])):
                raise ValueError(f"report integrity mismatch: {name}")
        if raw != encode(bundle):
            raise ValueError("noncanonical bundle")
        if raw != encode(build()):
            raise ValueError("bundle does not match local replay")
    except (RecursionError, OverflowError) as exc:
        raise ValueError("invalid JSON resource bounds") from exc
    return {"integrity": "verified", "local_replay": "verified",
            "members": len(MEMBERS), "bundle_sha256": _digest(raw),
            "note": "Unsigned fixed examples; not independent scientific validation."}


def read(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected regular non-symlink file")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("bundle exceeds size limit")
    return raw


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("build", "verify"):
        sub.add_parser(action).add_argument("path", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "build":
            raw = encode(build())
            result = verify(raw)
            with args.path.open("xb") as f:
                f.write(raw)
        else:
            result = verify(read(args.path))
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except (ValueError, OSError, TypeError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
