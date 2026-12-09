import http.server, socketserver, urllib.request, ssl, sys, os
CTX = ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
SIZES = {}
def upstream(fid, rng=None):
    url = f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t"
    req = urllib.request.Request(url)
    if rng: req.add_header('Range', rng)
    return urllib.request.urlopen(req, context=CTX, timeout=120)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def size(self, fid):
        if fid not in SIZES:
            r = upstream(fid, 'bytes=0-0'); SIZES[fid] = int(r.headers['Content-Range'].split('/')[1]); r.close()
        return SIZES[fid]
    def do_HEAD(self): self.handle_req(False)
    def do_GET(self): self.handle_req(True)
    def handle_req(self, body):
        fid = self.path.strip('/').split('?')[0]
        total = self.size(fid)
        rng = self.headers.get('Range')
        if rng and rng.startswith('bytes='):
            a, _, b = rng[6:].partition('-'); a = int(a); b = int(b) if b else total - 1
        else: a, b = 0, total - 1
        b = min(b, total - 1)
        self.send_response(206 if rng else 200)
        self.send_header('Accept-Ranges', 'bytes'); self.send_header('Content-Type', 'application/octet-stream')
        self.send_header('Content-Length', str(b - a + 1))
        if rng: self.send_header('Content-Range', f'bytes {a}-{b}/{total}')
        self.end_headers()
        if not body: return
        try:
            CH = 32 << 20
            pos = a
            while pos <= b:
                end = min(pos + CH - 1, b)
                for attempt in range(7):
                    try:
                        r = upstream(fid, f'bytes={pos}-{end}')
                        if r.status != 206: raise IOError(f'status {r.status} {r.headers.get("Content-Type")}')
                        data = r.read(); r.close(); break
                    except (BrokenPipeError, ConnectionResetError): raise
                    except Exception:
                        if attempt == 6: raise
                        import time; time.sleep(min(2 ** attempt, 20))
                self.wfile.write(data); pos = end + 1
        except (BrokenPipeError, ConnectionResetError): pass
        except Exception as e:
            import traceback; sys.stderr.write(f'ERR {fid} {a}-{b}: '+traceback.format_exc()); sys.stderr.flush()
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
S(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8899), H).serve_forever()
