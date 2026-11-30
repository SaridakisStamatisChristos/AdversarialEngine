"""Single-worker bounded local queue, with explicit terminal outcomes."""
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import time
from threading import Condition, Event, Thread
from uuid import uuid4
from .contracts import Cancelled, JobError, Result, MAX_OUTPUT
from .registry import validate

def utc():
    return datetime.now(timezone.utc).isoformat()


TERMINAL = frozenset(("completed","failed","cancelled"))
MAX_ACTIVE = 8
MAX_RECORDS = 16


@dataclass
class _Job:
    request: object
    cancel: Event
    status: str = "queued"
    result: object = None
    error: str | None = None
    submitted: str = field(default_factory=utc)
    record_id: str | None = None


class Jobs:
    def __init__(self, service, records=None):
        self._store = records
        self._service = service
        self._condition = Condition()
        self._records = OrderedDict()
        self._queue = deque()
        self._closed = False
        self._thread = Thread(target=self._work,name="studio-job-worker",daemon=True)
        self._thread.start()

    def submit(self, raw):
        req = validate(raw)
        with self._condition:
            if self._closed:
                raise JobError("job manager closed")
            active = [j for j in self._records.values() if j.status not in TERMINAL]
            if any(j.request.fingerprint == req.fingerprint for j in active):
                raise JobError("duplicate active request")
            if len(active) >= MAX_ACTIVE:
                raise JobError("job queue full")
            while len(self._records) >= MAX_RECORDS:
                old = next(k for k,j in self._records.items() if j.status in TERMINAL)
                del self._records[old]
            job_id = uuid4().hex
            self._records[job_id] = _Job(req,Event())
            self._queue.append(job_id)
            self._condition.notify_all()
            return job_id

    def snapshot(self, job_id):
        with self._condition:
            j = self._records[job_id]
            return {"status":j.status,"fingerprint":j.request.fingerprint,
                    "backend":j.request.backend,"result":j.result,"error":j.error,
                    "record_id":j.record_id}

    def cancel(self, job_id):
        with self._condition:
            j = self._records[job_id]
            if j.status in TERMINAL:
                return False
            j.cancel.set()
            if j.status == "queued":
                self._queue.remove(job_id)
                j.status = "cancelled"
            self._condition.notify_all()
            return True

    def _work(self):
        while True:
            with self._condition:
                self._condition.wait_for(lambda:self._queue or self._closed)
                if self._closed and not self._queue:
                    return
                job_id = self._queue.popleft()
                j = self._records[job_id]
                j.status = "running"
                started = utc()
                start_ns = time.monotonic_ns()
            result = None
            try:
                result = self._service.execute(j.request.payload(),j.cancel)
                if (not isinstance(result,Result) or not result.data or len(result.data)>MAX_OUTPUT or
                    result.fingerprint != j.request.fingerprint or result.backend != j.request.backend):
                    raise JobError("worker identity mismatch")
                state,error = "completed",None
            except Cancelled:
                state,error = "cancelled",None
            except JobError as exc:
                state,error = "failed",str(exc)
            except Exception:
                state,error = "failed","internal job failure"
            elapsed = time.monotonic_ns()-start_ns
            finished = utc()
            with self._condition:
                if j.cancel.is_set():
                    state,error = "cancelled",None
                if state=="completed" and self._store is not None:
                    try:
                        self._store.save(job_id,j.request,result,j.submitted,started,finished,elapsed)
                        j.record_id=job_id
                    except Exception:
                        state,error="failed","durable experiment publication failed"
                j.status,j.error = state,error
                j.result = result if state == "completed" else None
                self._condition.notify_all()

    def close(self):
        with self._condition:
            self._closed = True
            for key,j in self._records.items():
                if j.status not in TERMINAL:
                    j.cancel.set()
                    if j.status == "queued":
                        j.status = "cancelled"
            self._queue.clear()
            self._condition.notify_all()
        self._thread.join()

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()
