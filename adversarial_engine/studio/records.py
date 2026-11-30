"""Append-only local completed experiment records, not an authenticity service."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import platform
import re
import sqlite3
from .contracts import MAX_OUTPUT, JobError, decode, encode
from .registry import CAPABILITIES, validate
from .. import __version__

MAX_RECORDS=128
MAX_BYTES=64*1024*1024
MAX_META=16384
ID=re.compile(r"[a-f0-9]{32}")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def source_identity():
    root=Path(__file__).resolve().parents[1]
    manifest=[]
    for path in sorted(root.rglob("*.py")):
        manifest.append((path.relative_to(root).as_posix(),sha(path.read_bytes())))
    return sha(encode(manifest))


def binary_identity(path):
    if path is None or not path.is_file():
        return None
    h=hashlib.sha256()
    total=0
    with path.open("rb") as stream:
        while chunk:=stream.read(65536):
            total+=len(chunk)
            if total>64*1024*1024:
                raise JobError("native binary exceeds identity limit")
            h.update(chunk)
    return h.hexdigest()


class Records:
    def __init__(self,workspace,native_binary=None):
        workspace=Path(workspace)
        if workspace.is_symlink():
            raise JobError("workspace must not be a symlink")
        workspace.mkdir(parents=True,exist_ok=True)
        self.path=workspace/"experiments.sqlite3"
        if self.path.is_symlink():
            raise JobError("database must not be a symlink")
        self.native_binary=Path(native_binary).resolve() if native_binary is not None else None
        self.provenance={"engine_version":__version__,"source_sha256":source_identity(),
                         "python":platform.python_version(),"implementation":platform.python_implementation(),
                         "system":platform.system(),"machine":platform.machine(),
                         "native_sha256":binary_identity(self.native_binary)}
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            version=db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0,1):
                raise JobError("unsupported experiment database schema")
            if version==0:
                db.execute("CREATE TABLE records (id TEXT PRIMARY KEY, metadata BLOB NOT NULL, metadata_sha TEXT NOT NULL, data BLOB NOT NULL, data_sha TEXT NOT NULL)")
                db.execute("CREATE TRIGGER immutable_update BEFORE UPDATE ON records BEGIN SELECT RAISE(ABORT,'immutable record'); END")
                db.execute("CREATE TRIGGER immutable_delete BEFORE DELETE ON records BEGIN SELECT RAISE(ABORT,'immutable record'); END")
                db.execute("PRAGMA user_version=1")
            db.commit()

    @contextmanager
    def connection(self):
        if self.path.is_symlink():
            raise JobError("database must not be a symlink")
        db=sqlite3.connect(self.path,timeout=2)
        try:
            db.execute("PRAGMA synchronous=FULL")
            yield db
        except sqlite3.Error as exc:
            raise JobError("experiment database unavailable") from exc
        finally:
            db.close()

    def save(self,key,request,result,submitted,started,finished,elapsed_ns):
        if not ID.fullmatch(key) or request.fingerprint!=result.fingerprint or request.backend!=result.backend:
            raise JobError("record identity mismatch")
        if result.kind!=CAPABILITIES[request.operation].kind or not 1<=len(result.data)<=MAX_OUTPUT:
            raise JobError("invalid result for record")
        if request.backend=="native" and (self.provenance["native_sha256"] is None or
            binary_identity(self.native_binary)!=self.provenance["native_sha256"]):
            raise JobError("native executable identity changed")
        if type(elapsed_ns) is not int or elapsed_ns<0:
            raise JobError("invalid elapsed time")
        provenance=dict(self.provenance)
        if request.backend=="python":
            provenance["native_sha256"]=None
        meta={"schema":1,"id":key,"request_json":encode(request.payload()).decode("utf-8"),
              "fingerprint":request.fingerprint,"backend":result.backend,"kind":result.kind,
              "verification":result.verification,"backend_version":result.backend_version,
              "data_sha256":result.digest,"bytes":len(result.data),"provenance":provenance,
              "submitted_utc":submitted,"started_utc":started,"finished_utc":finished,
              "execution_ns":str(elapsed_ns)}
        raw=encode(meta)
        if len(raw)>MAX_META:
            raise JobError("metadata exceeds limit")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            count,size=db.execute("SELECT COUNT(*),COALESCE(SUM(length(data)+length(metadata)),0) FROM records").fetchone()
            if count>=MAX_RECORDS or size+len(raw)+len(result.data)>MAX_BYTES:
                raise JobError("experiment workspace full; select a new workspace")
            db.execute("INSERT INTO records VALUES (?,?,?,?,?)",(key,raw,sha(raw),result.data,result.digest))
            db.commit()

    def _meta(self,key,raw,digest):
        if type(raw) is not bytes or len(raw)>MAX_META or sha(raw)!=digest:
            raise JobError("record metadata integrity failed")
        try:
            meta=decode(raw)
            request=validate(decode(meta["request_json"]))
            if (meta["schema"]!=1 or meta["id"]!=key or meta["fingerprint"]!=request.fingerprint
                or meta["backend"]!=request.backend or meta["kind"]!=CAPABILITIES[request.operation].kind):
                raise ValueError("identity mismatch")
        except (ValueError,TypeError,KeyError,RecursionError) as exc:
            raise JobError("record metadata invalid") from exc
        return meta

    def list(self):
        with self.connection() as db:
            rows=db.execute("SELECT id,metadata,metadata_sha FROM records ORDER BY rowid DESC LIMIT ?",(MAX_RECORDS+1,)).fetchall()
        if len(rows)>MAX_RECORDS:
            raise JobError("workspace record limit exceeded")
        return [self._meta(*row) for row in rows]

    def get(self,key):
        if type(key) is not str or not ID.fullmatch(key):
            raise KeyError(key)
        with self.connection() as db:
            row=db.execute("SELECT metadata,metadata_sha,data,data_sha FROM records WHERE id=?",(key,)).fetchone()
        if row is None:
            raise KeyError(key)
        raw,digest,data,data_digest=row
        meta=self._meta(key,raw,digest)
        if (type(data) is not bytes or not 1<=len(data)<=MAX_OUTPUT or len(data)!=meta["bytes"]
            or sha(data)!=data_digest or data_digest!=meta["data_sha256"]):
            raise JobError("record data integrity failed")
        return meta,data

    def rerun_request(self,key):
        meta,_=self.get(key)
        return validate(decode(meta["request_json"])).payload()

    def compare(self,left,right):
        a,ad=self.get(left)
        b,bd=self.get(right)
        ar=validate(decode(a["request_json"]))
        br=validate(decode(b["request_json"]))
        if ar.operation!=br.operation or ar.parameters!=br.parameters or a["kind"]!=b["kind"]:
            return {"compatible":False,"reason":"operation, parameters or result kind differ"}
        ap,bp=a["provenance"],b["provenance"]
        if any(ap[k]!=bp[k] for k in ("engine_version","source_sha256","python","implementation","system","machine")):
            return {"compatible":False,"reason":"source or runtime provenance differs"}
        if ar.backend==br.backend:
            if a["backend_version"]!=b["backend_version"] or ap["native_sha256"]!=bp["native_sha256"]:
                return {"compatible":False,"reason":"backend identity differs"}
        elif ar.operation!="measurement_summary" or "exact_reference" not in (a["verification"],b["verification"]):
            return {"compatible":False,"reason":"backend equivalence not established"}
        # Compare whole report bytes; do not subtract null/undefined or encoded infinity.
        return {"compatible":True,"identical":ad==bd,"left":a,"right":b,
                "note":"Side-by-side exact report text; null and encoded infinite states remain literal. No inferred numeric deltas or optimization."}
