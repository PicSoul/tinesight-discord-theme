# Developing the Tinesight theme

This guide is for anyone changing the theme: what Sunbird themes can do, how this one is built, how to check changes, and how to ship updates to the Ultracord store. It records what was learned while making the theme, including the things that went wrong, so later work doesn't have to rediscover them.

- [Sunbird themes: what we know](#sunbird-themes-what-we-know)
- [Project layout](#project-layout)
- [The pipeline](#the-pipeline)
- [How the shader is put together](#how-the-shader-is-put-together)
- [Tinesight Studio (the preview)](#tinesight-studio-the-preview)
- [Testing changes](#testing-changes)
- [Making stills and clips](#making-stills-and-clips)
- [Discord colors](#discord-colors)
- [The Ultracord store](#the-ultracord-store)
- [Gotchas](#gotchas)

## Sunbird themes: what we know

[Sunbird](https://sunbird.tools) is a mod for Discord's new desktop client (Phoenix). A theme is one `.theme.css` file: a `/** … */` header of `@` tags, a `:root` block of color variables, and optionally an `@shader background { … }` block of WGSL that draws an animated background behind Discord's window.

**The shader needs the Shader Background plugin.** With it off, Discord shows a banner, *"Theme shader isn't drawing: shader-background is off"*, and the theme paints its panels opaque instead. Turn it on in Sunbird's Plugins tab.

**Sources.** The shader API is not in Sunbird's public repo (the Shader Background plugin isn't open source). The best reference is Ultracord's [`themes/README.md`](https://github.com/acasamit/ultracord/blob/main/themes/README.md) and their checker, [`tools/theme-check.mjs`](https://github.com/acasamit/ultracord/blob/main/tools/theme-check.mjs). Sunbird's own repo has the `@param` rules (`crates/themes/src/params.rs`), the color aliases (`crates/themes/src/aliases.rs`) and element rules (`docs/element-rules.md`).

### Header tags

| Tag | Notes |
|---|---|
| `@name`, `@description`, `@version`, `@author` | `@author` is your GitHub name for the store. Raise `@version` whenever the file changes. |
| `@tags` | Up to 4 from the store's list (we use `games, nature`). The store adds `animated` and `interactive` itself. |
| `@mode dark` | Shade as a dark theme whatever Discord's mode is. |
| `@image <file>`, `@image <name> <file>` | Pictures for the shader. Read with `sunbird_image(uv)` and `sunbird_image_<name>(uv)`, which return a `vec4f`. At most 8. Each under 1 MB, all under 2 MB. The store wants lowercase `.png` or `.jpg` files beside the theme, and embeds them as `data:` URLs in the file people download; Sunbird reads `data:` URLs directly too. |
| `@param <name> <kind> <default> [min..max] <label>` | At most 16, and they must fit in 256 bytes (a color takes 16). Kinds: `number`, `color`, `switch`, `select a|b|c`. CSS reads them as `var(--param-<name>)`; the shader as `sunbird.param.<name>`: a number or switch as `f32`, a color as `vec3f` (0 to 1), a select as the `u32` index of the picked option. |

### The `sunbird` uniform

The shader's entry point is `@fragment fn main(@builtin(position) pos: vec4f) -> @location(0) vec4f`. It reads `sunbird`:

| Field | Meaning |
|---|---|
| `resolution` | The window's size in pixels |
| `scale` | The display scale: 1 at 100%, 1.5 at 150%. Sizes set in pixels should be multiplied by it. |
| `time` | Seconds since Discord started (the clock restarts with Discord, so "random" schedules repeat each session) |
| `dm`, `mention`, `sent`, `message`, `typing`, `voice_changed` | Seconds since that last happened (large if it never has) |
| `typed`, `began_typing` | Seconds since your last typing notice to Discord, and since you started typing |
| `mouse`, `mouse_down`, `focused`, `in_voice`, `messages`, `date`, `audio` | Listed by the store; not used by this theme |

Shaders are limited to 64 KB of WGSL. The store's docs also mention `@backdrop blur`, `@resolution 50%`, a second `@fragment fn state` with `sunbird_buffer`, and `sunbird_cover(pos.xy)`; this theme uses none of them.

### Colors and element rules

- The broad variables are `--bg-tertiary`, `--bg-secondary`, `--bg-primary`, `--bg-elevated`, `--accent-color`, `--text-normal`, `--text-muted`, `--ui-border-color` and `--radius-scale` (0 to 2.5). This theme makes the backgrounds fully transparent so the shader shows, and relies on its dark veil for readability.
- Any of Discord's own color tokens can be set directly as `--<token>`; those override what the broad variables gave it.
- Element rules (`#sidebar-nav { … }`) style Discord's elements by their internal IDs. `:hover` is the only state, so they can't target "unread" or "selected".
- This theme has a few, added by the store's maintainer in 0.2.1 for every see-through theme. Because the user panel at the bottom left is see-through, `#rail-nav` and `#sidebar-nav` stop above it (bottom padding, `overflow: hidden`) instead of running underneath. Discord's frame line is hidden (`--app-frame-border` transparent) and redrawn faintly with `#app-body::before` and `#rail-nav::after` to end there too. The preview doesn't draw element rules; only Discord does.

## Project layout

| Path | What it is |
|---|---|
| `src/tinesight.theme.css` | The theme source: header, colors and the WGSL shader. Pictures and part positions are `{{PLACEHOLDERS}}` filled in by the build. |
| `assets/deer_background.psd` | The scene, in layers (below) |
| `assets/bird.gif`, `turkey.gif`, `birds.gif` | The flock bird, the strutting turkey, and the small birds that land |
| `assets/bow.png` | The compound bow drawn when you're pinged, seen from behind at full draw, on transparency (cropped from the original art) |
| `assets/bg.jpg`, `haze.png`, `mask.png`, `parts.png`, `parts.json`, `logo.png` | Generated by `tools/prep_images.py`. Committed, because the logo's original lives outside the repo. |
| `tools/prep_images.py` | PSD and GIFs into the theme's pictures |
| `tools/build.py` | The theme, the preview, and the store folder |
| `tools/psd_layers.py` | Lists a PSD's layers, exports layers, finds pivot dots |
| `tools/preview_template.html` | Tinesight Studio, the WebGPU preview page |
| `tools/serve_preview.py` | Serves the studio on localhost (live reload), and saves stills and frames it sends |
| `preview.bat` | Double-click to open the studio |
| `dist/tinesight.theme.css` | The built theme, pictures embedded (1.8 MB) |
| `dist/preview.html` | Tinesight Studio, theme embedded |
| `dist/tinesight.webp`, `tinesight-sight.webp` | Store stills, 960×600 |
| `dist/store/tinesight/` | The theme as the store takes it (git ignores it) |
| `media/tinesight.gif` | The README's clip |

### The PSD's layers

`tools/prep_images.py` reads these by name (case doesn't matter), bottom to top:

| Layer | What it holds |
|---|---|
| `background` | The woods alone, with the buck painted out |
| `mask` | Black and white, by distance: white where open, far mist shows; grey on faint far trunks; black on near trunks, plants and the foreground ground. The animals show by it. |
| `tail` | The buck's tail, which sits behind him |
| `deer` | The buck without his ear or tail |
| `ear` | His near ear |
| `ear_pivot`, `tail_pivot` | A dot each where the ear and tail turn (the dot's center is used) |

Keep every layer at the full 3840×1240 canvas, in place, so they line up.

## The pipeline

```
pip install pillow numpy scipy psd-tools
python tools/prep_images.py     # after changing the PSD or the GIFs
python tools/build.py           # after changing anything
```

`prep_images.py` writes into `assets/`:

- `bg.jpg`: background and deer, without ear or tail (the main `@image`)
- `parts.png` and `parts.json`: the ear, the tail and a patch of the deer that covers the tail's base, then every animal frame as a dark silhouette, and the bow in a column of its own, all packed into one picture. `parts.json` records where each sits in the scene and in the picture, the pivots, and the bow's fiber pin and sight-housing ring (`BOW_PIN` and `BOW_RING` in `prep_images.py`, measured in `bow.png`'s pixels; remeasure them if the bow picture changes).
- `haze.png` (quarter size): R is blurred brightness (how open the air is), G the same barely blurred, B a soft glow from the brightest mist, where the light shafts come from
- `mask.png` (half size): R is what stands in front of the arrow's flight (the buck, from his layers, and the near trunk left of him). G is the PSD's `mask` layer, smoothed and rounded to 12 grey steps to keep the file small.

`build.py`:

1. Fills the source's placeholders. Pictures go in as `data:` URLs. `{{PARTS_CONSTS}}` becomes WGSL constants from `parts.json` (`EAR_SCENE`, `TAIL_ATLAS`, `BIRD_FRAME`, `PARTS_SIZE` and so on). It refuses to build if a placeholder is left.
2. Writes `dist/tinesight.theme.css` and `dist/preview.html`.
3. Writes `dist/store/tinesight/`: the same theme with `@image` lines naming files beside it, the five pictures, and `tinesight.webp`.
4. Copies the theme into Sunbird's themes folder, `%LOCALAPPDATA%\Discord-PhoenixData\sunbird\themes`, over the last build. Until a Discord update in December 2026, `%LOCALAPPDATA%\Discord\phoenix\sunbird\themes` led there too, and the build still falls back to it. If installing fails with *"Sunbird's themes folder isn't there"*, Discord has probably moved it again: find `themes.json` (it names the active theme) and pass the folder holding it with `--themes`. `--no-install` skips installing, and `--author` sets `@author` (PicSoul by default). Sunbird keeps each theme's chosen settings in `themes.json`, so installing over the file doesn't reset them.

Build with `--no-install` while trying things, and install once the preview shows the shader compiles, so a broken build never reaches Discord.

## How the shader is put together

**Coordinates.** Most positions are in scene pixels: the 3840×1240 PSD canvas, `sp = uv * SCENE` in `main`. The scene covers the window without stretching. The `pan` setting picks which part of its width shows when the window is narrower than the scene. `spx` is how many scene pixels one screen pixel spans, for antialiasing. The logo and the black border are placed in window pixels instead.

**Where things are.** These were measured from the art:

| Constant | What |
|---|---|
| `NOSE`, `VITALS` | Where the breath comes from, and where the bow's fiber pin aims |
| `TRUNK_HIT`, `DIR` | Where the arrow sticks (the big trunk past the buck's chest), and the direction it flies |
| `LANDING_SPOT`, `LANDING_HIDE` | Where the small birds land (a bright gap in the mask), and a point on the buck's neck where their whole frame is hidden |
| `TURKEY_GROUND` | The far horizon the turkey walks along |
| `VIEW_INSET` | The message area at 100% scale (left, top, right, bottom in pixels), from a screenshot of Discord at 2577×1368 |

**Draw order in `main`:**

1. The scene, then the tail, the rump patch over its base, and the ear, each turned about its pivot
2. Big birds (hidden by the mask's G under `FLOCK_SHOWS`), then the turkey and landing birds (hidden by mask R and by G under `FAR_SHOWS`, drawn as the fog times `FAR_SHADE`)
3. Mist, light shafts and dust
4. The buck's breath
5. The arrow (hidden by mask R), and the bow with its peep darkening
6. Falling leaves
7. The dark veil, then the logo with its gold sweep
8. What glows (the nock, the bow's fiber pin and level), added after the veil so it stays bright
9. The black border around the message area, scaled by `sunbird.scale`

**Discord events.** `shown(mode, react)` turns a select setting (react / always / off) and how much an event is still showing into one strength. The typing logic for the leaves is copied from the Skyrim theme's snow: it fades in over 5 s of typing, and out after Discord's 10 s typing notice lapses or soon after you send.

**Random events.** `event_age(t, every, chance, spread, seed)` splits time into slots `every` seconds long. In each slot the event happens with probability `chance`, starting somewhere in the slot's first `spread` seconds. An event must finish within `every − spread` seconds. Slot numbers are wrapped to 256 before hashing, because large floats hash badly.

| Event | Slot (s) | Chance | Lasts |
|---|---|---|---|
| Ear flick | 6 | 0.45 | about 1 s |
| Tail twitch | 9 | 0.5 | about 1.5 s |
| Flock | `BIRD_EVERY` 45 | 0.75 | 8 s (`crossing` in `birds`) |
| Turkey | `TURKEY_EVERY` 150 | 0.6 | 100 s, walking 8 s then standing 2.5 s |
| Landing birds | `LANDING_EVERY` 70 | 0.55 | 8 s (80 frames at `LANDING_FPS`) |

**The bow.** When you're pinged, `draw_sight` draws `bow.png` from `parts.png`, `BOW_SCALE` scene pixels per picture pixel, so the sight housing is about as big as a scope's view. It's rotated and moved as one piece about its fiber pin, which sits on `VITALS`. It starts `BOW_DROP` pixels below, tilted by `BOW_TILT`, and comes up over `BOW_UP` seconds, slowing as it arrives, so the top limb and cams sweep past first. Then it sways with the breathing motion, and in *ping* mode it lowers again from 7.6 s. Its colors are dimmed by `BOW_SHADE`. Whatever is green in the picture (the fiber pin and the level) glows in `PIN_GLOW`, with a halo round the pin. The peep darkening centres on the housing's ring and appears once the bow is up.

**The animals.** `critter()` samples one frame from a grid in `parts.png`. The flock's frames face left and are mirrored when flying right; each bird flaps at its own pace and rarely holds the level-wing frame (`BIRD_GLIDE`) to glide. The turkey's frame advances with the distance it has walked, so its feet don't slide. The landing birds slide out from behind the buck's neck during their fly-in frames (until `LANDING_IN`), and back behind it from `LANDING_OUT`, so the edges of their animation never show.

## Tinesight Studio (the preview)

`dist/preview.html` is Tinesight Studio: the theme's real shader running live with WebGPU (recent Chrome or Edge), under a mock of Discord's layout, with controls like the store's theme page and more.

**Opening it:** double-click `preview.bat` in the project folder. It runs `python tools/serve_preview.py --open`, which serves `dist/` on `http://127.0.0.1:8765/preview.html` and opens it in your browser. Close its window to stop it. Served that way, the page **reloads itself whenever the build writes a new `preview.html`** (the *● Live* chip shows this), keeping its settings and view. So with the studio open, every `python tools/build.py` shows up in it within a couple of seconds. Opened straight from disk it should still run, just without live reload; that hasn't been tested.

**What it has:**

- **Discord events:** *You type* (on and off, as Discord repeats its typing notice), *Send message*, *Ping (@mention)* and *DM*. You can also type in the mock message box and press Enter.
- **Wildlife & the buck:** *Flock*, *Turkey*, *Landing*, *Ear flick* and *Tail twitch* start that random event now. The studio wraps the theme's `event_age`: it renames the theme's to `event_age_theme` and adds its own, which reports a forced start (from two studio-only uniforms) for that event's seed (`FORCE` in the page lists them: 17 ear, 23 tail, 31 flock, 71 turkey, 83 landing) and otherwise asks the theme's. This is only in the studio; the theme file is untouched. If those seeds change in the theme, update `FORCE`.
- **View:** *Discord* or *Shader only*; the Discord window's size (1600×900 to 3440×1440) and display scale (100% to 175%). The window is laid out as Discord would be at that size and scale, drawn at full resolution and fitted to the screen, so the black border and panels line up as they do on a real monitor. There's also pause (Space), ¼× to 2× speed, *Full screen* (F) and *Snapshot*, which downloads a full-resolution PNG of the window.
- **Theme settings:** all of them, live. *Reset* restores the defaults, and double-clicking a setting's name resets that one. Settings and view are remembered between visits.
- **Status:** the version, and *Shader compiled OK* or the compile errors with their line in the theme source, shown over the window.

**How it imitates Sunbird.** It builds a prelude for the shader: a `struct Sunbird` with `resolution`, `time`, `dm`, `mention`, `typed`, `began_typing`, `sent`, `scale`, the studio's two uniforms and the settings, laid out by WGSL's alignment rules. Each `@image` gets a `sunbird_image…` function that uses `textureSampleLevel`, so pictures can be read inside branches. **This prelude is our guess, not Sunbird's code.** It matches everything the theme uses, but fields the theme doesn't use aren't there. Element rules (like the lists ending above the user panel) aren't drawn; only Discord applies them.

From the console, `window.tinesight` has:

| Name | What it does |
|---|---|
| `ev` | When each event last happened, in the page's clock: `dm`, `mention`, `typed`, `began`, `sent`. Set these to stage a moment. |
| `forced` | When each random event was last started by a button (`ear`, `tail`, `flock`, `turkey`, `landing`) |
| `values` | The settings, by name (a select is its option's index) |
| `now()`, `setTime(s)` | The clock. Pause first (`document.getElementById('toggle-pause').click()`) to freeze a moment. |
| `scale` | The display scale passed to the shader (set by the *Display scale* menu) |
| `capture(w, h, outW, outH, type, quality, overlay)` | Renders the shader off screen at `w`×`h` as if Discord's window were that size, lays `overlay` over it, scales to `outW`×`outH`, and gives a Blob |
| `uiImage(cssW, cssH, w, h)` | The mock Discord layout as it stands, drawn sharp as a picture `w`×`h` from a page `cssW`×`cssH`, for `capture`'s overlay |

## Testing changes

1. Open the studio (`preview.bat`) and leave it open.
2. Change the theme and run `python tools/build.py --no-install`. The studio reloads itself and says *Shader compiled OK* or shows the errors with their theme line numbers.
3. Try what you changed: the event and wildlife buttons, pause and slow motion, the settings, and other window sizes and scales.
4. Run `python tools/build.py` to install, then check it in Discord.

The wildlife buttons replace the old trick of building a temporary copy where an event always fires. Recreating the shader's hash in JavaScript to predict when events happen doesn't work; float rounding differs.

## Making stills and clips

With `python tools/serve_preview.py` running and the preview open, the page can render frames and send them back to `media/captures/`.

**A store still** (960×600, rendered at 2560×1600 so the border matches a real window):

```js
document.getElementById('toggle-pause').click();
tinesight.setTime(15.2);                      // mid logo sweep (it passes every 14 s)
const n = tinesight.now();
Object.assign(tinesight.ev, { sent: n - 1.2, dm: n - 1.0 });
Object.assign(tinesight.values, { leaves: 1, pan: 0.3 });
const still = await tinesight.capture(2560, 1600, 960, 600, 'image/webp', 0.92);
await fetch('/save/tinesight.webp', { method: 'POST', body: still });
```

**A clip** with the Discord layout (132 frames at 12 fps, 11 s), as in the README GIF:

```js
document.getElementById('toggle-pause').click();
const T = 104, FPS = 12, N = 132, ev = tinesight.ev;   // T % 14 = 6 puts the logo sweep near the end
const box = document.getElementById('type'); box.setAttribute('placeholder', 'Message #general');
const chat = document.querySelector('#mock .chat');
const line = "Fog's lifting, I can see him";
const say = (name, html) => { const m = document.createElement('div'); m.className = 'msg';
  m.innerHTML = `<i></i><div><b>${name}</b><small>Today at 5:49 AM</small><p>${html}</p></div>`; chat.append(m); };
Object.assign(ev, { began: T - 5, typed: T, sent: T + 2, dm: T + 4.5, mention: T + 6 });
let key, ui, sent = false, pinged = false;
for (let i = 0; i < N; i++) {
  const s = i / FPS;
  box.value = s < 2 ? line.slice(0, Math.floor(s / 1.7 * line.length)) : '';
  if (s >= 2 && !sent) { say('you', line); sent = true; }
  if (s >= 6 && !pinged) { say('Doe_Talker', '<span class="mention">@you</span> he\'s broadside, take the shot! 🎯'); pinged = true; }
  const k = box.value + chat.children.length;
  if (k !== key) { ui = await tinesight.uiImage(1280, 720, 1920, 1080); key = k; }
  tinesight.setTime(T + s);
  const frame = await tinesight.capture(1920, 1080, 1920, 1080, 'image/png', 0.9, ui);
  await fetch(`/save/f_${String(i).padStart(3, '0')}.png`, { method: 'POST', body: frame });
}
```

Then encode with ffmpeg. GIFs need one palette made from every frame (`stats_mode=full`). Pillow's quantizer lost the sight's greens.

```
cd media/captures
ffmpeg -framerate 12 -i f_%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -preset slow -tune animation -movflags +faststart tinesight.mp4
ffmpeg -framerate 12 -i f_%03d.png -vf "scale=1280:-1:flags=lanczos,palettegen=max_colors=256:stats_mode=full" pal.png
ffmpeg -framerate 12 -i f_%03d.png -i pal.png -lavfi "scale=1280:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=4" -loop 0 tinesight.gif
```

The 1280-wide GIF is about 9.5 MB, just under Discord's 10 MB upload limit. The 1080p MP4 is about 1 MB and looks better.

## Discord colors

- **Unread channels and the selected channel** both use `--interactive-text-active`. This theme sets it to the accent orange. Discord has no separate text color for the selected channel, so the selected one is told apart by its background instead (`--channel-item-background-selected` and `--interactive-background-selected`).
- **`--redesign-channel-name-text` doesn't color channel names**, despite its name.
- **Read channels** use `channels-default`, which comes from `--text-muted`.
- **Finding token names:** search the strings in `%LOCALAPPDATA%\Discord\phoenix-*\Discord.exe`. To tell which token draws something, sample its color in a screenshot and compare it with what Sunbird derives (for example, the "strong" text tokens are `--text-normal` made 6% lighter).

## The Ultracord store

The theme is live on [ultracord.dev](https://ultracord.dev). It was added by [acasamit/ultracord#53](https://github.com/acasamit/ultracord/pull/53), merged on 2026-12-16 at version 0.2.0. The store has since served 0.2.1, from the maintainer's fix for see-through themes. Version 0.3.0 (the bow) was sent as [acasamit/ultracord#57](https://github.com/acasamit/ultracord/pull/57), titled "Update Tinesight Theme" (updates are named after the theme too). Store themes are published under GPL-3.0-or-later; this repo is MIT.

**The rules live in the store's [`themes/README.md`](https://github.com/acasamit/ultracord/blob/main/themes/README.md)**, enforced by [`tools/theme-check.mjs`](https://github.com/acasamit/ultracord/blob/main/tools/theme-check.mjs). They change: reread the README before each update, and now and then otherwise, to keep the theme in line with how themes should be made. Their commit history for those two files shows what changed (`gh api "repos/acasamit/ultracord/commits?path=themes/README.md"`). Last checked against them on 2026-12-16.

**Store rules worth knowing** (as of that check):

- Files go in `themes/<name>/<name>.theme.css`: lowercase words joined by dashes.
- Pictures are separate `.png` or `.jpg` files beside the theme, each under 1 MB and all under 2 MB.
- A `<name>.webp` still (960×600, under 300 KB) shows on phones, which can't run shaders.
- Text must contrast with its background at 4.5:1 (3:1 for secondary text) in each mode.
- Raise `@version` for every change. Changing `@tags` alone doesn't need it.
- Commits are named after the theme: "Add Tinesight Theme".

**The upload page takes the store version of the theme, not the built one.** [ultracord.dev/upload.html](https://ultracord.dev/upload.html) refuses files over 100 KB and takes only the theme file, never its pictures. `dist/tinesight.theme.css`, with its pictures built in, is 1.8 MB and is refused ("too big for a theme"). `dist/store/tinesight/tinesight.theme.css` is about 39 KB and works. So for an update that changes only the theme file, the upload page is the easy way. A new theme, or an update that changes a picture or the still, needs a pull request with the whole `dist/store/tinesight/` folder.

**Running the store's checks locally** (Node 22 or newer, nothing to install):

```
git clone --depth 1 https://github.com/acasamit/ultracord.git
cp -r dist/store/tinesight ultracord/themes/
cd ultracord && node tools/check.mjs
```

It passes with four warnings that are fine: three tokens Sunbird doesn't write itself (`--app-frame-background` and the two selected-channel backgrounds), and a note that the panels are see-through.

**Updating the store.** The site doesn't follow this repo: it changes only when the store's repo does, so every update is a pull request to acasamit/ultracord.

1. Bring in any changes the maintainer made to the store's copy (below), and reread the rules.
2. Make the change in `src/` and raise `@version` above the store's current version. Run `python tools/build.py` and try it in Discord.
3. If the look changed, remake `dist/tinesight.webp` (see [Making stills and clips](#making-stills-and-clips)).
4. Run the store's checks.
5. Send it:
   - **Only the theme file changed:** on the upload page, pick `dist/store/tinesight/tinesight.theme.css`. It should say *"Ready: an update of Tinesight, from <old> to <new>"*. *Open your theme on GitHub* opens the store's copy for editing: replace its contents with the new file and propose the change, which opens the pull request.
   - **A picture or the still changed:** in the fork (PicSoul/ultracord), branch from the store's latest `main`, replace `themes/tinesight/` with `dist/store/tinesight/`, commit, push and open a pull request.
   - Either way, fill in their checklist, including the Sunbird version you tested on.
6. Once it's merged, the site shows the new version a few minutes later. Its Download buttons serve each version from a GitHub release. Whether Sunbird updates copies people already installed isn't documented, so assume they keep theirs until they download again.
7. Pushing to this repo is separate. It doesn't affect the store, but keeps the source in step.

**Maintainers may edit what you send, and change store themes later.** When merging, acasamit made the black border scale with `sunbird.scale`. Afterwards, a store-wide fix for see-through themes raised it to 0.2.1 with the element rules above. Both are in `src/` now. Before an update, check the store's history for the theme (`gh api "repos/acasamit/ultracord/commits?path=themes/tinesight"`) and compare the store's live `themes/tinesight/tinesight.theme.css` with `dist/store/tinesight/tinesight.theme.css`. Bring any of their changes into `src/` first, or the update will undo them. Your next version must also be higher than the store's.

## Gotchas

- **WGSL reserved words:** `pass`, `target`, `filter`, `from`, `mod`, `type`, `self`, `use`, `with`, `where` and many others can't be variable names. Shadowing a built-in like `round` or `length` compiles but is best avoided. The preview catches these.
- **Uniformity:** the theme samples pictures inside branches. That needs `textureSampleLevel`, which Sunbird evidently uses. Derivatives like `fwidth` must be taken at the top of `main`, before any branch.
- **Windows filenames ignore case.** Renaming `Tinesight.theme.css` to `tinesight.theme.css` needed `git mv`. The copy in Sunbird's folder keeps its old capital T, because Windows keeps a file's name when it is overwritten, and Sunbird's `themes.json` names it that way, so leave it.
- **Python's `open(path, "w", newline=…)`** empties the file before checking its arguments. A bad `newline` value once wiped `tools/prep_images.py`; it was rewritten from history.
- **The mask layer's grain** made `mask.png` 650 KB until it was blurred and rounded to grey steps (now about 300 KB).
- **Image budget:** the five pictures total about 1.5 MB of the store's 2 MB (`parts.png` grew to about 360 KB with the bow). A new picture probably means shrinking another, or packing it into `parts.png`.
- **The settings are full:** 16 is the most. A new one means retiring one; "Mist drift" was retired for "Logo watermark", and its value lives on as `MIST_DRIFT`.
- **Rendering stills:** the border is set in window pixels, so render at Discord-like sizes (2560×1600, 1920×1080) and scale down; a small render is mostly border.
