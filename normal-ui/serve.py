#!/usr/bin/env python3
"""Servidor de desarrollo para la interfaz de la Normal.

Sirve index.html y reenvía /api/*, /health y /docs al servicio, así el navegador
trabaja en un solo origen (sin CORS) y la interfaz usa rutas relativas, igual
que cuando esté detrás del gateway.

Uso:
    python3 serve.py                      # servicio en http://127.0.0.1:8080
    API_URL=http://127.0.0.1:8081 python3 serve.py
    PORT=5500 python3 serve.py
"""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import error as urlerror
from urllib import request as urlrequest

API = os.getenv("API_URL", "http://127.0.0.1:8080").rstrip("/")
PORT = int(os.getenv("PORT", "5500"))
HERE = Path(__file__).resolve().parent
PROXIED = ("/api/", "/health", "/docs", "/openapi.json")
SIN_SERVICIO = (b'{"error":{"code":"INTERNAL_ERROR",'
                b'"message":"No se pudo conectar con el servicio"}}')


class Handler(BaseHTTPRequestHandler):
    def _reply(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type or "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _proxy(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        req = urlrequest.Request(API + self.path, data=body, method=self.command)
        if self.headers.get("Content-Type"):
            req.add_header("Content-Type", self.headers["Content-Type"])
        try:
            with urlrequest.urlopen(req, timeout=15) as resp:
                self._reply(resp.status, resp.read(), resp.headers.get("Content-Type"))
        except urlerror.HTTPError as e:  # 400, 500...: se reenvían tal cual
            self._reply(e.code, e.read(), e.headers.get("Content-Type"))
        except Exception:
            self._reply(502, SIN_SERVICIO, "application/json")

    def do_GET(self):
        if self.path.startswith(PROXIED):
            return self._proxy()
        if self.path.split("?")[0] in ("/", "/index.html"):
            return self._reply(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        self._reply(404, b"No encontrado", "text/plain; charset=utf-8")

    def do_POST(self):
        if self.path.startswith(PROXIED):
            return self._proxy()
        self._reply(404, b"No encontrado", "text/plain; charset=utf-8")


if __name__ == "__main__":
    print(f"Interfaz en http://127.0.0.1:{PORT}  ->  servicio en {API}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
