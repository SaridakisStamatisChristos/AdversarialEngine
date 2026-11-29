"""Versioned evidence for fixed offline mathematical diagnostics.

This standalone format does not change the Campaign B suite. Verification
checks canonical bytes and replay against the installed mathematical modules.
It is not a signature, external validation, or a classification system.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform

from . import __version__
from .information import diagnostics as information
from .inference import diagnostics as inference
from .quality import diagnostics as quality
from .calibration import diagnostics as calibration

SCHEMA = 1
MAX_BYTES = 2 * 1024 * 1024
MEMBERS = ("information", "inference", "quality", "calibration")
SCOPE = "Fixed offline mathematical examples; no empirical or external validity claim."


def encode(value) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False,
                       ensure_ascii=True) + "\n").encode("utf-8")


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def build() -> dict:
    reports = {"information": information(), "inference": inference(),
               "quality": quality(), "calibration": calibration()}
    return {
        "math_suite_schema": SCHEMA,
        "engine_version": __version__,
        "runtime": {"implementation": platform.python_implementation(),
                    "python": platform.python_version(),
                    "system": platform.system(), "machine": platform.machine()},
        "scope": SCOPE,
        "reports": reports,
        "report_sha256": {name: digest(encode(reports[name])) for name in MEMBERS},
    }


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _nonfinite(value):
    raise ValueError(f"invalid JSON constant: {value}")


def verify(raw: bytes) -> dict:
    """Verify canonical encoding, member digests, and same-runtime replay.

    Exact replay is intentionally scoped to the current installed engine and
    runtime metadata. Report integrity is not cryptographic authorship.
    """
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise ValueError("invalid or oversized bundle")
    try:
        bundle = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                            parse_constant=_nonfinite)
        if not isinstance(bundle, dict) or type(bundle.get("math_suite_schema")) is not int:
            raise ValueError("invalid bundle schema")
        if bundle["math_suite_schema"] != SCHEMA:
            raise ValueError("unsupported schema")
        if set(bundle) != {"math_suite_schema","engine_version","runtime","scope",
                          "reports","report_sha256"}:
            raise ValueError("unexpected bundle fields")
        reports, hashes = bundle["reports"], bundle["report_sha256"]
        if not isinstance(reports,dict) or not isinstance(hashes,dict):
            raise ValueError("invalid report map")
        if set(reports) != set(MEMBERS) or set(hashes) != set(MEMBERS):
            raise ValueError("invalid member set")
        for name in MEMBERS:
            if not isinstance(reports[name],dict) or hashes[name] != digest(encode(reports[name])):
                raise ValueError(f"report integrity mismatch: {name}")
        if raw != encode(bundle):
            raise ValueError("noncanonical bundle")
        # Comparing bytes avoids Python equality coercing booleans and numbers.
        if raw != encode(build()):
            raise ValueError("bundle does not match local mathematical replay")
    except (RecursionError, OverflowError) as exc:
        raise ValueError("invalid JSON resource bounds") from exc
    return {"integrity":"verified","local_replay":"verified","members":len(MEMBERS),
            "bundle_sha256":digest(raw),
            "note":"Unsigned fixed examples; not evidence of origin or external validity."}


def read(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected regular non-symlink bundle file")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError("bundle exceeds size limit")
    return raw


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    for action in ("build","verify"):
        sub.add_parser(action).add_argument("path",type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "build":
            raw = encode(build())
            result = verify(raw)
            with args.path.open("xb") as f:
                f.write(raw)
        else:
            result = verify(read(args.path))
        print(json.dumps(result,sort_keys=True,allow_nan=False))
    except (ValueError,OSError,TypeError) as exc:
        parser.exit(2,f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
