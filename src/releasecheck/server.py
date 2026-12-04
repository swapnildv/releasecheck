from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make_server(html, port=0):
    """Serve one report on this machine only."""
    body = html.encode("utf-8", errors="replace")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            port_number = self.server.server_address[1]
            # Rejecting other Host names stops web pages from reading the report via DNS rebinding.
            if self.headers.get("Host") not in (f"127.0.0.1:{port_number}", f"localhost:{port_number}"):
                self.send_error(403)
                return
            if self.path != "/":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
