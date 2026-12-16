"""Build the Tinesight theme.

Reads src/tinesight.theme.css and assets/parts.json, embeds assets/bg.jpg,
haze.png, mask.png, parts.png and logo.png as
base64 data URLs, and writes:
  dist/tinesight.theme.css   the theme to drop in Sunbird's themes folder
  dist/preview.html          a WebGPU preview with buttons for each event

then copies the theme into Sunbird's themes folder, over the last build, so
Discord picks up the change. Pass --no-install to skip that.

Usage: python tools/build.py [--author NAME] [--no-install] [--themes DIR]
"""

import argparse
import base64
import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Where Sunbird reads themes from on this machine.
THEMES_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "Discord" / "phoenix" / "sunbird" / "themes"


def data_url(path: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def parts_consts(path: Path) -> str:
    """WGSL constants for where the ear, tail and rump patch sit, in the
    scene and in parts.png, and where the ear and tail turn, from what
    prep_images.py wrote."""
    places = json.loads(path.read_text(encoding="utf-8"))
    f = lambda v: f"{float(v):.1f}"
    lines = []
    for name in ("ear", "tail", "rump"):
        for where in ("scene", "atlas"):
            x, y, w, h = places[name][where]
            lines.append(f"const {name.upper()}_{where.upper()}: vec4f = vec4f({f(x)}, {f(y)}, {f(w)}, {f(h)});")
    for name in ("ear_pivot", "tail_pivot"):
        x, y = places[name]
        lines.append(f"const {name.upper()}: vec2f = vec2f({f(x)}, {f(y)});")
    for name in ("bird", "turkey", "landing"):
        c = places[name]
        x, y, w, h = c["atlas"]
        lines.append(f"const {name.upper()}_FRAME: vec4f = vec4f({f(x)}, {f(y)}, {f(w)}, {f(h)});")
        lines.append(f"const {name.upper()}_FRAMES: f32 = {f(c['frames'])};")
        lines.append(f"const {name.upper()}_COLS: f32 = {f(c['cols'])};")
        lines.append(f"const {name.upper()}_FEET: f32 = {c['feet']:.3f};")
    lines.append(f"const PARTS_GAP: f32 = {f(places['gap'])};")
    lines.append(f"const PARTS_SIZE: vec2f = vec2f({f(places['size'][0])}, {f(places['size'][1])});")
    return "\n   ".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--author", default="PicSoul")
    ap.add_argument("--no-install", action="store_true", help="don't copy into Sunbird's themes folder")
    ap.add_argument("--themes", type=Path, default=THEMES_DIR, help="Sunbird's themes folder")
    args = ap.parse_args()

    src = (ROOT / "src" / "tinesight.theme.css").read_text(encoding="utf-8")
    theme = (
        src.replace("{{AUTHOR}}", args.author)
        .replace("{{IMAGE_BG}}", data_url(ROOT / "assets" / "bg.jpg", "image/jpeg"))
        .replace("{{IMAGE_HAZE}}", data_url(ROOT / "assets" / "haze.png", "image/png"))
        .replace("{{IMAGE_LOGO}}", data_url(ROOT / "assets" / "logo.png", "image/png"))
        .replace("{{IMAGE_MASK}}", data_url(ROOT / "assets" / "mask.png", "image/png"))
        .replace("{{IMAGE_PARTS}}", data_url(ROOT / "assets" / "parts.png", "image/png"))
        .replace("{{PARTS_CONSTS}}", parts_consts(ROOT / "assets" / "parts.json"))
    )
    if "{{" in theme:
        raise SystemExit("a {{placeholder}} is left in the theme")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    out = dist / "tinesight.theme.css"
    out.write_text(theme, encoding="utf-8", newline="\n")

    template = (ROOT / "tools" / "preview_template.html").read_text(encoding="utf-8")
    # Keep "</script>" out of the embedded JSON.
    payload = json.dumps(theme).replace("</", "<\\/")
    (dist / "preview.html").write_text(
        template.replace("/*THEME_JSON*/", payload), encoding="utf-8", newline="\n"
    )
    print(f"{out.name}: {out.stat().st_size:,} bytes")
    print(f"preview.html: {(dist / 'preview.html').stat().st_size:,} bytes")

    if not args.no_install:
        if not args.themes.is_dir():
            raise SystemExit(f"Sunbird's themes folder isn't there: {args.themes}")
        installed = args.themes / out.name
        shutil.copyfile(out, installed)
        print(f"installed: {installed}")


if __name__ == "__main__":
    main()
