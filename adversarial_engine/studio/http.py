"""Local-only HTTP adapter, fixed routes, no remote resources or execution."""
import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import re
import secrets
import socket
import sys
from threading import Timer
from .contracts import JobError, SCOPE, decode, encode
from .jobs import Jobs
from .registry import CAPABILITIES
from .service import Service
from .records import Records
from .library import Library, MAX_UPLOAD, record_package
from . import evidence

ASSETS = Path(__file__).with_name("assets")
ROOT = Path(__file__).resolve().parents[2]
MAX_REQUEST = 4096
CONNECTION_IO_SECONDS = 30
ID = re.compile(r"[a-f0-9]{32}")
STATIC = {"/":("index.html","text/html; charset=utf-8"),
          "/app.js":("app.js","text/javascript; charset=utf-8"),
          "/style.css":("style.css","text/css; charset=utf-8")}


class LocalServer(HTTPServer):
    allow_reuse_address = False
    connection_io_seconds = CONNECTION_IO_SECONDS

    def __init__(self, port, jobs, native_available=False, records=None):
        self.records=records
        self.library=Library(records.path.parent) if records is not None else None
        self.jobs = jobs
        self.native_available = native_available
        self.token = secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1",port),Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.origin = "http://" + self.host

    def get_request(self):
        sock,address = super().get_request()
        sock.settimeout(5)
        return sock,address

    def finish_request(self, request, client_address):
        # Inactivity alone permits indefinitely drip-fed requests. A watchdog
        # closes both directions after a total connection I/O budget. This is
        # not a CPU deadline: synchronous validation can still finish afterward.
        def expire():
            try:
                request.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        timer=Timer(self.connection_io_seconds,expire)
        timer.daemon=True
        timer.start()
        try:
            super().finish_request(request,client_address)
        finally:
            # Join before socket disposal; no late shutdown of a reused handle.
            timer.cancel()
            timer.join()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    server_version = "OfflineStudio/1"
    sys_version = ""

    def log_message(self,*_):
        pass

    def send_data(self,status,raw,content_type,attachment=None):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(raw)))
        if attachment is not None:
            self.send_header("Content-Disposition",f'attachment; filename="{attachment}"')
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header("Connection","close")
        try:
            self.end_headers()
            self.wfile.write(raw)
        except OSError:
            # Client disconnected or connection I/O deadline expired. Do not
            # attempt a second response or roll back a completed publication.
            self.close_connection=True

    def reply(self,status,data):
        self.send_data(status,encode(data),"application/json; charset=utf-8")

    def single(self,name):
        values = self.headers.get_all(name,[])
        if len(values)>1:
            raise ValueError("duplicate header")
        return values[0] if values else None

    def guard(self,write=False):
        if self.single("Host") != self.server.host:
            raise PermissionError("invalid host")
        origin = self.single("Origin")
        if origin is not None and origin != self.server.origin:
            raise PermissionError("invalid origin")
        if self.single("Sec-Fetch-Site") not in (None,"same-origin","none"):
            raise PermissionError("cross-site request")
        if write:
            if origin != self.server.origin:
                raise PermissionError("origin required")
            token = self.single("X-Studio-Token")
            if token is None or not secrets.compare_digest(token.encode("utf-8"),self.server.token.encode("ascii")):
                raise PermissionError("invalid token")
        if self.single("Transfer-Encoding") is not None:
            raise ValueError("transfer encoding unsupported")

    def body(self):
        if self.single("Content-Type") != "application/json":
            raise ValueError("JSON content type required")
        length = self.single("Content-Length")
        if length is None or not re.fullmatch(r"[0-9]{1,4}",length):
            raise ValueError("invalid content length")
        n = int(length)
        if not 1<=n<=MAX_REQUEST:
            raise ValueError("request exceeds limit")
        raw = self.rfile.read(n)
        self._body_read = len(raw)
        if len(raw)!=n:
            raise ValueError("incomplete body")
        data = decode(raw.decode("utf-8"))
        if type(data) is not dict:
            raise ValueError("object required")
        return data

    def config(self):
        # Decimal strings preserve uint64 boundaries in browser JavaScript.
        capabilities = [{"operation":c.operation,"kind":c.kind,"backends":c.backends,
                         "fields":[{"name":name,"min":str(lo),"max":str(hi),"default":str(default)}
                                   for name,(lo,hi,default) in c.fields]}
                        for c in CAPABILITIES.values()]
        return {"schema":1,"scope":SCOPE,"token":self.server.token,
                "native_available":self.server.native_available,"capabilities":capabilities,
                "evidence_available":self.server.library is not None,"evidence_max_bytes":MAX_UPLOAD}

    def evidence_get(self):
        lib = self.server.library
        if lib is None:
            self.reply(404,{"error":"evidence library unavailable"})
            return
        if self.path=="/api/evidence/list":
            self.reply(200,{"items":lib.list()})
            return
        match=re.fullmatch(r"/api/evidence/item/([a-f0-9]{64})(?:/(portable|csv|html))?",self.path)
        if match:
            key,fmt=match.groups()
            raw,kind,members=lib.get(key)
            if fmt is None:
                self.reply(200,evidence.inspect(kind,members))
                return
            if fmt!="portable":
                raw={"csv":evidence.export_csv,"html":evidence.export_html}[fmt](kind,members)
            suffix="json" if fmt=="portable" else fmt
            self.send_data(200,raw,"application/octet-stream",f"evidence-{key}.{suffix}")
            return
        match=re.fullmatch(r"/api/evidence/ledger/(e4|e5)/(portable|csv|html)",self.path)
        if match:
            kind,fmt=match.groups()
            name={"e4":"E4-baseline-observed.json","e5":"E5-paired-observed.json"}[kind]
            members=evidence.load(kind,ROOT/"docs"/"evidence"/name)
            raw={"portable":evidence.pack,"csv":evidence.export_csv,"html":evidence.export_html}[fmt](kind,members)
            self.send_data(200,raw,"application/octet-stream",f"{kind}-evidence."+("json" if fmt=="portable" else fmt))
            return
        match=re.fullmatch(r"/api/evidence/record/([a-f0-9]{32})/(portable|metadata)",self.path)
        if match:
            key,fmt=match.groups()
            if fmt=="portable":
                raw=record_package(self.server.records,key)
            else:
                meta,_=self.server.records.get(key)
                raw=encode(meta)
            self.send_data(200,raw,"application/octet-stream",f"record-{key}-{fmt}.json")
            return
        self.reply(404,{"error":"unknown evidence route"})

    def evidence_import(self):
        if self.server.library is None:
            self.reply(404,{"error":"evidence library unavailable"})
            return
        if self.single("Content-Type")!="application/json":
            raise ValueError("JSON content type required")
        length=self.single("Content-Length")
        if length is None or not re.fullmatch(r"[0-9]{1,8}",length):
            raise ValueError("invalid evidence length")
        n=int(length)
        if not 1<=n<=MAX_UPLOAD:
            raise ValueError("evidence exceeds upload limit")
        raw=self.rfile.read(n)
        self._body_read=len(raw)
        if len(raw)!=n:
            raise ValueError("incomplete evidence")
        result=self.server.library.add(raw)
        self.reply(201 if result["created"] else 200,result)

    def do_GET(self):
        try:
            self.guard()
            if self.path in STATIC:
                filename,mime=STATIC[self.path]
                self.send_data(200,(ASSETS/filename).read_bytes(),mime)
            elif self.path=="/api/config":
                self.reply(200,self.config())
            elif self.path.startswith("/api/evidence/"):
                self.evidence_get()
            elif self.path=="/api/benchmarks":
                # Trusted repository ledger, not caller-selected file.
                path=ROOT/"docs/evidence/E5-paired-observed.json"
                with path.open("rb") as stream:
                    data=stream.read(256*1024+1)
                if len(data)>256*1024:
                    raise ValueError("benchmark ledger exceeds limit")
                self.send_data(200,data,"application/json; charset=utf-8")
            elif self.path=="/api/records" and self.server.records is not None:
                self.reply(200,{"records":self.server.records.list()})
            elif self.path.startswith("/api/records/") and ID.fullmatch(self.path[13:]) and self.server.records is not None:
                meta,data=self.server.records.get(self.path[13:])
                self.reply(200,{"metadata":meta,"text":data.decode("utf-8")})
            elif re.fullmatch(r"/api/compare/[a-f0-9]{32}/[a-f0-9]{32}",self.path) and self.server.records is not None:
                left,right=self.path.split("/")[-2:]
                self.reply(200,self.server.records.compare(left,right))
            elif self.path.startswith("/api/jobs/") and ID.fullmatch(self.path[10:]):
                snap=self.server.jobs.snapshot(self.path[10:])
                result=snap.pop("result")
                if result is not None:
                    snap["result"]={**{k:v for k,v in asdict(result).items() if k!="data"},
                                    "digest":result.digest,"text":result.data.decode("utf-8")}
                self.reply(200,snap)
            else:
                self.reply(404,{"error":"unknown route"})
        except PermissionError:
            self.reply(403,{"error":"request forbidden"})
        except KeyError:
            self.reply(404,{"error":"unknown job or record"})
        except JobError as exc:
            self.reply(409,{"error":str(exc)})
        except (ValueError,OSError,RecursionError):
            self.reply(400,{"error":"invalid request or unavailable data"})

    def reject_post(self,status,message):
        # A TCP close with unread request data can reset the connection on
        # Windows. Consume only a bounded, unambiguous declared body, never
        # parse or execute it. Larger/malformed framing is closed immediately.
        lengths = self.headers.get_all("Content-Length",[])
        if (len(lengths)==1 and self.headers.get_all("Transfer-Encoding",[])==[]
                and re.fullmatch(r"[0-9]{1,4}",lengths[0])):
            remaining = int(lengths[0])-self._body_read
            if 0 < remaining <= MAX_REQUEST+1:
                try:
                    self.rfile.read(remaining)
                except (OSError,ValueError):
                    pass
        try:
            self.reply(status,{"error":message})
            self.connection.shutdown(socket.SHUT_WR)
        except OSError:
            pass

    def do_POST(self):
        self._body_read = 0
        try:
            self.guard(write=True)
            if self.path=="/api/evidence/import":
                self.evidence_import()
                return
            data=self.body()
            if self.path=="/api/jobs":
                key=self.server.jobs.submit(data)
                self.reply(202,{"id":key})
            elif self.path=="/api/rerun" and self.server.records is not None and set(data)=={"id"} and type(data["id"]) is str and ID.fullmatch(data["id"]):
                request=self.server.records.rerun_request(data["id"])
                key=self.server.jobs.submit(request)
                self.reply(202,{"id":key,"operation":request["operation"]})
            elif self.path=="/api/cancel" and set(data)=={"id"} and type(data["id"]) is str and ID.fullmatch(data["id"]):
                self.reply(200,{"cancelled":self.server.jobs.cancel(data["id"])})
            else:
                self.reply(404,{"error":"unknown route"})
        except PermissionError:
            self.reject_post(403,"request forbidden")
        except KeyError:
            self.reject_post(404,"unknown job or record")
        except JobError as exc:
            self.reject_post(409,str(exc))
        except (ValueError,OSError,RecursionError):
            self.reject_post(400,"invalid request")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--native-binary",type=Path)
    parser.add_argument("--workspace",type=Path,default=Path.home()/".adversarial-engine"/"studio")
    args=parser.parse_args()
    if not 0<=args.port<=65535:
        parser.error("invalid port")
    records=Records(args.workspace,args.native_binary)
    with Jobs(Service(args.native_binary),records) as jobs:
        with LocalServer(args.port,jobs,bool(args.native_binary and args.native_binary.is_file()),records) as server:
            print(server.origin,flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    return 0


if __name__=="__main__":
    raise SystemExit(main())
