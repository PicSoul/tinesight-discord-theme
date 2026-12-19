# Tinesight: a Sunbird theme for Discord

![The Tinesight theme's animated background: falling leaves, an arrow flying over the buck into a tree, his breath, and a bow sight settling on him](media/tinesight.gif)

An animated, bowhunting-themed background for Discord, made for the upcoming game **Tinesight**. Dawn in a misty whitetail woods. A buck stands among the trunks while fog drifts and light falls through it.

It runs on [Sunbird](https://sunbird.tools) with its **Shader Background** plugin turned on.

## What moves

**Always**
- Mist drifts between the trunks, light shafts slant through it, and dust sparkles in the light.
- The buck flicks an ear and twitches his tail now and then.
- A flock of big birds sometimes crosses the woods, and small birds occasionally land just past the buck before flying off.
- Every few minutes a faint tom turkey may strut by far in the background, behind the trees.
- A faint Tinesight logo sits over the chat, with morning light sweeping across it.

**When things happen in Discord**
- **You type:** autumn leaves fall.
- **You send a message:** an arrow with a lighted nock flies over the buck's back and thunks into a tree behind him.
- **Someone pings you:** your compound bow swings up into view and its glowing fiber pin settles on the buck's vitals, the edges darkening as if you're at full draw. It lowers again after a few seconds.
- **A DM arrives:** the buck blows steam into the cold air.

## Install

1. In Sunbird, turn on the **Shader Background** plugin.
2. Download [`dist/tinesight.theme.css`](dist/tinesight.theme.css).
3. Open Sunbird's themes folder (Themes tab, *Open themes folder*), drop the file in, and pick **Tinesight**.

The Themes tab has 16 settings: mist, light shafts and their color, dust, leaves, wind, the arrow and nock color, the bow sight, the buck's breath, the dark veil, the logo, the accent color and which part of the scene shows.

To try it without Discord, double-click `preview.bat` to open **Tinesight Studio** in your browser (recent Chrome or Edge, with WebGPU). It runs the theme live over a mock of Discord, with buttons for each Discord event and the wildlife, every setting, window sizes and display scales, slow motion and snapshots, and it reloads by itself whenever the theme is rebuilt.

## Building it yourself

The theme is one file with its pictures embedded. Python 3 with Pillow, NumPy, SciPy and psd-tools builds it:

```
pip install pillow numpy scipy psd-tools
python tools/prep_images.py   # images and part positions, from assets/deer_background.psd and the GIFs
python tools/build.py         # dist/tinesight.theme.css and dist/preview.html
```

`build.py` also copies the theme into Sunbird's themes folder on Windows. Pass `--no-install` to skip that.

[DEVELOPMENT.md](DEVELOPMENT.md) covers how the theme works, testing changes, making stills and clips, and updating the Ultracord store.

| Path | What it is |
|---|---|
| `src/tinesight.theme.css` | The theme source: header, colors and the WGSL background shader |
| `assets/deer_background.psd` | The scene in layers: background, buck, ear, tail, pivots and a depth mask |
| `assets/*.gif` | The flock bird, the turkey and the landing birds |
| `assets/*.png`, `bg.jpg`, `parts.json` | Images generated from those by `prep_images.py` |
| `tools/` | The prep, build and preview scripts |
| `dist/` | The built theme and its preview |

## License

[MIT](LICENSE) © 2026 PicSoul.
