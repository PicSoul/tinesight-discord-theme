"""Serve dist/ on http://127.0.0.1:8765 for the preview, and save what the
page sends back, such as stills and clip frames.

  python tools/serve_preview.py [--out DIR] [--port 8765]

Open http://127.0.0.1:8765/preview.html (browser automation that refuses
file:// pages can open this). A POST to /save/<name> writes its body to
<out>/<name> (a bare file name, no folders); <out> is media/captures by
default, which git ignores. DEVELOPMENT.md shows how the page renders stills
and frames and sends them here.
"""

import argparse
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

    def log_message(self, *args):
        pass


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "media" / "captures")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    Handler.out = args.out
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(ROOT / "dist")))
    print(f"http://127.0.0.1:{args.port}/preview.html  (saving to {args.out})")
    server.serve_forever()


if __name__ == "__main__":
    main()
