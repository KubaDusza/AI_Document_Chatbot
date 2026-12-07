"""Streams the chat answers from Lambda (through AWS Lambda Web Adapter, which runs this small web server).
Everything else is handler.py; this only sends its events as they come, one JSON object per line, like the
original app updated the chat while the model was writing."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import handler


def event(method, body=""):
    return {"requestContext": {"http": {"method": method}}, "body": body}


class Server(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def send_plain(self, result):
        body = result["body"].encode()
        self.send_response(result["statusCode"])
        for key, value in result["headers"].items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.send_plain(handler.handler(event("GET"), None))

    def do_POST(self):
        raw = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 200000)).decode("utf-8", "replace")
        events = handler.stream_events(raw)
        if events is None:  # not a streamed request: answer in one piece
            return self.send_plain(handler.handler(event("POST", raw), None))
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        try:
            for item in events:
                self.chunk(json.dumps(item, ensure_ascii=False) + "\n")
        except (ValueError, KeyError, TypeError) as error:
            self.chunk(json.dumps({"error": str(error) or "Bad request."}) + "\n")
        except Exception:  # keep the stream well-formed if Bedrock fails mid-answer
            self.chunk(json.dumps({"error": "The model did not answer. Try again."}) + "\n")
        self.wfile.write(b"0\r\n\r\n")

    def chunk(self, text):
        data = text.encode()
        self.wfile.write(f"{len(data):x}\r\n".encode() + data + b"\r\n")
        self.wfile.flush()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8080), Server).serve_forever()
