"""Prepare the images the Tinesight theme embeds, from the layered scene.

Reads assets/deer_background.psd, whose layers are, bottom to top:
  background   the woods alone, with no deer in them
  mask         black and white: white where open, distant mist shows, grey
               on faint far trunks, black on near things
  tail         the buck's tail, which sits behind him
  deer         the buck without his ear or tail
  ear          his near ear
  ear_pivot, tail_pivot   a dot each where the ear and tail turn

and the animals' animated GIFs in assets/ (bird.gif, turkey.gif, birds.gif),
and the bow drawn when you're pinged (bow.png).

Writes into assets/:
  bg.jpg      the background and the buck, without his ear or tail (the
              theme's main @image)
  parts.png   the ear, the tail, and the patch of the buck that covers the
              tail's base, side by side, then each animal's frames as dark
              silhouettes in a grid, and the bow in a column (@image parts), with
  parts.json  where each sits in the scene and in parts.png, and the pivots
  haze.png    a quarter-size map of the whole scene (@image haze):
                R  how open / far away each spot is (blurred brightness):
                   high in the misty gaps between trunks, low on the buck,
                   the near trunks and the undergrowth
                G  the same brightness, barely blurred, for crisper edges
                B  a soft "sky glow" falloff from the brightest patch of
                   mist, where the light shafts come from
  mask.png    half size; in R, white where something stands nearer than the
              arrow's flight: the buck (from his layers) and the near trunk
              left of him, so the arrow passes behind them; in G, how open and
              far off each spot is, from the PSD's `mask` layer (white is
              distant mist), which the animals show by (@image mask)
  logo.png    the Tinesight logo, cropped to what it draws and made smaller,
              for the faint watermark (@image logo)

Usage: python tools/prep_images.py [<scene.psd>] [--logo <Logo.png>]
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from psd_tools import PSDImage
from scipy import ndimage

from psd_layers import find, on_canvas

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
# Room around each part in parts.png, so filtering at its edges never
# reaches the next one, and around the tail for the patch that covers it.
GAP = 4
TAIL_COVER = 40

# The animals, from animated GIFs in assets/: which GIF, and the size each
# frame is cut to (width, height; 0 keeps the shape), as silhouettes.
CRITTERS = {
    "bird": ("bird", (96, 0)),        # one bird flapping, for the flock
    "turkey": ("turkey", (0, 96)),    # a tom strutting
    "landing": ("birds", (109, 0)),   # a few birds landing, pecking, leaving
}
# How many frames a grid row holds.
CRITTER_COLS = 10

# The bow you draw when pinged (assets/bow.png, the bow alone on transparency,
# seen from behind it at full draw): where its fiber pin is, and the middle
# and radius of its sight housing's ring, in that picture's pixels.
BOW_PIN = (115.6, 441.2)
BOW_RING = (113.5, 440.0, 33.0)


def norm(a: np.ndarray, lo: float, hi: float) -> np.ndarray:
    lo_v, hi_v = np.percentile(a, [lo, hi])
    return np.clip((a - lo_v) / max(hi_v - lo_v, 1e-6), 0.0, 1.0)


def drawn_box(image: Image.Image, pad: int) -> tuple[int, int, int, int]:
    """The box around what an RGBA image draws, `pad` wider all round."""
    ys, xs = np.nonzero(np.asarray(image)[..., 3] > 0)
    return (
        max(int(xs.min()) - pad, 0),
        max(int(ys.min()) - pad, 0),
        min(int(xs.max()) + pad + 1, image.width),
        min(int(ys.max()) + pad + 1, image.height),
    )


def silhouettes(path: Path, fit: tuple[int, int]) -> dict:
    """The frames of an animated GIF cut to the box all of them draw in,
    sized to `fit`, as dark shapes whose alpha is the frame's; and how far
    down the frame its lowest drawn row is (0 to 1), where feet stand."""
    gif = Image.open(path)
    frames = []
    for i in range(gif.n_frames):
        gif.seek(i)
        frames.append(gif.convert("RGBA"))
    alpha = np.maximum.reduce([np.asarray(f)[..., 3] for f in frames])
    ys, xs = np.nonzero(alpha > 0)
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    bw, bh = box[2] - box[0], box[3] - box[1]
    w, h = fit
    size = (w, round(bh * w / bw)) if w else (round(bw * h / bh), h)
    out = []
    for f in frames:
        a = f.crop(box).getchannel("A").resize(size, Image.LANCZOS)
        dark = Image.new("RGBA", size, (20, 17, 14, 0))
        dark.putalpha(a)
        out.append(dark)
    # Feet: the lowest row most frames draw down to.
    lows = [np.nonzero(np.asarray(f)[..., 3] > 40)[0].max() for f in out if np.asarray(f)[..., 3].max() > 40]
    feet = float(np.median(lows) + 1) / size[1]
    return {"frames": out, "cols": min(CRITTER_COLS, len(out)), "feet": round(feet, 3)}


def pivot(psd: PSDImage, name: str) -> list[float]:
    alpha = np.asarray(on_canvas(psd, find(psd, name)))[..., 3].astype(np.float64)
    ys, xs = np.indices(alpha.shape)
    return [round(float((xs * alpha).sum() / alpha.sum()), 1), round(float((ys * alpha).sum() / alpha.sum()), 1)]


def prep_scene(src: Path) -> None:
    psd = PSDImage.open(src)
    layers = {name: on_canvas(psd, find(psd, name)) for name in ("background", "tail", "deer", "ear")}
    w, h = psd.size

    # The still scene: everything but the ear and tail, which the shader
    # draws turned as they move.
    still = layers["background"].copy()
    still.alpha_composite(layers["deer"])
    still.convert("RGB").save(ASSETS / "bg.jpg", quality=86, optimize=True, progressive=False, subsampling=0)

    # The ear, the tail and the bit of buck over the tail's base, packed in
    # a row, each with where it came from.
    tail_box = drawn_box(layers["tail"], GAP)
    cover_box = (
        max(tail_box[0] - TAIL_COVER, 0),
        max(tail_box[1] - TAIL_COVER, 0),
        min(tail_box[2] + TAIL_COVER, w),
        min(tail_box[3] + TAIL_COVER, h),
    )
    pieces = {
        "ear": (layers["ear"], drawn_box(layers["ear"], GAP)),
        "tail": (layers["tail"], tail_box),
        "rump": (layers["deer"], cover_box),
    }

    # The animals' frames, as silhouettes, each set in a grid of its own.
    critters = {name: silhouettes(ASSETS / f"{source}.gif", fit) for name, (source, fit) in CRITTERS.items()}

    row_w = sum(box[2] - box[0] for _, box in pieces.values()) + GAP * (len(pieces) + 1)
    row_h = max(box[3] - box[1] for _, box in pieces.values()) + GAP * 2
    grids = {}
    for name, c in critters.items():
        cols = c["cols"]
        rows = -(-len(c["frames"]) // cols)
        fw, fh = c["frames"][0].size
        grids[name] = (cols * (fw + GAP), rows * (fh + GAP))
    # The bow, in a column of its own beside the rest.
    bow = Image.open(ASSETS / "bow.png").convert("RGBA")
    left = max([row_w] + [GAP + gw for gw, _ in grids.values()])
    width = left + bow.width + GAP
    height = max(row_h + sum(gh for _, gh in grids.values()), GAP + bow.height + GAP)
    atlas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    places = {}
    x = GAP
    for name, (layer, box) in pieces.items():
        piece = layer.crop(box)
        atlas.paste(piece, (x, GAP))
        places[name] = {"scene": [box[0], box[1], piece.width, piece.height], "atlas": [x, GAP, piece.width, piece.height]}
        x += piece.width + GAP
    y = row_h
    for name, c in critters.items():
        fw, fh = c["frames"][0].size
        for i, frame in enumerate(c["frames"]):
            atlas.paste(frame, (GAP + (i % c["cols"]) * (fw + GAP), y + (i // c["cols"]) * (fh + GAP)))
        places[name] = {
            "atlas": [GAP, y, fw, fh],
            "frames": len(c["frames"]),
            "cols": c["cols"],
            "feet": c["feet"],
        }
        y += grids[name][1]
    atlas.paste(bow, (left, GAP))
    places["bow"] = {"atlas": [left, GAP, bow.width, bow.height], "pin": list(BOW_PIN), "ring": list(BOW_RING)}
    atlas.save(ASSETS / "parts.png", optimize=True)
    places["size"] = [width, height]
    places["gap"] = GAP
    places["ear_pivot"] = pivot(psd, "ear_pivot")
    places["tail_pivot"] = pivot(psd, "tail_pivot")
    (ASSETS / "parts.json").write_text(json.dumps(places, indent=2), encoding="utf-8")

    # Maps of the whole scene, ear and tail included.
    whole = still.copy()
    whole.alpha_composite(layers["tail"])
    whole.alpha_composite(layers["deer"])
    whole.alpha_composite(layers["ear"])
    im = whole.convert("RGB")

    small = im.resize((w // 4, h // 4), Image.LANCZOS)
    lum = small.convert("L")
    soft = np.asarray(lum.filter(ImageFilter.GaussianBlur(10)), dtype=np.float32)
    crisp = np.asarray(lum.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32)
    r = norm(soft, 8, 99) ** 1.4
    g = norm(crisp, 8, 99.5)
    glow = np.asarray(lum.filter(ImageFilter.GaussianBlur(40)), dtype=np.float32)
    ys = np.linspace(0.0, 1.0, glow.shape[0])[:, None]
    b = norm(glow, 5, 99.8) * (1.0 - 0.5 * ys)
    Image.fromarray((np.stack([r, g, b], axis=-1) * 255).round().astype(np.uint8), "RGB").save(
        ASSETS / "haze.png", optimize=True
    )

    # What stands nearer than the arrow's flight: the buck, from his own
    # layers, and the near trunk left of him, the dark shape around a point
    # inside it, found within a box so it doesn't run into the undergrowth.
    mask = np.zeros((h, w), dtype=np.float32)
    for name in ("deer", "ear", "tail"):
        mask = np.maximum(mask, np.asarray(layers[name])[..., 3] / 255.0)
    full = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32)
    (y0, y1, x0, x1), below, (sy, sx) = (0, 1000, 1150, 1560), 52, (352, 1330)
    labels, _ = ndimage.label(full[y0:y1, x0:x1] < below)
    mask[y0:y1, x0:x1][labels == labels[sy - y0, sx - x0]] = 1.0

    # How far off each spot is, from the hand-made `mask` layer: white is
    # open, distant mist, grey the faint far trunks, black what is near
    # (trunks, plants, the ground in front). The animals show by it.
    # Its grain is smoothed and its greys rounded to a few steps, which
    # keeps mask.png small and loses nothing the animals need.
    depth = on_canvas(psd, find(psd, "mask")).convert("L").filter(ImageFilter.GaussianBlur(4))
    depth = np.round(np.asarray(depth, dtype=np.float32) / 255.0 * 12.0) / 12.0

    rgb = np.stack([mask, depth, np.zeros_like(mask)], axis=-1)
    Image.fromarray((rgb * 255).astype(np.uint8), "RGB").resize((w // 2, h // 2), Image.LANCZOS).save(
        ASSETS / "mask.png", optimize=True
    )

    for name in ("bg.jpg", "parts.png", "haze.png", "mask.png"):
        print(name, (ASSETS / name).stat().st_size, "bytes")
    print("parts.json", json.dumps(places))


def prep_logo(src: Path) -> None:
    logo = Image.open(src).convert("RGBA")
    logo = logo.crop(drawn_box(logo, 6))
    width = 800
    logo = logo.resize((width, round(logo.height * width / logo.width)), Image.LANCZOS)
    logo.save(ASSETS / "logo.png", optimize=True)
    print("logo.png", logo.size, (ASSETS / "logo.png").stat().st_size, "bytes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("scene", type=Path, nargs="?", default=ASSETS / "deer_background.psd")
    ap.add_argument("--logo", type=Path)
    args = ap.parse_args()
    ASSETS.mkdir(exist_ok=True)
    prep_scene(args.scene)
    if args.logo:
        prep_logo(args.logo)
