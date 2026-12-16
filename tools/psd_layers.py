"""Read a layered Photoshop file for the theme.

  python tools/psd_layers.py art/deer.psd
      lists every layer (groups too) with its size, position and whether it
      is visible

  python tools/psd_layers.py art/deer.psd --export ear tail clean --out assets/layers
      saves each named layer as a PNG on the full canvas, in place, so it
      lines up with the background

  python tools/psd_layers.py art/deer.psd --pivot ear_pivot
      prints the center of what a layer draws (a pivot dot), in canvas pixels

Layer names are matched without regard to case. A name that is used more than
once is reported rather than guessed at.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from psd_tools import PSDImage


def walk(layers, depth=0):
    for layer in layers:
        yield layer, depth
        if layer.is_group():
            yield from walk(layer, depth + 1)


def find(psd, name):
    hits = [layer for layer, _ in walk(psd) if layer.name.strip().lower() == name.lower()]
    if not hits:
        sys.exit(f"no layer named {name!r}")
    if len(hits) > 1:
        sys.exit(f"{len(hits)} layers are named {name!r}; rename them apart")
    return hits[0]


def on_canvas(psd, layer):
    """The layer's pixels as RGBA on a transparent canvas the PSD's size."""
    canvas = Image.new("RGBA", psd.size, (0, 0, 0, 0))
    pixels = layer.composite(force=True)
    if pixels is None:
        return canvas
    canvas.alpha_composite(pixels.convert("RGBA"), dest=(max(layer.left, 0), max(layer.top, 0)))
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("psd", type=Path)
    ap.add_argument("--export", nargs="*", default=[], help="layer names to save as PNGs")
    ap.add_argument("--out", type=Path, default=Path("assets/layers"))
    ap.add_argument("--pivot", nargs="*", default=[], help="layer names to find the center of")
    args = ap.parse_args()

    psd = PSDImage.open(args.psd)
    print(f"{args.psd.name}: {psd.width}x{psd.height}, color mode {psd.color_mode}")

    if not args.export and not args.pivot:
        for layer, depth in walk(psd):
            kind = "group" if layer.is_group() else layer.kind
            seen = "" if layer.visible else "  (hidden)"
            print(f"{'  ' * depth}- {layer.name!r} [{kind}] {layer.width}x{layer.height} at ({layer.left}, {layer.top}){seen}")

    for name in args.export:
        args.out.mkdir(parents=True, exist_ok=True)
        image = on_canvas(psd, find(psd, name))
        path = args.out / f"{name.lower()}.png"
        image.save(path, optimize=True)
        print(f"saved {path}")

    for name in args.pivot:
        alpha = np.asarray(on_canvas(psd, find(psd, name)))[..., 3].astype(np.float64)
        if alpha.sum() == 0:
            sys.exit(f"layer {name!r} draws nothing")
        ys, xs = np.indices(alpha.shape)
        cx = (xs * alpha).sum() / alpha.sum()
        cy = (ys * alpha).sum() / alpha.sum()
        print(f"{name}: pivot at ({cx:.1f}, {cy:.1f})")


if __name__ == "__main__":
    main()
