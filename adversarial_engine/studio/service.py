"""Transport-independent bounded execution. Trusted local configuration only."""
from pathlib import Path
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from threading import Event
from .. import __version__
from .contracts import MAX_OUTPUT, Cancelled, JobError, Result, decode
from .registry import CAPABILITIES, validate
from .worker import MEASUREMENTS, measurement, measurement_data

ROOT = Path(__file__).resolve().parents[2]


def _stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def _run(args, payload, timeout, cancel):
    # No shell; no unbounded pipe capture. Child is one trusted direct process.
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors, tempfile.TemporaryFile() as source:
        source.write(payload)
        source.seek(0)
        if cancel.is_set():
            raise Cancelled("cancelled")
        try:
            process = subprocess.Popen(args, stdin=source, stdout=output, stderr=errors,
                                       cwd=ROOT, shell=False)
        except OSError as exc:
            raise JobError("worker unavailable") from exc
        deadline = time.monotonic()+timeout
        try:
            while True:
                if cancel.is_set():
                    raise Cancelled("cancelled")
                if os.fstat(output.fileno()).st_size > MAX_OUTPUT+64 or os.fstat(errors.fileno()).st_size > 65536:
                    raise JobError("worker output limit exceeded")
                if process.poll() is not None:
                    break
                if time.monotonic() >= deadline:
                    raise JobError("worker timeout")
                cancel.wait(0.025)
            if process.returncode:
                raise JobError("worker failed")
            output.seek(0)
            raw = output.read(MAX_OUTPUT+65)
            if len(raw) > MAX_OUTPUT+64 or os.fstat(errors.fileno()).st_size:
                raise JobError("invalid worker output")
            return raw
        finally:
            _stop(process)


class Service:
    def __init__(self, native_binary=None):
        # Only the local application owner may set this path; never request data.
        self.native_binary = Path(native_binary).resolve() if native_binary is not None else None

    def execute(self, raw, cancel=None):
        req = validate(raw)
        cancel = cancel if cancel is not None else Event()
        cap = CAPABILITIES[req.operation]
        if req.backend == "native":
            if self.native_binary is None or not self.native_binary.is_file():
                raise JobError("native backend unavailable; explicitly select Python")
            case = dict(req.parameters)["case"]
            ticks = MEASUREMENTS[case]
            payload = " ".join(map(str,("AE1","summary",len(ticks),*ticks))).encode("ascii")
            output = _run([str(self.native_binary)],payload,cap.timeout,cancel)
            exact = measurement(case)
            expected = ("OK "+" ".join(f"{v.numerator}/{v.denominator}" for v in exact)+"\n").encode("ascii")
            if output != expected:
                raise JobError("native result does not match exact reference")
            data, verification = measurement_data(case,exact), "exact_reference"
        else:
            output = _run([sys.executable,"-m","adversarial_engine.studio.worker",
                           json.dumps(req.payload(),separators=(",",":"))],b"",cap.timeout,cancel)
            header, sep, data = output.partition(b"\n")
            expected = {"bundle":b"hash_consistency","math_evidence":b"local_replay",
                        "robust_evidence":b"local_replay"}.get(cap.kind,b"generated")
            if not sep or header != expected or not data or len(data)>MAX_OUTPUT:
                raise JobError("incomplete or invalid worker result")
            try:
                if type(decode(data)) is not dict:
                    raise ValueError("not an object")
            except (ValueError,RecursionError) as exc:
                raise JobError("invalid worker JSON") from exc
            verification = header.decode("ascii")
        if cancel.is_set():
            raise Cancelled("cancelled")
        version = 'AE1' if req.backend == 'native' else __version__ + '/Python ' + platform.python_version()
        return Result(req.fingerprint,req.backend,cap.kind,verification,data,version)
