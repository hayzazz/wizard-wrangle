"""Serve site/ on http://localhost:8123 for the browser tests.
Like `python -m http.server`, but with a longer queue: several test pages loading at once overflow the standard one."""
import os
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler


class Server(ThreadingHTTPServer):
    request_queue_size = 256


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def log_message(self, *args):
        pass


site = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site')
print('http://localhost:8123', flush=True)
Server(('127.0.0.1', 8123), partial(Handler, directory=site)).serve_forever()
