"""Local Tornado adapter. Run with python -m gis.api.app."""
import argparse
from collections import deque
import os
from pathlib import Path
import asyncio
import json
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from tornado import web

from . import VERSION, service, products, analytics, exports, modelling, monitor
from .schemas import Problem, interval, public, submission

MAX_JSON = 4_000_000
LOG = logging.getLogger("gis.http")
VIEWS = {"datasets":"inventory","datasets/quality":"quality","datasets/compatibility":"compatibility",
         "datasets/missing":"missing","datasets/rainfall/completeness":"rainfall",
         "datasets/elevation/coverage":"coverage","datasets/rivers/validation":"rivers",
         **{p:"readiness" for p in ("readiness","datasets/readiness","analysis/readiness","assessment/readiness")}}
POST = {"jobs/analysis":"analysis","analysis/run":"analysis","assessment/run":"assessment",
        "jobs/assessment":"assessment","jobs/workflow":"workflow"}


def dispatch(manager, method, route, query, body):
    if route.startswith("monitor/"):
        return monitor.route(manager,method,route[8:],query,body)
    if route.startswith("ml/"):
        if query:
            raise Problem(422,"INVALID_QUERY")
        return modelling.dispatch(manager,method,route[3:],body)
    if route == "exports" or route.startswith("exports/"):
        if query or (method=="POST" and route!="exports"):
            raise Problem(422,"INVALID_QUERY")
        return exports.create(manager,body) if method=="POST" else exports.read(manager,route)
    if method=="POST":
        if route not in POST:
            raise Problem(404,"UNKNOWN_ENDPOINT")
        return manager.submit(submission(POST[route],body))
    if route.startswith("analytics/"):
        return analytics.dispatch(route[10:], query)
    if route=="aois":
        return service.areas()
    if route=="environment/readiness":
        return service.inventory_view("readiness",*interval(query))
    if route in ("products","environment/layers") or route.startswith("products/"):
        if query:
            raise Problem(422,"INVALID_QUERY")
        return products.catalog(manager,route)
    if route=="evidence":
        return analytics.evidence()
    if re.fullmatch(r"aois/[a-zA-Z0-9_-]+/geometry", route):
        return service.geography(route.split("/")[1])
    if route=="assessment/configuration":
        return dict(service.model.configure(), indicators=service.model.INDICATORS)
    if route in VIEWS:
        return service.inventory_view(VIEWS[route],*interval(query))
    if route.startswith("datasets/"):
        return service.inventory_view(route[9:],*interval(query))
    match = re.fullmatch(r"aois/([\w-]+)(/coverage)?",route)
    if match:
        key, coverage = match.groups()
        areas = service.areas()
        if key not in areas:
            raise Problem(404,"UNKNOWN_AOI")
        if coverage:
            return service.inventory_view("coverage",*interval(query),aoi=key)
        return areas[key]
    if route in ("reports","jobs"):
        return dict(ids=manager.names(route=="reports"))
    match = re.fullmatch(r"(?:(analysis|assessment)/)?(jobs|reports)/([^/]+)(?:/(report|status|results|verify))?",route)
    if not match:
        raise Problem(404,"UNKNOWN_ENDPOINT")
    expected, resource, job, view = match.groups()
    if view=="status" or (resource=="jobs" and not view):
        rec = manager.status(job)
        if expected and rec["kind"]!=expected:
            raise Problem(404,"UNKNOWN_JOB")
        return rec
    doc = service.report(job,view=="verify")
    if expected and service.kind_of(doc)!=expected:
        raise Problem(404,"UNKNOWN_JOB")
    if view=="verify":
        return dict(job=job,integrity="VERIFIED",outcome=doc["status"])
    if view=="results":
        return dict(job=job,status=doc["status"],stages=doc["stages"])
    return dict(doc, products=[dict(name=Path(k).name,sha256=v) for k,v in doc["artifacts"].items()])


def serialize(result, rid):
    if isinstance(result, tuple):
        return result
    payload = json.dumps(dict(data=public(result),request_id=rid),allow_nan=False,
                         separators=(",",":"))
    if len(payload)>MAX_JSON:
        raise Problem(413,"RESPONSE_TOO_LARGE")
    return payload


def handle_read(manager, method, route, query, body, rid):
    return serialize(dispatch(manager, method, route, query, body), rid)


