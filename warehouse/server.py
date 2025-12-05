# warehouse/server.py

from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from urllib.parse import urlparse, parse_qs
import json
import sys

from warehouse import storage
from warehouse.utils import to_json, to_xml


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class DWRequestHandler(BaseHTTPRequestHandler):
    server_version = "DWServer/0.1"

    def _send_response(self, status: int, body: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_request_body_as_json(self) -> dict | None:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return None
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return None

    def _negotiate_format(self, query: dict) -> str:
        fmt = query.get("format", ["json"])[0].lower()
        return "xml" if fmt == "xml" else "json"

    # ---------- GET ----------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        fmt = self._negotiate_format(query)

        try:
            if path == "/employee":
                emp_id_str = query.get("id", [None])[0]
                if emp_id_str is None:
                    self._send_error_msg(400, "Missing id parameter", fmt)
                    return
                emp = storage.get_employee(int(emp_id_str))
                if emp is None:
                    self._send_error_msg(404, "Employee not found", fmt)
                    return
                self._send_ok(emp, fmt, root_tag="employee", item_tag="employee")

            elif path == "/employees":
                offset = int(query.get("offset", ["0"])[0])
                limit = int(query.get("limit", ["10"])[0])
                employees = storage.get_employees(offset, limit)
                self._send_ok(employees, fmt, root_tag="employees", item_tag="employee")

            else:
                self._send_error_msg(404, "Not Found", fmt)
        except Exception as e:
            self._send_error_msg(500, f"Server error: {e}", fmt)

    # ---------- PUT ----------
    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        fmt = self._negotiate_format(query)

        if path != "/employees":
            self._send_error_msg(404, "Only PUT /employees supported", fmt)
            return

        data = self._read_request_body_as_json()
        if data is None:
            self._send_error_msg(400, "Invalid or empty JSON body", fmt)
            return

        emp = storage.add_employee(data)
        self._send_ok(emp, fmt, root_tag="employee", item_tag="employee")

    # ---------- POST ----------
    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        fmt = self._negotiate_format(query)

        if not path.startswith("/employees/"):
            self._send_error_msg(404, "Only POST /employees/<id> supported", fmt)
            return

        try:
            emp_id_str = path.split("/")[2]
            emp_id = int(emp_id_str)
        except (IndexError, ValueError):
            self._send_error_msg(400, "Invalid employee id in path", fmt)
            return

        data = self._read_request_body_as_json()
        if data is None:
            self._send_error_msg(400, "Invalid or empty JSON body", fmt)
            return

        updated = storage.update_employee(emp_id, data)
        if updated is None:
            self._send_error_msg(404, "Employee not found", fmt)
            return

        self._send_ok(updated, fmt, root_tag="employee", item_tag="employee")

    # ---------- Helpers ----------
    def _send_ok(self, obj, fmt: str, root_tag="response", item_tag="item"):
        if fmt == "xml":
            body = to_xml(obj, root_tag=root_tag, item_tag=item_tag)
            self._send_response(200, body, "application/xml; charset=utf-8")
        else:
            body = to_json(obj)
            self._send_response(200, body, "application/json; charset=utf-8")

    def _send_error_msg(self, status: int, msg: str, fmt: str):
        payload = {"error": msg, "status": status}
        if fmt == "xml":
            body = to_xml(payload, root_tag="error")
            self._send_response(status, body, "application/xml; charset=utf-8")
        else:
            body = to_json(payload)
            self._send_response(status, body, "application/json; charset=utf-8")

    def log_message(self, format, *args):
        # mai silențios; poți păstra logurile dacă vrei
        print(f"[DW] {self.address_string()} - {format % args}")


def run(server_port: int):
    server_address = ("", server_port)
    httpd = ThreadingHTTPServer(server_address, DWRequestHandler)
    print(f"[DW] Server pornit pe portul {server_port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[DW] Oprit manual")


if __name__ == "__main__":
    port = 8001
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    run(port)
