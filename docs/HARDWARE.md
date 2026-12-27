# Hardware

What 5D ZONE needs, which machines it runs on, and what has and hasn't been confirmed.

## Which Next

| Machine | Status |
|---|---|
| **ZX Spectrum Next**, original 1 MB board (KS1, Issue 2) | Should run. The game uses 448 KB of RAM, well inside the 768 KB a 1 MB Next leaves free. Exact board revision unconfirmed. |
| **ZX Spectrum Next**, 2 MB (KS1 upgraded, KS2) | Should run. Exact board revision unconfirmed. |
| **ZX Spectrum Next** with an accelerator | Should run; the accelerator isn't used. |
| **N-Go** and other boards running the Next core | Should run if the core is 2.00.28 or newer. Untested. |
| **ZEsarUX**, machine *TBBlue* | Played and checked. |
| **CSpect** | Expected to work (it loads `.nex` files); not checked. |
| The bundled **browser emulator** (`dist/play.html`) | Every ending is played by the test bot after each build. |
| A 48K, 128K or +3 Spectrum | **No.** The game needs the Next's Layer 2 screen, extra memory, 28 MHz turbo and three AY chips. |

The `.nex` asks for **core 2.00.28** or newer. Any Next that has had a system update in the last few years has that; NextZXOS will say so if it doesn't.

## Putting it on the SD card

1. Download [`dist/5DZONE-SD.zip`](../dist/5DZONE-SD.zip) and unzip it on your computer. Inside is a `5DZONE` folder holding `5DZONE.nex` and a short `README.txt`.
2. With the Next switched off, take out the SD card and put it in your computer.
3. Copy the whole `5DZONE` folder onto the card. The root, or a `games` folder, both work.
4. Eject the card properly, put it back in the Next and switch on.
5. From the NextZXOS menu choose **Browser**, open `5DZONE`, highlight `5DZONE.nex` and press **ENTER**.

It loads in a second or two. There's no saving, so nothing is ever written back to the card.

## What the game uses

| Part of the Next | How the game uses it |
|---|---|
| **Z80N at 28 MHz** | The game switches to 28 MHz at start-up (NextReg `0x07`) and turns off memory contention. All the drawing is done by the CPU. |
| **Layer 2**, 256 × 192, 8 bits per pixel | The whole picture. Two screen buffers are swapped on the 50 Hz interrupt, so there's no tearing. |
| **The Layer 2 palette** (9-bit) | Rewritten every frame to animate the backdrops and mix the two eyes. |
| **MMU paging** (NextRegs `0x50`–`0x57`) | Backdrops, sprites and the crawl font live in 8K pages that are mapped in as they're drawn. |
| **TurboSound**: three AY-3-8912 chips | Nine channels: five for music, three for sound effects (one just for the teleprinter), and one left free. |
| **IM2 interrupts** | 50 Hz: page flip, palette cycling, music and sound effects. |
| **Keyboard** | The Spectrum keyboard, through port `0xFE`. Joysticks aren't read; the cursor keys and Q A O P steer. |

Sprites, the tilemap and the ULA screen are all switched off; everything is Layer 2.

### Memory

| 16K banks | What's there |
|---|---|
| 0, 2 | Code, depth and font tables, sound data, variables, stack (`0x8000`–`0xFFFF`) |
| 6 | The story and all its text (`0x4000`–`0x7FFF`) |
| 16–21 | The two screen buffers |
| 22–24 | The background: the current backdrop plus anything drawn on it that stays put |
| 25–36 | Four stereo backdrops, 48 KB each |
| 37–41 | Pre-scaled 3D sprites, the caption font and the crawl font |

The highest bank used is 41, so it fits in the 48 banks of a 1 MB Next.

## Sound

The music and effects are written for three AY chips at 1.75 MHz. The game turns TurboSound on itself at start-up, so there's nothing to set. Turn the volume up: the teleprinter's ticks are meant to be quiet, under the music.

## Glasses

Any **red/cyan** anaglyph glasses: red over the left eye. Green/magenta and amber/blue glasses won't work. Cheap cardboard ones are fine; plastic ones with darker filters give cleaner 3D. See [troubleshooting](TROUBLESHOOTING.md#the-3d-looks-doubled-or-ghosty) if the picture looks doubled.

## What's confirmed

- The `.nex` file is built by sjasmplus's `SAVENEX` and loads in ZEsarUX and the bundled emulator.
- The game has been played in ZEsarUX in TBBlue mode, and every route has been played to its ending in the bundled emulator.
- **The maintainer confirmed 1.1a runs on a physical Next.** To help compare configurations, please [say how it went](https://github.com/waywardtech/5D-Zone-ZX-Spectrum/issues), including your board, core version and whether the sound and 3D worked.
