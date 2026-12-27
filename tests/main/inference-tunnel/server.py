#!/usr/bin/env python3
"""Minimal OpenAI-compatible server standing in for the host's inference snap.

Serves one model, `stub-model`, which answers every chat completion with
"tunnel ok" — enough for the SDK test to prove that hax reached a service on
the host through the tunnel. Streaming and non-streaming requests both work.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPLY = "tunnel ok"


def chunk(delta, finish=None):
    return {
        "id": "stub", "object": "chat.completion.chunk", "created": 0,
        "model": "stub-model",
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            self._send(200, json.dumps({
                "object": "list",
                "data": [{"id": "stub-model", "object": "model"}],
            }))
        else:
            self._send(404, "{}")

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            payload = json.loads(body or b"{}")
        except ValueError:
            payload = {}
        if payload.get("stream"):
            events = [chunk({"role": "assistant", "content": REPLY}),
                      chunk({}, "stop")]
            stream = "".join("data: " + json.dumps(e) + "\n\n" for e in events)
            self._send(200, stream + "data: [DONE]\n\n", "text/event-stream")
        else:
            self._send(200, json.dumps({
                "id": "stub", "object": "chat.completion", "created": 0,
                "model": "stub-model",
                "choices": [{"index": 0,
                             "message": {"role": "assistant",
                                         "content": REPLY},
                             "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 2,
                          "total_tokens": 3},
            }))

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", 8400), Handler).serve_forever()
