"""Небольшой OpenAI-совместимый сервер для проверки скриптов без доступа к стенду.

Он НЕ используется для отчёта: это только тестовая заглушка для /v1/models,
/v1/embeddings и /v1/responses.  В ответе на пакетный embeddings-запрос
элементы намеренно возвращаются в обратном порядке, чтобы проверить, что
build_index.py сопоставляет вектор по полю index.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIM = 48


def text_vector(text: str) -> list[float]:
    words = re.findall(r"[a-zа-я0-9]+", text.lower())
    vector = [0.0] * DIM
    for word in words:
        digest = hashlib.sha256(word.encode("utf-8")).digest()
        bucket = int.from_bytes(digest[:4], "big") % DIM
        sign = 1.0 if digest[4] % 2 else -1.0
        vector[bucket] += sign
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        vector[0] = 1.0
        return vector
    return [value / norm for value in vector]


class Handler(BaseHTTPRequestHandler):
    server_version = "MockOpenAI/1.0"

    def log_message(self, fmt, *args):  # noqa: A003
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _send_json(self, payload, status=200):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        if self.path.rstrip("/") == "/v1/models":
            self._send_json(
                {
                    "object": "list",
                    "data": [
                        {"id": "mock-embed-model", "object": "model", "created": int(time.time())},
                        {"id": "mock-chat-model", "object": "model", "created": int(time.time())},
                    ],
                }
            )
        else:
            self._send_json({"error": {"message": "not found"}}, 404)

    def do_POST(self):  # noqa: N802
        path = self.path.rstrip("/")
        if path == "/v1/embeddings":
            body = self._json_body()
            inputs = body.get("input")
            if isinstance(inputs, str):
                inputs = [inputs]
            data = [
                {"object": "embedding", "index": i, "embedding": text_vector(str(text))}
                for i, text in enumerate(inputs or [])
            ]
            # Нарочно отдаём в обратном порядке, сохраняя index.
            data.reverse()
            self._send_json(
                {
                    "object": "list",
                    "data": data,
                    "model": body.get("model"),
                    "usage": {"prompt_tokens": 1, "total_tokens": 1},
                }
            )
            return
        if path == "/v1/responses":
            body = self._json_body()
            text = body.get("input", "")
            if isinstance(text, list):
                text = json.dumps(text, ensure_ascii=False)
            if "Фрагменты корпуса:" in text:
                match = re.search(r"\[(F\d+)\]", text)
                tag = match.group(1) if match else "?"
                answer = f"MOCK RAG: опираюсь на фрагмент [{tag}]."
            else:
                answer = "MOCK NO RAG: отвечаю по своим знаниям."
            self._send_json(
                {
                    "id": "resp_mock",
                    "object": "response",
                    "created_at": int(time.time()),
                    "status": "completed",
                    "model": body.get("model"),
                    "output": [
                        {
                            "id": "msg_mock",
                            "type": "message",
                            "status": "completed",
                            "role": "assistant",
                            "content": [{"type": "output_text", "text": answer, "annotations": []}],
                        }
                    ],
                    "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
                    "parallel_tool_calls": True,
                    "tool_choice": "auto",
                    "tools": [],
                }
            )
            return
        self._send_json({"error": {"message": "not found"}}, 404)


def main() -> int:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Mock server on http://127.0.0.1:{port}/v1", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
