"""Local loopback-only service; canonical validation and compilation, no arbitrary HTML upload."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import argparse,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
MAX_BYTES=2*1024*1024
class Handler(BaseHTTPRequestHandler):
    def send(self,status,data,kind='application/json; charset=utf-8'):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
    def allowed(self):
        return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
    def do_GET(self):
        if not self.allowed():return self.send(403,{'error':'Host não permitido'})
        if self.path=='/':return self.send(200,(ROOT/'examples/journey-library-v2.5.1.html').read_bytes(),'text/html; charset=utf-8')
        if self.path=='/api/health':return self.send(200,{'status':'ok','version':'2.5.1'})
        return self.send(404,{'error':'Não encontrado'})
    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!=f'http://{self.headers.get("Host")}':return self.send(403,{'error':'Origem não permitida'})
        if self.path!='/api/import':return self.send(404,{'error':'Não encontrado'})
        if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.send(415,{'error':'Envie JSON'})
        try:n=int(self.headers.get('Content-Length','0'))
        except ValueError:n=0
        if not 0<n<=MAX_BYTES:return self.send(413,{'error':'Pacote vazio ou maior que 2 MiB'})
        try:
            result=subprocess.run([sys.executable,str(ROOT/'library/package.py'),'compile'],input=self.rfile.read(n),capture_output=True,timeout=120,cwd=ROOT)
            if result.returncode:return self.send(422,{'error':result.stderr.decode(errors='replace')[-2000:].strip() or 'Validação falhou'})
            return self.send(200,json.loads(result.stdout))
        except subprocess.TimeoutExpired:return self.send(504,{'error':'Compilação excedeu 120 segundos'})
        except Exception:return self.send(500,{'error':'Falha na compilação local'})
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=8765);a=ap.parse_args();server=HTTPServer(('127.0.0.1',a.port),Handler);print(f'Living Studio: http://127.0.0.1:{server.server_port}',flush=True);server.serve_forever()