class Handler(web.RequestHandler):
    def initialize(self):
        self.rid = uuid4().hex
        self.started = time.monotonic()
        self.endpoint = "unknown"
        self.error_code = None

    def prepare(self):
        self.set_header("Cache-Control","no-store")
        self.set_header("X-Request-ID",self.rid)
        self.set_header("X-Content-Type-Options","nosniff")
        self.set_header("Referrer-Policy","no-referrer")
        if len(self.request.uri)>2048:
            return self.fail(414,"URI_TOO_LONG")
        host = self.request.host.lower()
        origin = self.request.headers.get("Origin")
        if not re.fullmatch(r"(localhost|127\.0\.0\.1)(:\d{1,5})?",host):
            return self.fail(403,"HOST_DENIED")
        if origin:
            if origin not in ("http://"+host,self.settings["origin"]):
                return self.fail(403,"ORIGIN_DENIED")
            self.set_header("Access-Control-Allow-Origin",origin)
            self.set_header("Vary","Origin")
            self.set_header("Access-Control-Allow-Headers","Content-Type")
            self.set_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
        if self.request.method=="POST" and self.request.headers.get("Sec-Fetch-Site")=="cross-site" and not origin:
            return self.fail(403,"ORIGIN_DENIED")
        if self.request.method=="GET" and self.request.body:
            return self.fail(400,"UNEXPECTED_BODY")
        if len(self.request.body)>self.settings["limit"]:
            return self.fail(413,"BODY_TOO_LARGE")

    def fail(self, status, code):
        self.error_code = code
        self.set_status(status)
        self.finish(dict(error=dict(code=code),request_id=self.rid))

    def write_error(self,status_code,**kwargs):
        self.fail(status_code,"METHOD_NOT_ALLOWED" if status_code==405 else "HTTP_ERROR")

    def log_exception(self,*args):
        LOG.error(json.dumps(dict(request_id=self.rid,error="HANDLER_FAILURE")))

    def options(self, path):
        self.set_status(204)
        self.finish()

    async def get(self,path):
        try:
            if self.request.method=="GET" and path in ASSETS:
                self.endpoint="dashboard"
                return self.asset(path)
            if not path.startswith("api/v1/"):
                raise Problem(404,"UNKNOWN_ENDPOINT")
            route = path[7:]
            manager = self.settings["manager"]
            fast = {"health":{"status":"OK"}, "info":{"version":VERSION,"api":"v1"},
                    "capabilities":dict(operations=list(POST),stages=list(service.pipeline.STAGES),
                                        processing_aois=["swat"],capacity=manager.capacity,
                                        active=len(manager.active),max_months=120)}
            self.endpoint = route if route in fast or route in POST or route in VIEWS else (
                route.split("/")[0]+"/:resource" if route.split("/")[0] in
                ("monitor","ml","exports","products","jobs","reports","datasets","analysis","assessment","aois","analytics") else "unknown")
            post = self.request.method=="POST"
            if post and self.request.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":
                raise Problem(415,"JSON_REQUIRED")
            args = self.request.query_arguments
            if args.keys()-{"start","end"} or (post and args) or any(len(v)!=1 for v in args.values()):
                raise Problem(422,"INVALID_QUERY")
            if args and not (route in VIEWS or route.startswith(("datasets/","analytics/","monitor/"))
                             or route=="environment/readiness" or route.endswith("/coverage")):
                raise Problem(422,"INVALID_QUERY")
            if post:
                window = self.settings["writes"]
                while window and self.started-window[0]>=60:
                    window.popleft()
                if len(window)>=30:
                    self.set_header("Retry-After","60")
                    raise Problem(429,"WRITE_RATE_LIMIT")
                window.append(self.started)
            if not post and route in fast:
                result = serialize(fast[route],self.rid)
            else:
                if self.settings["pending"]>=8:
                    raise Problem(429,"SERVICE_BUSY")
                query = {key:self.get_query_argument(key) for key in args}
                self.settings["pending"]+=1
                try:
                    result = await asyncio.get_running_loop().run_in_executor(
                        self.settings["reader"],handle_read,manager,self.request.method,route,query,self.request.body,self.rid)
                finally:
                    self.settings["pending"]-=1
            if isinstance(result,tuple) and route.startswith(("exports/","ml/")):
                fmt, key, content = result
                self.set_header("Content-Type",exports.MIME[fmt]+"; charset=utf-8")
                self.set_header("Content-Disposition",f'attachment; filename="floodscope-{key}.{fmt}"')
                self.set_header("X-Content-Type-Options","nosniff")
                return self.finish(content)
            payload = result
            self.set_status(202 if post else 200)
            self.set_header("Content-Type","application/json; charset=UTF-8")
            self.finish(payload)
        except Problem as exc:
            self.fail(exc.status,exc.code)
        except Exception:
            LOG.error(json.dumps(dict(request_id=self.rid,endpoint=self.endpoint,error="SERVICE_FAILURE")))
            self.fail(500,"SERVICE_FAILURE")

    def asset(self,path):
        name = ASSETS[path]
        file = WEB/name
        if file.resolve()!=file.absolute():
            raise Problem(403,"ASSET_DENIED")
        body = file.read_bytes()
        if not path:
            base = os.getenv("FLOOD_API_BASE","/api/v1")
            match = re.fullmatch(r"(?:http://(?:localhost|127\.0\.0\.1):([0-9]{1,5}))?/api/v1",base)
            if not match or (match[1] and not 1 <= int(match[1]) <= 65535):
                raise Problem(500,"INVALID_API_BASE")
            body = body.replace(b"__API_BASE__",base.encode())
            origin = base.removesuffix("/api/v1")
            self.set_header("Content-Security-Policy", "default-src 'self'; connect-src 'self' "+origin+
                            "; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.set_header("X-Content-Type-Options","nosniff")
        self.set_header("Referrer-Policy","no-referrer")
        self.set_header("Content-Type",{".html":"text/html",".mjs":"text/javascript",".css":"text/css"}[file.suffix]+"; charset=utf-8")
        self.finish(body)

    post = get


WEB = Path(__file__).resolve().parents[2]/"frontend/src"
ASSETS = {"":"index.html",**{name:name for name in (
      "monitor.mjs","ml.mjs","exports.mjs","analytics.mjs","app.mjs","api.mjs","ui.mjs","pages.mjs","map.mjs","jobs.mjs","layers.mjs","style.css")}}


def access(handler):
    LOG.info(json.dumps(dict(request_id=handler.rid,method=handler.request.method,
                             endpoint=handler.endpoint,status=handler.get_status(),error=handler.error_code,
                             duration_ms=round((time.monotonic()-handler.started)*1000,2))))


def make_app(manager=None, origin=None, limit=16384):
    if not 1 <= limit <= 1048576:
        raise ValueError("invalid request limit")
    if origin and not re.fullmatch(r"http://(localhost|127\.0\.0\.1):\d{1,5}",origin):
        raise ValueError("expected one loopback HTTP origin")
    if origin and not 1 <= int(origin.rsplit(":",1)[1]) <= 65535:
        raise ValueError("invalid origin port")
    manager = manager or service.Manager()
    manager.snapshots = {}
    return web.Application([(r"/(.*)", Handler)], manager=manager,
                           log_function=access,origin=origin,limit=limit,pending=0,writes=deque(),
                           reader=ThreadPoolExecutor(max_workers=1))


async def serve(args):
    app = make_app(origin=args.origin,limit=args.limit)
    from tornado.ioloop import PeriodicCallback
    delay=monitor.settings()["interval_minutes"]
    schedule=PeriodicCallback(lambda:monitor.scheduled(app.settings["manager"]),delay*60000) if delay else None
    server = app.listen(args.port,address=args.host,max_body_size=max(65536,args.limit))
    try:
        if schedule:
            schedule.start()
        await asyncio.Event().wait()
    finally:
        if schedule:
            schedule.stop()
        server.stop()
        app.settings["reader"].shutdown()
        app.settings["manager"].pool.shutdown()


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host",choices=["127.0.0.1","localhost"],default="127.0.0.1")
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--origin")
    parser.add_argument("--limit",type=int,default=16384)
    args = parser.parse_args()
    if not 1<=args.port<=65535 or not 1<=args.limit<=1048576:
        parser.error("invalid port or body limit")
    logging.basicConfig(level=logging.INFO,format="%(message)s")
    try:
        asyncio.run(serve(args))
    except KeyboardInterrupt:
        pass
