from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from . import __version__
from .core import index_repository, query, resolve_calls

def emit(data, as_json=False):
    if as_json: print(json.dumps(data, indent=2, default=str)); return
    if isinstance(data, list):
        for row in data: print(" | ".join(f"{k}={v}" for k,v in row.items()))
    elif isinstance(data, dict):
        for k,v in data.items(): print(f"{k}: {v}")
    else: print(data)

def api_server(root: Path, host: str, port: int):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            routes={"/health":{"status":"ok","version":__version__},
                    "/symbols":query(root,"SELECT * FROM symbols ORDER BY path,line"),
                    "/calls":query(root,"SELECT * FROM calls ORDER BY path,line"),
                    "/facts":query(root,"SELECT * FROM facts ORDER BY path,line"),
                    "/dependencies":query(root,"SELECT * FROM dependencies ORDER BY path,name")}
            if self.path not in routes: self.send_error(404); return
            body=json.dumps(routes[self.path]).encode()
            self.send_response(200); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
        def log_message(self,*args): pass
    print(f"Inkdex API listening on http://{host}:{port}")
    HTTPServer((host,port),Handler).serve_forever()

def main():
    p=argparse.ArgumentParser(prog="inkdex",description="Local-first code intelligence and security index")
    p.add_argument("--version",action="version",version=f"inkdex {__version__}")
    p.add_argument("-C","--directory",default=".",help="repository root")
    p.add_argument("--json",action="store_true",help="machine-readable output")
    sub=p.add_subparsers(dest="command",required=True)
    ix=sub.add_parser("index"); ix.add_argument("--full",action="store_true")
    sub.add_parser("status")
    s=sub.add_parser("search"); s.add_argument("pattern")
    c=sub.add_parser("callers"); c.add_argument("symbol")
    r=sub.add_parser("routes"); r.add_argument("--unauthenticated",action="store_true")
    sub.add_parser("deps")
    sec=sub.add_parser("sec"); sec.add_argument("--rule",default="")
    w=sub.add_parser("web3")
    api=sub.add_parser("api"); api.add_argument("--host",default="127.0.0.1"); api.add_argument("--port",type=int,default=8765)
    for command_parser in (ix, s, c, r, sec, w, api, sub.choices["status"], sub.choices["deps"]):
        command_parser.add_argument("--json", action="store_true", dest="json", default=argparse.SUPPRESS, help="machine-readable output")
    args=p.parse_args(); root=Path(args.directory).resolve()
    try:
        if args.command=="index":
            result=index_repository(root,args.full); resolve_calls(root); emit(result,args.json); return 1 if result["errors"] else 0
        if args.command=="api": api_server(root,args.host,args.port); return 0
        if args.command=="status":
            result=query(root,"SELECT COUNT(*) AS files FROM files")[0]; result.update({t:query(root,f"SELECT COUNT(*) AS count FROM {t}")[0]["count"] for t in ("symbols","calls","facts","dependencies")})
        elif args.command=="search":
            result=query(root,"SELECT path,name,qualified,kind,line,signature FROM symbols WHERE name LIKE ? OR qualified LIKE ? ORDER BY path,line", (f"%{args.pattern}%",f"%{args.pattern}%"))
        elif args.command=="callers":
            result=query(root,"SELECT path,caller,callee,line,resolved FROM calls WHERE callee LIKE ? OR resolved LIKE ? ORDER BY path,line",(f"%{args.symbol}%",f"%{args.symbol}%"))
        elif args.command=="routes":
            result=query(root,"SELECT path,line,name,qualified FROM symbols WHERE name LIKE '%route%' OR name LIKE '%handler%' ORDER BY path,line")
        elif args.command=="deps":
            result=query(root,"SELECT path,name,version,scope FROM dependencies ORDER BY name")
        elif args.command=="sec":
            sql="SELECT path,category,rule,line,evidence,confidence FROM facts"
            result=query(root,sql+(" WHERE rule LIKE ? " if args.rule else "")+" ORDER BY path,line",((f"%{args.rule}%",) if args.rule else ()))
        elif args.command=="web3":
            result=query(root,"SELECT path,line,rule,evidence,confidence FROM facts WHERE rule LIKE 'web3.%' ORDER BY path,line")
        else: result={}
        emit(result,args.json); return 0
    except (OSError,ValueError) as e:
        print(f"inkdex: error: {e}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
