# proxy/proxy_server.py

from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
import sys
from urllib.parse import urlparse
import requests

from proxy.balancer import RoundRobinBalancer
from proxy.cache import SimpleCache


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


# Config: backend-uri DW (mai multe instanțe pentru load-balancing)
BACKENDS = [
    "http://localhost:8001",
    "http://localhost:8002",
]

balancer = RoundRobinBalancer(BACKENDS)
cache = SimpleCache(default_ttl=15.0)  # 15 secunde cache pe GET


class ProxyHandler(BaseHTTPRequestHandler):
    server_version = "ReverseProxy/0.1"

    def _send_response(self, status: int, body: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _forward_request(self, method: str, body: bytes | None = None):
        # Alegem backend prin round-robin
        backend = balancer.next_backend()
        parsed = urlparse(self.path)
        backend_url = f"{backend}{parsed.path}"
        if parsed.query:
            backend_url += f"?{parsed.query}"

        headers = {
            "Content-Type": self.headers.get("Content-Type", "application/json"),
        }

        print(f"[PROXY] {method} {self.path} -> {backend_url}")

        resp = requests.request(method, backend_url, data=body, headers=headers)

        return resp.status_code, resp.content, resp.headers.get(
            "Content-Type", "application/octet-stream"
        )

    # ------------ GET with cache ------------
    def do_GET(self):
        # Întâi verificăm cache-ul
        entry = cache.get("GET", self.path)
        if entry:
            print(f"[PROXY] Cache HIT pentru {self.path}")
            self._send_response(entry.status, entry.body, entry.content_type)
            return

        print(f"[PROXY] Cache MISS pentru {self.path}")
        try:
            status, body, content_type = self._forward_request("GET")
            # Punem în cache doar răspunsurile 200
            if status == 200:
                cache.set("GET", self.path, body, content_type, status)
            self._send_response(status, body, content_type)
        except Exception as e:
            msg = f"Eroare proxy: {e}".encode("utf-8")
            self._send_response(502, msg, "text/plain; charset=utf-8")

    # ------------ PUT (no cache, dar invalidăm) ------------
    def do_PUT(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else None

        try:
            status, resp_body, content_type = self._forward_request("PUT", body)
            # PUT modifică datele -> invalidăm cache-ul pe /employee și /employees
            cache.invalidate_prefix("/employee")
            cache.invalidate_prefix("/employees")
            self._send_response(status, resp_body, content_type)
        except Exception as e:
            msg = f"Eroare proxy: {e}".encode("utf-8")
            self._send_response(502, msg, "text/plain; charset=utf-8")

    # ------------ POST (update) ------------
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else None

        try:
            status, resp_body, content_type = self._forward_request("POST", body)
            cache.invalidate_prefix("/employee")
            cache.invalidate_prefix("/employees")
            self._send_response(status, resp_body, content_type)
        except Exception as e:
            msg = f"Eroare proxy: {e}".encode("utf-8")
            self._send_response(502, msg, "text/plain; charset=utf-8")

    def log_message(self, format, *args):
        print(f"[PROXY] {self.address_string()} - {format % args}")


def run(port: int):
    server_address = ("", port)
    httpd = ThreadingHTTPServer(server_address, ProxyHandler)
    print(f"[PROXY] Server reverse proxy pornit pe portul {port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[PROXY] Oprit manual")


if __name__ == "__main__":
    port = 8080
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    run(port)
