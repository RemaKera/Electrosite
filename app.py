import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

BASE = Path(__file__).parent
DATA = BASE / "items.json"
OWNER_KEY = "VG9wU2VjcmV0LTIwMjY="  # менять список можно только с этим ключом в заголовке X-Owner-Key

def load():
    if not DATA.exists():
        return []
    return json.loads(DATA.read_text(encoding="utf-8"))

def save(items):
    DATA.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html = (BASE / "black-yellow.html").read_text(encoding="utf-8")
            self._send(200, html, "text/html; charset=utf-8")
        elif self.path == "/api/items":
            self._send(200, json.dumps(load(), ensure_ascii=False))
        else:
            self._send(404, '{"error":"нет такого адреса"}')

    def _json_body(self):
        ln = int(self.headers.get("Content-Length", 0) or 0)
        if ln <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(ln).decode("utf-8"))
        except Exception:
            return {}

    def do_POST(self):
        if self.path == "/api/items":
            if self.headers.get("X-Owner-Key") != OWNER_KEY:
                self._send(403, '{"error":"нет ключа владельца: менять список может только владелец"}')
                return
            body = self._json_body()
            for f in ("cat", "title", "price", "was", "src", "href"):
                if f not in body:
                    self._send(400, '{"error":"не хватает поля: ' + f + '"}')
                    return
            try:
                body["price"] = int(body["price"])
                body["was"] = int(body["was"])
            except (TypeError, ValueError):
                self._send(400, '{"error":"price и was должны быть числами"}')
                return
            items = load()
            items.append(body)
            save(items)
            self._send(200, json.dumps({"ok": True, "count": len(items)}, ensure_ascii=False))
        else:
            self._send(404, '{"error":"нет такого адреса"}')

    def do_DELETE(self):
        if self.path.startswith("/api/items/"):
            if self.headers.get("X-Owner-Key") != OWNER_KEY:
                self._send(403, '{"error":"нет ключа владельца"}')
                return
            try:
                idx = int(self.path.split("/")[-1])
            except ValueError:
                self._send(400, '{"error":"индекс должен быть числом"}')
                return
            items = load()
            if idx < 0 or idx >= len(items):
                self._send(404, '{"error":"нет такой позиции"}')
                return
            removed = items.pop(idx)
            save(items)
            self._send(200, json.dumps({"ok": True, "removed": removed["title"]}, ensure_ascii=False))
        else:
            self._send(404, '{"error":"нет такого адреса"}')

    def log_message(self, fmt, *args):
        print(f"[{self.client_address[0]}] {fmt % args}")

if __name__ == "__main__":
    import sys
    host = "0.0.0.0" if "--public" in sys.argv else "127.0.0.1"
    print("Сайт запущен:  http://127.0.0.1:8000")
    print("Просмотр — всем. Изменения (POST/DELETE /api/items) — только с X-Owner-Key:", OWNER_KEY)
    if host == "0.0.0.0":
        print("Режим PUBLIC: слушаем все интерфейсы (0.0.0.0). Для доступа с других устройств нужен туннель/хостинг.")
    HTTPServer((host, 8000), Handler).serve_forever()
