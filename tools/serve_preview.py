"""Serve dist/ on http://127.0.0.1:8765 for Tinesight Studio (the preview),
and save what the page sends back, such as stills and clip frames.

  python tools/serve_preview.py [--open] [--out DIR] [--port 8765]

Open http://127.0.0.1:8765/preview.html, or pass --open (preview.bat does).
Served this way the page reloads itself whenever the build writes a new
preview.html, so changes show as soon as the theme is rebuilt.

A POST to /save/<name> writes its body to
<out>/<name> (a bare file name, no folders); <out> is media/captures by
default, which git ignores. DEVELOPMENT.md shows how the page renders stills
and frames and sends them here.
"""

import argparse
import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Handler(SimpleHTTPRequestHandler):
    out: Path

    def do_POST(self):
        name = Path(self.path.removeprefix("/save/")).name
        if not self.path.startswith("/save/") or not name:
            self.send_error(404)
            return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        (self.out / name).write_bytes(body)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"saved {len(body)} bytes".encode())

    def end_headers(self):
        # Always fresh, so a rebuild is seen at once.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "media" / "captures")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--open", action="store_true", help="open the studio in the browser")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    Handler.out = args.out
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(ROOT / "dist")))
    url = f"http://127.0.0.1:{args.port}/preview.html"
    print(f"Tinesight Studio: {url}  (saves go to {args.out}; close this window to stop)")
    if args.open:
        threading.Timer(0.5, webbrowser.open, (url,)).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
