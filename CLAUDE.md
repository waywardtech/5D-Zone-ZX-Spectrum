# 5D ZONE — notes for Claude Code

A red/cyan 3D anthology story for the ZX Spectrum Next: a Z80N engine (`src/`) plus content generated
by Python (`tools/`), a small Next emulator for the browser and tests (`web/`), and box art (`art/`).
Read `README.md` first, and `docs/ARCHITECTURE.md` before touching the engine.

## Commands

- `./build.sh` — generate assets, story and music, assemble, package `dist/`. Set `SJASMPLUS=` if
  sjasmplus isn't on the PATH. Needs python3 with numpy and pillow.
- `node web/test/playall.js` — a bot plays every route; must print `ALL 13 ENDINGS REACHED`. Run it
  after any engine or story change. Pass a directory to save a screenshot at each step.
- `node web/test/flat.js` — checks the G key turns the 3D off and on.
- `node tools/screenshots.js` — recaptures `docs/img/*.png` from the real game. **Look at them**
  after anything visual changes, and rerun it so the README stays truthful.
- `python3 art/scene.py && node art/render.js` — box art, poster and `docs/img/hero.jpg`. Run
  after `tools/screenshots.js`, since the art includes the game screens.

## Rules of the road

- **All words and music stay original.** Pastiche of the classic anthology shows is fine; real
  scripts, theme music, show names and characters are not. The project is public.
- **All text is centred.** Teleprinter text builds upward from the bottom; titles, choices and
  labels are comic captions (`tx_rec` records), never the 8x8 font.
- The pixel byte is `(left << 4) | right`. Nibbles 0–10 are palette-animated; 11–15 are fixed
  (black, overlay black, dim, mid, bright). Draw into one eye with a nibble mask only.
- One depth number `z` (0 near, 70 screen, 255 far) drives size and both eyes' offsets via
  `size_tab`/`dl_tab`/`dr_tab`. Don't hand-place eye offsets.
- Static overlays go into `PG_BG` (`spr_static`/`tx_static`) then `sync_rect`; moving things go
  through the dirty list (`MAXDIRTY` 250).
- The story must fit one 16K bank (`story_end <= 0x8000`) and code below `0xF800`; the build
  asserts both.
- The Next's TurboSound gives 9 channels: 0–4 music, 5 effects, 6 teleprinter, 7 effect layer,
  8 spare.
- `dist/` is committed (it's the download). Rebuild before committing a change that affects it.
  `art/*.png` and `art/*.pdf` are not committed.
- The maintainer confirmed 1.1a on a physical Next and in an emulator. Board revision and core version remain unspecified.
