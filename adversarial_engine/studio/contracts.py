"""Strict versioned requests for the local research studio."""
from dataclasses import dataclass
import hashlib
import json

SCHEMA = 1
MAX_OUTPUT = 8 * 1024 * 1024
SCOPE = "Offline fictional research and generic mathematical diagnostics only."


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


@dataclass(frozen=True)
class Request:
    operation: str
    backend: str
    parameters: tuple[tuple[str, int], ...]

    def payload(self):
        return {"schema": SCHEMA, "operation": self.operation,
                "backend": self.backend, "parameters": dict(self.parameters)}

    @property
    def fingerprint(self):
        return hashlib.sha256(encode(self.payload())).hexdigest()


@dataclass(frozen=True)
class Result:
    fingerprint: str
    backend: str
    kind: str
    verification: str
    data: bytes

    @property
    def digest(self):
        return hashlib.sha256(self.data).hexdigest()


class JobError(RuntimeError):
    """Bounded, safe local operation failure."""


class Cancelled(JobError):
    """Cancellation requested before result publication."""
