"""Allowlisted application capabilities; no caller-supplied commands."""
from dataclasses import dataclass
from types import MappingProxyType
from .contracts import Request, SCHEMA

SESSIONS = (1, 10_000_000, 10_000)
SEED = (0, 2**64-1, 42)
REPLICATES = (2, 200, 20)
CUTOFF = (1, 10_000, 5)


@dataclass(frozen=True)
class Capability:
    operation: str
    kind: str
    fields: tuple
    backends: tuple = ("python",)
    timeout: int = 120


def cap(operation, kind="report", fields=(), backends=("python",), timeout=120):
    return Capability(operation, kind, tuple(fields), backends, timeout)


CAPABILITIES = MappingProxyType({c.operation: c for c in (
    cap("reference", fields=(("sessions", SESSIONS), ("seed", SEED))),
    cap("replicated", fields=(("sessions", SESSIONS), ("replicates", REPLICATES), ("seed", SEED))),
    cap("corpus", fields=(("k", CUTOFF),)),
    cap("aggregate_diagnostics", fields=(("k", CUTOFF),)),
    cap("scientific_bundle", "bundle", (("sessions", SESSIONS), ("replicates", REPLICATES),
                                        ("seed", SEED), ("k", CUTOFF))),
    cap("mathematics", "math_evidence"),
    cap("robust_statistics", "robust_evidence"),
    cap("measurement_summary", fields=(("case", (0, 3, 0)),), backends=("python", "native"), timeout=15),
)})


def validate(raw):
    if type(raw) is not dict or set(raw) != {"schema", "operation", "backend", "parameters"}:
        raise ValueError("invalid request fields")
    if type(raw["schema"]) is not int or raw["schema"] != SCHEMA:
        raise ValueError("unsupported schema")
    op, backend, params = raw["operation"], raw["backend"], raw["parameters"]
    if type(op) is not str or op not in CAPABILITIES:
        raise ValueError("unsupported operation")
    c = CAPABILITIES[op]
    if type(backend) is not str or backend not in c.backends:
        raise ValueError("unsupported backend")
    if type(params) is not dict or set(params) - {name for name, _ in c.fields}:
        raise ValueError("unsupported parameters")
    normalized = {}
    for name, (lo, hi, default) in c.fields:
        value = params.get(name, default)
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError("invalid parameter: " + name)
        normalized[name] = value
    if op in ("replicated", "scientific_bundle") and normalized["sessions"]*normalized["replicates"] > 10_000_000:
        raise ValueError("total observation budget exceeded")
    return Request(op, backend, tuple(sorted(normalized.items())))
