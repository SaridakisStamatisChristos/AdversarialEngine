"""Separate immutable archive for portable offline evidence; never executable jobs."""
from contextlib import contextmanager
from pathlib import Path
import re
import sqlite3

from . import evidence
from .contracts import JobError

MAX_UPLOAD = 12 * 1024 * 1024
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_ITEMS = 32
ID = re.compile(r"[a-f0-9]{64}")


def record_package(records, key):
    meta, raw = records.get(key)
    kind = {"bundle":"b4", "math_evidence":"c5", "robust_evidence":"d5"}.get(meta["kind"])
    if kind is None:
        raise ValueError("record does not contain portable evidence")
    if kind == "b4":
        obj = evidence.bounded_json(raw)
        evidence.object_keys(obj, evidence.B4_NAMES)
        if any(type(x) is not str for x in obj.values()):
            raise ValueError("invalid scientific bundle envelope")
        members = {name:text.encode("utf-8") for name,text in obj.items()}
    else:
        members = {evidence.member_names(kind)[0]:raw}
    return evidence.pack(kind,members)


class Library:
    def __init__(self, workspace):
        self.path = evidence.safe_path(Path(workspace)/"evidence.sqlite3")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                db.execute("CREATE TABLE items (id TEXT PRIMARY KEY, data BLOB NOT NULL)")
                db.execute("CREATE TRIGGER immutable_update BEFORE UPDATE ON items BEGIN SELECT RAISE(ABORT,'immutable evidence'); END")
                db.execute("CREATE TRIGGER immutable_delete BEFORE DELETE ON items BEGIN SELECT RAISE(ABORT,'immutable evidence'); END")
                db.execute("PRAGMA user_version=1")
            elif version != 1:
                raise JobError("unsupported evidence database schema")
            db.commit()

    @contextmanager
    def connection(self):
        evidence.safe_path(self.path)
        db = None
        try:
            db = sqlite3.connect(self.path,timeout=2)
            db.execute("PRAGMA synchronous=FULL")
            yield db
        except sqlite3.Error as exc:
            raise JobError("evidence database unavailable") from exc
        finally:
            if db is not None:
                db.close()

    def _validate(self,raw):
        if type(raw) is not bytes or not 1 <= len(raw) <= MAX_UPLOAD:
            raise ValueError("portable evidence exceeds studio upload limit")
        return evidence.unpack(raw)

    def add(self,raw):
        kind,members = self._validate(raw)
        inspection=evidence.inspect(kind,members)
        key = evidence.digest(raw)
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT CASE WHEN length(data)<=? THEN data END FROM items WHERE id=?",
                             (MAX_UPLOAD,key)).fetchone()
            if old is not None:
                if old[0] != raw:
                    raise JobError("existing evidence integrity failed")
                created = False
            else:
                count,size = db.execute("SELECT COUNT(*),COALESCE(SUM(length(data)),0) FROM items").fetchone()
                if count >= MAX_ITEMS or size+len(raw) > MAX_ARCHIVE_BYTES:
                    raise JobError("evidence library full; select another workspace")
                db.execute("INSERT INTO items VALUES (?,?)",(key,raw))
                created = True
            db.commit()
        return {"id":key,"created":created,"inspection":inspection}

    def list(self):
        with self.connection() as db:
            rows = db.execute("SELECT id,length(data) FROM items ORDER BY rowid DESC LIMIT ?",(MAX_ITEMS+1,)).fetchall()
        if len(rows)>MAX_ITEMS or any(type(k) is not str or not ID.fullmatch(k)
                                    or type(n) is not int or not 1<=n<=MAX_UPLOAD for k,n in rows):
            raise JobError("invalid evidence library index")
        if sum(n for _,n in rows)>MAX_ARCHIVE_BYTES:
            raise JobError("evidence library exceeds limit")
        return [{"id":k,"bytes":n} for k,n in rows]

    def get(self,key):
        if type(key) is not str or not ID.fullmatch(key):
            raise KeyError(key)
        with self.connection() as db:
            row = db.execute("SELECT CASE WHEN length(data)<=? THEN data END FROM items WHERE id=?",
                             (MAX_UPLOAD,key)).fetchone()
        if row is None:
            raise KeyError(key)
        raw = row[0]
        if type(raw) is not bytes or evidence.digest(raw)!=key:
            raise JobError("stored evidence integrity failed")
        kind,members = self._validate(raw)
        return raw,kind,members
