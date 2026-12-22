import argparse, os, webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from .engine import Lab,ALL,encode
from .bridge import PAGE

class Handler(BaseHTTPRequestHandler):
    def send(self,data,kind='application/json'):
        raw=data.encode()
        self.send_response(200)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(raw)
    def allowed(self):
        host=self.headers.get('Host')
        return host in ('localhost:8765','127.0.0.1:8765') and self.headers.get('Origin') in (None,'http://'+host)
    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        url=urlsplit(self.path)
        if url.path in ('/','/quanth/'):
            return self.send(PAGE.read_text(),'text/html')
        if url.path in ('/state','/quanth/state'):
            s=parse_qs(url.query).get('symbol',['NVDA'])[0]
            return self.send(encode(self.server.lab.view(s if s in ALL else 'NVDA')))
        self.send_error(404)
    def do_POST(self):
        action=self.path.removeprefix('/quanth').removeprefix('/')
        if not self.allowed() or self.headers.get('X-Quanth')!='paper' or action not in ('check','pause','resume'):
            return self.send_error(403)
        if action=='check':
            self.server.lab.run()
        else:
            self.server.lab.pause(action=='pause')
        self.send('{}')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--open',action='store_true')
    parser.add_argument('--snapshot',type=Path)
    parser.add_argument('--once',action='store_true')
    args=parser.parse_args()
    os.umask(0o077)
    lab=Lab()
    if args.snapshot:
        state=lab.view()
        args.snapshot.write_text(PAGE.read_text().replace('/*DATA*/null',encode(state).replace('<',r'\u003c')))
        return
    if args.once:
        lab.run()
        print(encode(lab.view()['log'][:2]))
        return
    with ThreadingHTTPServer(('0.0.0.0' if os.getenv('QUANTH_CONTAINER')=='1' else '127.0.0.1',8765),Handler) as server:
        server.lab=lab
        if args.open:
            Path("data/local").mkdir(parents=True,exist_ok=True)
            Path("data/local/quanth.pid").write_text(str(os.getpid()))
        lab.start()
        print('QUANTH • http://127.0.0.1:8765/ • Ctrl+C stops the service',flush=True)
        if args.open:
            webbrowser.open('http://127.0.0.1:8765/')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            lab.stopped.set()
if __name__=='__main__':
    main()
