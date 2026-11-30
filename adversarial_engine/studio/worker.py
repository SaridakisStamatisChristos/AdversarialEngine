"""Private Python worker. Invoked only with a validated bounded request."""
from fractions import Fraction
import json
from pathlib import Path
import sys
import tempfile
from .. import core, evaluation, benchmark, defensive, suite, math_suite, robust_suite, robust
from .contracts import MAX_OUTPUT, encode
from .registry import validate

# Fixed fictional measurements, expressed as millionth-unit ticks.
MEASUREMENTS = ((10_000_000,11_000_000,12_000_000,13_000_000,14_000_000),
                (10_000_000,11_000_000,12_000_000,13_000_000,100_000_000),
                (7_000_000,7_000_000,7_000_000), (100_000,200_000,300_000))


def measurement(case):
    values = [Fraction(x, 10**6) for x in MEASUREMENTS[case]]
    return tuple(f(values) for f in (robust.mean, robust.median,
                                      robust.median_absolute_deviation, robust.interquartile_range))


def measurement_data(case, values):
    return encode({"measurement_schema": 1, "case": case,
                   "values": {k: {"numerator": str(v.numerator), "denominator": str(v.denominator)}
                              for k,v in zip(("mean","median","mad","iqr"),values)}})


def execute(req):
    p = dict(req.parameters)
    op = req.operation
    if req.backend != "python":
        raise ValueError("Python worker only")
    if op in ("reference", "replicated", "corpus", "aggregate_diagnostics"):
        fn = {"reference":core.run, "replicated":evaluation.evaluate,
              "corpus":benchmark.benchmark, "aggregate_diagnostics":defensive.benchmark}[op]
        return "generated", suite.encode(fn(**p))
    if op == "scientific_bundle":
        reports = suite.build(**p)
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"bundle"
            suite.publish(path,reports)
            suite.verify(path)
        # Exact UTF-8 bytes survive the outer JSON envelope.
        return "hash_consistency", encode({k:v.decode("utf-8") for k,v in reports.items()})
    if op in ("mathematics", "robust_statistics"):
        module = math_suite if op == "mathematics" else robust_suite
        data = math_suite.encode(module.build())
        module.verify(data)
        return "local_replay", data
    if op == "measurement_summary":
        return "generated", measurement_data(p["case"],measurement(p["case"]))
    raise ValueError("unsupported operation")


def main():
    try:
        if len(sys.argv) != 2 or len(sys.argv[1]) > 4096:
            raise ValueError("invalid worker request")
        req = validate(json.loads(sys.argv[1]))
        verified, data = execute(req)
        if len(data) > MAX_OUTPUT:
            raise ValueError("output exceeds limit")
        sys.stdout.buffer.write(verified.encode("ascii")+b"\n"+data)
        sys.stdout.buffer.flush()
        return 0
    except Exception:
        # Never echo arbitrary inputs or local paths to the application client.
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
