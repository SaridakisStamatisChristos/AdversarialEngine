"""Frozen offline E5 paired exact-kernel and end-to-end measurements."""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from adversarial_engine import robust

SEED = 0xAE4001
REPETITIONS = 5
SCALE = 10**6
LIMIT = 10**18
OPS = {"mean": robust.mean, "median": robust.median,
       "mad": robust.median_absolute_deviation, "iqr": robust.interquartile_range}
CASES = (
    ("mixed32", 32, "mixed"), ("mixed4096", 4096, "mixed"),
    ("mixed100000", 100000, "mixed"), ("ordered100000", 100000, "ordered"),
    ("constant100000", 100000, "constant"), ("extremes100000", 100000, "extremes"),
)


def sample(n, pattern):
    rng = random.Random(SEED)
    if pattern == "mixed":
        return [rng.randrange(-LIMIT, LIMIT+1) for _ in range(n)]
    if pattern == "ordered":
        return sorted(sample(n, "mixed"))
    if pattern == "constant":
        return [123456789] * n
    if pattern == "extremes":
        return [-LIMIT, LIMIT, -LIMIT+1, LIMIT-1] * (n//4)
    raise ValueError(pattern)


def wire(q):
    return f"{q.numerator}/{q.denominator}"


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def process(binary, data):
    run = subprocess.run([str(binary)], input=data, capture_output=True, timeout=120)
    if run.returncode != 0 or run.stderr:
        raise RuntimeError(f"native process failed: {run.returncode} {run.stderr[:500]!r}")
    return run.stdout


def stats(raw):
    if len(raw) != REPETITIONS or any(type(x) is not int or x < 0 for x in raw):
        raise ValueError("invalid trial evidence")
    return {"raw_ns": raw, "median_ns": statistics.median(raw),
            "min_ns": min(raw), "max_ns": max(raw)}


def kernel_trials(binary, payload, expected):
    lines = process(binary, payload).decode("ascii").splitlines()
    seen = set()
    raw = {name: [] for name in (*OPS, "serial", "summary")}
    expected_by_op = {op: [q] for op, q in zip(OPS, expected)}
    expected_by_op["serial"] = expected
    expected_by_op["summary"] = expected
    for line in lines:
        op, t, ns, *out = line.split()
        trial, elapsed = int(t), int(ns)
        if op not in raw or trial not in range(-1, REPETITIONS) or elapsed < 0:
            raise ValueError("unexpected kernel record")
        if (op, trial) in seen or out != expected_by_op[op]:
            raise ValueError(f"duplicate or incorrect exact result: {op} {trial}")
        seen.add((op, trial))
        if trial >= 0:
            raw[op].append((trial,elapsed))
    if len(seen) != len(raw)*(REPETITIONS+1):
        raise ValueError("missing kernel trial")
    return {op: stats([ns for _,ns in sorted(rows)]) for op, rows in raw.items()}


def measure_case(bench, cli, name, n, pattern):
    ticks = sample(n, pattern)
    payload = (" ".join(map(str, (n, *ticks))) + "\n").encode("ascii")
    values = [Fraction(x, SCALE) for x in ticks]
    expected = [wire(f(values)) for f in OPS.values()]
    python_raw = []
    cli_raw = []
    summary_cli_raw = []
    # Inputs constructed outside timed intervals; every output checked after timing.
    requests = [(f"AE1 {op} ".encode("ascii") + payload) for op in OPS]
    summary_request = b"AE1 summary " + payload
    scalar_expected = [f"OK {q}\n".encode("ascii") for q in expected]
    summary_expected = ("OK " + " ".join(expected) + "\n").encode("ascii")
    for trial in range(-1, REPETITIONS):
        start = time.perf_counter_ns()
        out = [f(values) for f in OPS.values()]
        elapsed = time.perf_counter_ns()-start
        if [wire(q) for q in out] != expected:
            raise ValueError("Python exact result changed")
        if trial >= 0:
            python_raw.append(elapsed)
        for variant in (("scalar", "summary") if trial%2 == 0 else ("summary", "scalar")):
            start = time.perf_counter_ns()
            if variant == "scalar":
                outputs = [process(cli, req) for req in requests]
            else:
                outputs = [process(cli, summary_request)]
            elapsed = time.perf_counter_ns()-start
            if outputs != (scalar_expected if variant == "scalar" else [summary_expected]):
                raise ValueError(f"native CLI result differs: {variant}")
            if trial >= 0:
                (cli_raw if variant == "scalar" else summary_cli_raw).append(elapsed)
    native = kernel_trials(bench, payload, expected)
    correctness = {"case": name, "n": n, "pattern": pattern,
                   "input_sha256": hashlib.sha256(payload).hexdigest(),
                   "exact": dict(zip(OPS, expected)),
                   "verified_native_kernel_trials": (len(OPS)+2)*(REPETITIONS+1),
                   "verified_cli_calls": (len(OPS)+1)*(REPETITIONS+1),
                   "verified_python_batches": REPETITIONS+1}
    timings = {"case": name, "native_kernel": native,
               "python_four_scalar_api_calls": stats(python_raw),
               "native_four_cli_processes": stats(cli_raw),
               "native_one_summary_cli_process": stats(summary_cli_raw)}
    return correctness, timings


def cpu_description():
    path = Path("/proc/cpuinfo")
    if path.is_file():
        for line in path.read_text().splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    return platform.processor() or "unknown"


def write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", type=Path, required=True)
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--compile-commands", type=Path, required=True)
    parser.add_argument("--compiler", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    bench, cli = args.bench.resolve(strict=True), args.cli.resolve(strict=True)
    source = command("git", "rev-parse", "HEAD")
    tree = command("git", "rev-parse", "HEAD^{tree}")
    if command("git", "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("tracked source is dirty")
    commands = json.loads(args.compile_commands.read_text())
    compiler = command(args.compiler, "--version")
    metadata = {"source_commit": source, "source_tree": tree, "compiler": compiler,
                "compile_commands": commands, "os": platform.platform(),
                "python": platform.python_version(), "machine": platform.machine(),
                "cpu": cpu_description(), "logical_cpus": os.cpu_count(),
                "process_threads": 1, "runner": os.environ.get("RUNNER_OS", "local")}
    args.output.mkdir(parents=False, exist_ok=False)
    correctness, timings = [], []
    for case in CASES:
        c, t = measure_case(bench, cli, *case)
        correctness.append(c)
        timings.append(t)
        print(json.dumps({"case": c["case"], "n": c["n"], "timings": t}, sort_keys=True), flush=True)
    write_json(args.output/"correctness.json", {"schema": 2, "seed": SEED,
               "source_tree": tree, "cases": correctness, "scope": "Offline fictional numerical grids"})
    write_json(args.output/"timings.json", {"schema": 2, "metadata": metadata,
               "seed": SEED, "warmups": 1, "repetitions": REPETITIONS,
               "comparison_order": "alternate serial/summary by trial parity",
               "cases": timings, "limitations": "Single host; observational; native CLI includes process startup, parsing and output. Python and native kernel API timing exclude input construction; four scalar calls vs one fused four-statistic call; no universal speedup or SOTA claim."})
    print("ALL EXACT RESULTS VERIFIED", flush=True)


if __name__ == "__main__":
    main()
