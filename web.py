"""Serve the local ChromaDB assistant on localhost only."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from assistant import answer, collection
from assess import CASES
import sys
import webbrowser

ROOT = Path(__file__).parent


class ManualHandler(BaseHTTPRequestHandler):
    def reply(self, content, mime='application/json', status=200):
        data = content.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/':
            self.reply((ROOT / 'index.html').read_text(), 'text/html')
        elif self.path == '/questions':
            self.reply(json.dumps([{'question': q} for q, _, _ in CASES]))
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != '/ask':
            return self.send_error(404)
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self.send_error(400)
        if not 0 < size <= 4096:
            return self.send_error(400)
        question = self.rfile.read(size).decode('utf-8').strip()
        self.reply(json.dumps(answer(question)))


if __name__ == '__main__':
    collection()
    server = HTTPServer(('127.0.0.1', 8000), ManualHandler)
    print('Open http://127.0.0.1:8000 in your browser. Stop with Ctrl+C.', flush=True)
    if '--open' in sys.argv:
        webbrowser.open('http://127.0.0.1:8000')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
