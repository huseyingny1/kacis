"""Kaçış sunucusu: oyunu sunar ve ortak skor tablosunu tutar. Yalnızca standart kütüphane."""
import json
import os
import re
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8000"))
DATA_FILE = os.environ.get("SCORES_FILE", os.path.join(ROOT, "scores.json"))
GIST_ID = os.environ.get("GIST_ID", "").strip()
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

HEROES = ("kivilcim", "ruzgar", "tas", "golge")
TOP_N = 10
MAX_MS = 60 * 60 * 1000          # 1 saatten uzun skor kabul edilmez
PID_RE = re.compile(r"^[a-z0-9]{12}$")
POST_GAP = 2.0                    # aynı IP'den iki gönderim arası en az saniye

lock = threading.Lock()
scores = {h: {} for h in HEROES}  # kahraman -> oyuncu id -> {name, ms, at}
dirty = False
last_post = {}


def load():
    global scores
    raw = None
    if GIST_ID and GITHUB_TOKEN:
        try:
            req = urllib.request.Request(f"https://api.github.com/gists/{GIST_ID}", headers=_gh_headers())
            with urllib.request.urlopen(req, timeout=10) as r:
                gist = json.load(r)
            content = gist["files"].get("scores.json", {}).get("content")
            if content:
                raw = json.loads(content)
            print("skorlar gist'ten yüklendi", flush=True)
        except Exception as e:
            print("gist okunamadı:", e, flush=True)
    if raw is None and os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            raw = json.load(f)
    if isinstance(raw, dict):
        for h in HEROES:
            if isinstance(raw.get(h), dict):
                scores[h] = raw[h]


def _gh_headers():
    return {"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json", "User-Agent": "kacis"}


def save_loop():
    """Değişiklik varsa 15 sn'de bir diske (ve varsa gist'e) yazar."""
    global dirty
    while True:
        time.sleep(15)
        with lock:
            if not dirty:
                continue
            body = json.dumps(scores, ensure_ascii=False)
            dirty = False
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                f.write(body)
        except OSError as e:
            print("dosyaya yazılamadı:", e, flush=True)
        if GIST_ID and GITHUB_TOKEN:
            try:
                data = json.dumps({"files": {"scores.json": {"content": body}}}).encode()
                req = urllib.request.Request(f"https://api.github.com/gists/{GIST_ID}", data=data, method="PATCH", headers=_gh_headers())
                urllib.request.urlopen(req, timeout=10).close()
            except Exception as e:
                print("gist'e yazılamadı:", e, flush=True)
                with lock:
                    dirty = True


def top():
    out = {}
    for h in HEROES:
        rows = sorted(scores[h].items(), key=lambda kv: -kv[1]["ms"])[:TOP_N]
        out[h] = [{"id": pid, "name": r["name"], "ms": r["ms"]} for pid, r in rows]
    return out


def clean_name(name):
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    name = "".join(ch for ch in name if ch.isprintable())[:16]
    return name or "İsimsiz"


class Handler(BaseHTTPRequestHandler):
    server_version = "Kacis/1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(ROOT, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8", {"Cache-Control": "no-cache"})
        elif path == "/api/scores":
            with lock:
                self._send(200, top(), extra={"Cache-Control": "no-store"})
        elif path == "/health":
            self._send(200, b"ok", "text/plain")
        else:
            self._send(404, b"bulunamadi", "text/plain")

    def do_POST(self):
        global dirty
        if self.path.split("?")[0] != "/api/scores":
            return self._send(404, {"error": "bulunamadı"})
        ip = self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[0].strip()
        now = time.time()
        if now - last_post.get(ip, 0) < POST_GAP:
            return self._send(429, {"error": "çok hızlı"})
        last_post[ip] = now
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n > 2000:
                raise ValueError
            data = json.loads(self.rfile.read(n))
            hero, pid, ms = data["hero"], data["pid"], int(data["ms"])
            if hero not in HEROES or not PID_RE.match(str(pid)) or not (0 < ms <= MAX_MS):
                raise ValueError
        except Exception:
            return self._send(400, {"error": "geçersiz istek"})
        name = clean_name(data.get("name"))
        with lock:
            old = scores[hero].get(pid)
            improved = old is None or ms > old["ms"]
            if improved:
                scores[hero][pid] = {"name": name, "ms": ms, "at": int(now)}
            elif old["name"] != name:
                old["name"] = name
            dirty = True
            best = scores[hero][pid]["ms"]
            res = {"improved": improved, "best": best, "top": top()}
        self._send(200, res)


if __name__ == "__main__":
    load()
    threading.Thread(target=save_loop, daemon=True).start()
    print(f"Kaçış http://0.0.0.0:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
