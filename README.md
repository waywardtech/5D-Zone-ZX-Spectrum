# 5D ZONE

A red/cyan 3D story for the **ZX Spectrum Next**, made for Ian.

Put on a pair of red/cyan glasses (red over your **left** eye) and stare into the spiral. Objects fly out of
it on a 3D carousel, you seize one, and it takes you into a "season": a town where everyone is only allowed two
colours, a train that has been delayed for thirty-seven years, or a disturbance in the fundamentals of science
(E = mc², mc³, or MC Hammer). Season Four has a key that swoops in and out of the screen: catch it, fit it in
the lock, turn it, and step through. How fast you catch it decides which door opens.

There are **13 endings** to find. Each one gets its own closing narration.

## Play it

| Where | What to use |
|---|---|
| Spectrum Next (real hardware) | [`dist/5DZONE-SD.zip`](dist/5DZONE-SD.zip): unzip, copy the `5DZONE` folder to the SD card, then in NextZXOS choose **Browser**, open the folder and press ENTER on `5DZONE.nex` |
| A browser | [`dist/play.html`](dist/play.html): one self-contained page with a small built-in Next emulator; download it and double-click |
| ZEsarUX or CSpect | load [`dist/5DZONE.nex`](dist/5DZONE.nex) |

### Controls

| Key | Does |
|---|---|
| SPACE (or ENTER, 0) | turn the page, seize the thing at the front of the carousel, catch the key |
| 1 2 3 | make a choice |
| Q A O P, or the cursor keys | steer the ring in the key game |
| hold P / RIGHT | turn the key in the lock |

## How the 3D works

The game uses the standard anaglyph tricks from 3D comics and old demo-scene work, adapted to the Next:

- **Every pixel byte holds both eyes.** Layer 2 is 8 bits per pixel. The high nibble is the left (red) eye
  and the low nibble the right (cyan) eye, and the 256-entry palette maps each pair to the right mix of red and
  cyan. Where both eyes agree you see white or grey; where they differ you see the red/cyan fringe that your
  brain turns into depth. Drawing a sprite for one eye is a masked merge (`xor (hl) : and mask : xor (hl)`), so
  the two eyes never disturb each other.
- **It never stands still.** Nibbles 0 to 10 are animation phases. The backdrops (vortex, tunnel, chequered floor,
  galaxy) are drawn once with depth baked into each eye's image, and the interrupt rotates the palette every
  frame, so the spirals spin at 50 fps without redrawing a pixel.
- **Positive and negative parallax.** The screen plane is at depth 70. Backdrops sit behind it, the text bars
  sit on it, and objects fly out in front of it, up to 14 pixels of crossed disparity, like a pop-out panel in a
  3D comic.
- **A floating stereo window.** A thin strip is masked off the left edge of the left-eye image and the right edge
  of the right-eye image, which floats the picture's frame slightly in front of the screen, and the backdrops
  dither away toward the edges. Things that pop out are never "cut off" by a frame that looks further away, the
  classic cause of eye strain.
- **Pre-scaled stereo sprites.** Each prop (eye, clock, E = mc², key, ring, letters) is rendered at 16 sizes
  with shading baked in, then span-encoded. Size and disparity both come from one depth table, so moving an object
  in z is a single number.
- **Grey, not colour.** The image is three-colour (red, cyan and their mix), which the brain reads as greyscale
  depth. It also compresses very well: the whole game is 328 KB as a .nex and 56 KB gzipped.

Sound is three AY chips (TurboSound) at 1.75 MHz: an original theme (a drifting tritone ostinato and a wobbly
"theremin" lead) and a clockwork tune for the key game, with software envelopes, vibrato and slides.

All the words and music are original, written in the style of the classic anthology TV shows ("Picture, if
you will..."). No original scripts or theme music are used.

## Building

Needs Python 3 with `numpy` and `pillow`, and [sjasmplus](https://github.com/z00m128/sjasmplus) (1.20 or newer).

```sh
./build.sh                       # or: SJASMPLUS=/path/to/sjasmplus ./build.sh
node web/test/playall.js         # a bot plays every route and checks all 13 endings
```

| Path | What it is |
|---|---|
| `tools/gen_assets.py` | draws the stereo backdrops, sprites, depth tables and font |
| `tools/story.py` | the whole script: narration, choices and endings, compiled to bytecode |
| `tools/music.py` | the theme, the key-game tune and sound effects |
| `tools/package.py` | builds `dist/`: the .nex, the SD card zip and the web player |
| `src/` | the Z80N engine: story VM, double-buffered Layer 2, sprites, text, key game, IM2 music player |
| `web/z80.js`, `web/next.js` | a small Z80 + Spectrum Next emulator (only what this game needs) |
| `web/play.html` | the player page template |
| `web/test/` | headless runner and the play-every-ending bot |

The game has been tested in ZEsarUX (TBBlue) and in the bundled emulator. It hasn't yet been run on real Next
hardware, so if something looks wrong on a real Next, please report it.
