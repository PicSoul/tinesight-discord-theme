"""Build the Tinesight theme.

Reads src/tinesight.theme.css and assets/parts.json, embeds assets/bg.jpg,
haze.png, mask.png, parts.png and logo.png as
base64 data URLs, and writes:
  dist/tinesight.theme.css   the theme to drop in Sunbird's themes folder
  dist/preview.html          a WebGPU preview with buttons for each event
  dist/store/tinesight/      the theme as the Ultracord store takes it: its
                             pictures as files beside it, and its still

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
# Where Sunbird reads themes from on this machine: Discord-PhoenixData, or the
# older Discord\phoenix path (which a Discord update in December 2026 stopped
# pointing at it), whichever is there.
_LOCAL = Path(os.environ.get("LOCALAPPDATA", ""))
THEMES_DIR = next(
    (d for d in (_LOCAL / "Discord-PhoenixData" / "sunbird" / "themes", _LOCAL / "Discord" / "phoenix" / "sunbird" / "themes") if d.is_dir()),
    _LOCAL / "Discord-PhoenixData" / "sunbird" / "themes",
)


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
    bow = places["bow"]
    x, y, w, h = bow["atlas"]
    lines.append(f"const BOW_ATLAS: vec4f = vec4f({f(x)}, {f(y)}, {f(w)}, {f(h)});")
    lines.append(f"const BOW_PIN: vec2f = vec2f({f(bow['pin'][0])}, {f(bow['pin'][1])});")
    lines.append(f"const BOW_RING: vec3f = vec3f({f(bow['ring'][0])}, {f(bow['ring'][1])}, {f(bow['ring'][2])});")
    lines.append(f"const PARTS_GAP: f32 = {f(places['gap'])};")
    lines.append(f"const PARTS_SIZE: vec2f = vec2f({f(places['size'][0])}, {f(places['size'][1])});")
    return "\n   ".join(lines)


# The theme's pictures, by placeholder: the file in assets/, its type, and
# its name beside the theme in the store's folder.
IMAGES = {
    "BG": ("bg.jpg", "image/jpeg", "tinesight.jpg"),
    "HAZE": ("haze.png", "image/png", "tinesight-haze.png"),
    "LOGO": ("logo.png", "image/png", "tinesight-logo.png"),
    "MASK": ("mask.png", "image/png", "tinesight-mask.png"),
    "PARTS": ("parts.png", "image/png", "tinesight-parts.png"),
}


def fill(src: str, author: str, consts: str, picture) -> str:
    """The theme source with its placeholders filled, each picture as
    `picture(key)` gives it (embedded, or a file's name)."""
    theme = src.replace("{{AUTHOR}}", author).replace("{{PARTS_CONSTS}}", consts)
    for key in IMAGES:
        theme = theme.replace("{{IMAGE_" + key + "}}", picture(key))
    if "{{" in theme:
        raise SystemExit("a {{placeholder}} is left in the theme")
    return theme


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--author", default="PicSoul")
    ap.add_argument("--no-install", action="store_true", help="don't copy into Sunbird's themes folder")
    ap.add_argument("--themes", type=Path, default=THEMES_DIR, help="Sunbird's themes folder")
    args = ap.parse_args()

    src = (ROOT / "src" / "tinesight.theme.css").read_text(encoding="utf-8")
    consts = parts_consts(ROOT / "assets" / "parts.json")
    theme = fill(src, args.author, consts, lambda key: data_url(ROOT / "assets" / IMAGES[key][0], IMAGES[key][1]))
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    out = dist / "tinesight.theme.css"
    out.write_text(theme, encoding="utf-8", newline="\n")

    # The same theme as the Ultracord store takes it: a folder of its own,
    # each picture a file beside the theme (the store puts them in the file
    # people download), and the still phones show instead of the shader.
    store = dist / "store" / "tinesight"
    if store.exists():
        shutil.rmtree(store)
    store.mkdir(parents=True)
    for key, (asset, _, name) in IMAGES.items():
        shutil.copyfile(ROOT / "assets" / asset, store / name)
    (store / "tinesight.theme.css").write_text(
        fill(src, args.author, consts, lambda key: IMAGES[key][2]), encoding="utf-8", newline="\n"
    )
    shutil.copyfile(dist / "tinesight.webp", store / "tinesight.webp")
    print(f"store folder: {store.relative_to(ROOT)} ({len(list(store.iterdir()))} files)")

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
