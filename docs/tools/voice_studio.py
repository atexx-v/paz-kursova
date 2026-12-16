import json
import mimetypes
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
PRESENTATION = os.path.join(DOCS, "presentation")
AUDIO = os.path.join(PRESENTATION, "audio")
VIDEO = os.path.join(DOCS, "video")
SLIDES = os.path.join(PRESENTATION, "slides")
FONTS = os.path.join(PRESENTATION, "fonts")
APPROVED = os.path.join(AUDIO, "approved.json")
NAME = re.compile(r"^(slide_\d\d|flight_V[12])$")
EXTENSIONS = {"audio/webm": ".webm", "audio/ogg": ".ogg", "audio/mp4": ".m4a", "audio/wav": ".wav", "audio/mpeg": ".mp3"}


def load_script():
    with open(os.path.join(PRESENTATION, "script.json"), encoding="utf-8") as stream:
        return json.load(stream)


def load_approved():
    if os.path.exists(APPROVED):
        with open(APPROVED, encoding="utf-8") as stream:
            return json.load(stream)
    return {}


def find_audio(name):
    if not os.path.isdir(AUDIO):
        return None
    for file in sorted(os.listdir(AUDIO)):
        base, extension = os.path.splitext(file)
        if base == name and extension != ".json":
            return os.path.join(AUDIO, file)
    return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def reply(self, code, body, content_type="application/json; charset=utf-8", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_file(self, path):
        if not path or not os.path.isfile(path):
            self.reply(404, {"error": "not found"})
            return
        size = os.path.getsize(path)
        content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if path.endswith(".webm"):
            content_type = "audio/webm"
        start, end = 0, size - 1
        code = 200
        header = self.headers.get("Range")
        if header:
            match = re.match(r"bytes=(\d*)-(\d*)", header)
            if match:
                if match.group(1):
                    start = int(match.group(1))
                if match.group(2):
                    end = min(int(match.group(2)), size - 1)
                code = 206
        with open(path, "rb") as stream:
            stream.seek(start)
            data = stream.read(end - start + 1)
        headers = {"Accept-Ranges": "bytes"}
        if code == 206:
            headers["Content-Range"] = "bytes %d-%d/%d" % (start, end, size)
        self.reply(code, data, content_type, headers)

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path == "/":
            self.send_file(os.path.join(HERE, "voice_studio.html"))
        elif path == "/api/script":
            approved = load_approved()
            items = load_script()
            for item in items:
                item["recorded"] = find_audio(item["id"]) is not None
                item["approved"] = bool(approved.get(item["id"]))
            self.reply(200, items)
        elif path.startswith("/slides/"):
            self.send_file(os.path.join(SLIDES, os.path.basename(path)))
        elif path.startswith("/video/"):
            self.send_file(os.path.join(VIDEO, os.path.basename(path)))
        elif path == "/fonts/Montserrat.ttf":
            self.send_file(os.path.join(FONTS, "Montserrat.ttf"))
        elif path.startswith("/audio/"):
            name = os.path.basename(path)
            self.send_file(find_audio(name) if NAME.match(name) else None)
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        path = unquote(urlparse(self.path).path)
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        if path.startswith("/api/audio/"):
            name = os.path.basename(path)
            if not NAME.match(name) or not body:
                self.reply(400, {"error": "bad request"})
                return
            os.makedirs(AUDIO, exist_ok=True)
            old = find_audio(name)
            if old:
                os.remove(old)
            content_type = (self.headers.get("Content-Type") or "").split(";")[0]
            target = os.path.join(AUDIO, name + EXTENSIONS.get(content_type, ".webm"))
            with open(target, "wb") as stream:
                stream.write(body)
            approved = load_approved()
            approved[name] = False
            with open(APPROVED, "w", encoding="utf-8") as stream:
                json.dump(approved, stream, ensure_ascii=False, indent=1)
            self.reply(200, {"saved": os.path.basename(target), "bytes": len(body)})
        elif path.startswith("/api/approve/"):
            name = os.path.basename(path)
            if not NAME.match(name):
                self.reply(400, {"error": "bad request"})
                return
            value = bool(json.loads(body or b"{}").get("approved", True))
            approved = load_approved()
            approved[name] = value
            os.makedirs(AUDIO, exist_ok=True)
            with open(APPROVED, "w", encoding="utf-8") as stream:
                json.dump(approved, stream, ensure_ascii=False, indent=1)
            self.reply(200, {"approved": value})
        else:
            self.reply(404, {"error": "not found"})


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print("Студія озвучки: http://localhost:%d" % port, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
