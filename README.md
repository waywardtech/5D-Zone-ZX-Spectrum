<div align="center">

<img src="docs/img/hero.jpg" alt="A red and cyan 3D comic banner. On the left a black-and-white spiral tunnel with speed lines, with an inked eye, an alarm clock, a chrome E equals MC squared and a key flying out of it, each with red and cyan fringes. On the right the chrome italic title 5D ZONE, the yellow script tagline Thirteen stories. One more dimension, three framed game screens (the title, the carousel and the door), a Spectrum rainbow stripe, the words For ZX Spectrum Next, and the A·G·G Another Gomes Great! badge." width="100%">

# 5D ZONE

### Put on the red/cyan glasses, stare into the spiral, and find out what's on the other side of the door.

![Version](https://img.shields.io/badge/version-1.1.0--alpha.2-informational)
![Status](https://img.shields.io/badge/status-Next%20tested-brightgreen)
![Hardware](https://img.shields.io/badge/hardware-ZX%20Spectrum%20Next-E8262F)
![3D](https://img.shields.io/badge/3D-red%2Fcyan%20anaglyph-1FB4E0)
![Price](https://img.shields.io/badge/price-free-brightgreen)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**[What it is](#-what-it-is)** · **[A play-through](#-a-play-through-in-pictures)** · **[Put it on your Next](#-put-it-on-your-next)** · **[Play in a browser](#-play-it-in-a-browser)** · **[Box art](#-box-art)** · **[Docs](#-documentation)** · **[How it works](#-how-it-works)**

</div>

<sub>Every picture on this page is made by the project's own code. The game screens are captured from the real game running in the project's own Spectrum Next emulator (<a href="tools/screenshots.js"><code>tools/screenshots.js</code></a>), and the banner and box art are rendered by <a href="art/render.js"><code>art/render.js</code></a>. They are anaglyphs, so they look best through red/cyan glasses, red over your left eye.</sub>

---

Picture, if you will, a small black computer. It was wished into being by thousands of strangers, each of whom paid for a machine they had never seen. Tonight it sits on a desk somewhere in the United Kingdom, humming at twenty-eight megahertz, waiting for somebody to stare into its spiral.

**5D ZONE** is a short, strange anthology story for the **ZX Spectrum Next**, drawn entirely in **red/cyan 3D**. Objects fly out of a turning spiral on a 3D carousel. Seize one and it takes you into a season: a town where everyone is only allowed two colours, a train that has been delayed for thirty-seven years, or a disturbance in the fundamentals of science where you decide what energy equals (E = mc², mc³, or MC Hammer). Season Four sends a key swooping in and out of the screen: catch it, steer it into the lock, turn it and step through. How fast you catch it decides which door opens.

There are **13 endings**, each with its own closing narration, and the game keeps count of the ones you've found. It was made as a gift for Ian. It's free, and the words and music are all original.

## 🌀 What it is

A ten-minute story you play again and again, in the spirit of the classic late-night anthology shows: an opening narration, a choice or two, a twist, and a closing line that puts it all in its place. "Picture, if you will." "Submitted for your approval." Then the spiral takes you somewhere else.

The point is the 3D. The Next has a 256-colour bitmap screen and a 28 MHz Z80, which is enough to do what the best 3D comics do with a pair of cardboard glasses: things pop out of the page toward you, words float in front of the picture, and nothing ever quite stands still.

## ✨ What it does

| | |
|---|---|
| 🌀 **Always moving** | The spirals, tunnels, chequered floors and galaxies turn every frame at 50 fps. They're drawn once and animated by rotating the palette, so the Z80 is free for everything in front of them. |
| 👓 **Real pop-out 3D** | Objects travel from far behind the screen to well in front of it. A floating stereo window keeps their edges comfortable, the way 3D comics do it. |
| 🎠 **A 3D carousel** | The eye, the clock and E = mc² circle out of the spiral. Each one sounds different as it swings past the front. Seize it with SPACE. |
| ⭐ **An opening crawl** | The narration rolls away from you into the spiral, in perspective, like the start of a space opera. Hold SPACE to hurry it along. |
| 📠 **A teleprinter** | Longer narration types itself out from the bottom of the screen, centred, a little faster than reading pace, with a soft daisy-wheel tick for each letter and a bell at the end of each paragraph. |
| 💬 **Comic captions** | Every title, choice and label is big outlined comic lettering ("Season One: The Eye"), floating in 3D over the moving picture. Titles stamp down onto the screen. |
| 🗝️ **The key game** | Steer a ring in 3D, catch the key as it swoops past (it glows when it's close), fit it in the lock, hold RIGHT to turn it. Faster catches open better doors. |
| 📖 **13 endings** | Four seasons, branching choices, a counter of the stories you've found, and "THE END" flying out of the spiral every time. |
| 🎵 **Three sound chips** | An original theme with a wobbly theremin lead, a clockwork tune for the key game, and 35 sound effects, on the Next's three AY chips. |
| 💾 **Small** | The whole game is one 448 KB `.nex` file, and fits on every Next, 1 MB or 2 MB. Zipped, it's 87 KB. |

## 🧭 A play-through in pictures

<table>
<tr>
<td width="33%"><img src="docs/img/title.png" alt="The title screen. A black, white and grey spiral with red and cyan fringes fills the screen. The comic letters 5 D Z O N E bob in a wave across the top in 3D, with For Ian beneath them, and Red over your left eye and Press SPACE to enter at the bottom."></td>
<td width="33%"><img src="docs/img/crawl.png" alt="The opening crawl over the spiral. Lines of white text shrink as they recede up the screen into the centre of the spiral: You think you have loaded a game. In a moment you will discover that the game has loaded you. The hint Hold SPACE to speed up sits at the top."></td>
<td width="33%"><img src="docs/img/carousel_emc2.png" alt="The carousel. A small eye and a small clock circle the spiral far away while E equals MC squared flies out toward the viewer, its red and cyan images widely separated. The caption E = MC squared sits at the bottom and Seize one: press SPACE at the top."></td>
</tr>
<tr>
<td><sub><b>1. Glasses on.</b> Red over your left eye. The title letters wave in and out of the screen.</sub></td>
<td><sub><b>2. The opening crawl</b> rolls away into the spiral. Hold SPACE to hurry it.</sub></td>
<td><sub><b>3. The carousel.</b> The eye, the clock and E = mc² fly out at you in turn. Press SPACE to seize whichever is at the front.</sub></td>
</tr>
<tr>
<td><img src="docs/img/titlecard.png" alt="A title card over a red and cyan chequered floor that runs away to the horizon: Season One, The Eye, in large outlined comic capitals floating in front of the screen."></td>
<td><img src="docs/img/teletype.png" alt="The teleprinter over the spiral: centred lines of typewriter text at the bottom of the screen reading The spiral is turning. Something is coming through. Choose carefully: you only get one dimension at a time. A small arrow at the end says there is more."></td>
<td><img src="docs/img/choice.png" alt="A choice over the chequered floor. At the top, Press 1, 2 or 3, then three comic-lettered options: 1 Give up the red, 2 Give up the cyan, 3 Refuse. Keep all three. Below, typewriter text: The Mayor of Greyfield is waiting at the town hall. The law is clear: one of your colours has to go."></td>
</tr>
<tr>
<td><sub><b>4. A season begins.</b> Every title stamps down in big comic lettering.</sub></td>
<td><sub><b>5. The teleprinter</b> types the story up from the bottom, with a tick for every letter.</sub></td>
<td><sub><b>6. Choose.</b> Press 1, 2 or 3. Each number has its own sound.</sub></td>
</tr>
<tr>
<td><img src="docs/img/physics.png" alt="The physics choice over a bright spiral: Press 1, 2 or 3, then 1 E = MC squared, 2 E = MC cubed, 3 E = MC Hammer, with the prompt Choose your physics typed below."></td>
<td><img src="docs/img/keygame.png" alt="The key game. A grey time bar runs across the top under Catch the key: SPACE. A small key swoops around the spiral in the distance, and a red and cyan ring near the bottom of the screen is the player's hand."></td>
<td><img src="docs/img/lock.png" alt="The lock. A tall panelled door stands in the spiral, framed in white, with a keyhole plate on the right. The key, held in front of the door, is being steered toward the keyhole. The caption reads Steer it into the lock: SPACE."></td>
</tr>
<tr>
<td><sub><b>7. Choose your physics.</b> One of these is correct. One of them is a man in very large trousers.</sub></td>
<td><sub><b>8. Catch the key.</b> It glows when it's as close to you as your ring. The quicker the catch, the better the door.</sub></td>
<td><sub><b>9. Fit it,</b> then hold RIGHT to turn it, and step through.</sub></td>
</tr>
<tr>
<td colspan="3" align="center"><img src="docs/img/ending.png" width="50%" alt="An ending over the chequered floor. The letters THE END fly out of a small spiral in 3D. Below: Your story: The Flat Earth. Stories found: 1 of 13. Press SPACE to play again."></td>
</tr>
<tr>
<td colspan="3" align="center"><sub><b>10. The end.</b> Every ending has a closing narration and a name, and the game counts how many of the 13 you've found.</sub></td>
</tr>
</table>

All 13 endings, and how to reach each one, are in the [playing guide](docs/PLAYING.md), behind a spoiler fold.

## 🚀 Put it on your Next

You need a **ZX Spectrum Next** (any model: the original 1 MB board, 2 MB, or an accelerated Next), its SD card, and a pair of **red/cyan 3D glasses**.

1. Download [**`dist/5DZONE-SD.zip`**](dist/5DZONE-SD.zip) (87 KB) and unzip it.
2. Copy the **`5DZONE`** folder onto the Next's SD card. Anywhere is fine; a `games` folder is tidy.
3. Put the card back, switch on, choose **Browser** from the NextZXOS menu, go into `5DZONE` and press **ENTER** on `5DZONE.nex`.
4. Glasses on, **red over your left eye**, and turn the sound up.

The `.nex` on its own is at [`dist/5DZONE.nex`](dist/5DZONE.nex) if you'd rather copy just that. It also loads in the [ZEsarUX](https://github.com/chernandezba/zesarux) and [CSpect](https://mdf200.itch.io/cspect) emulators. Something not working? See [troubleshooting](docs/TROUBLESHOOTING.md).

### Controls

| Key | Does |
|---|---|
| **SPACE** (or ENTER, or 0) | Turn the page, hurry the teleprinter, seize the thing at the front of the carousel, catch the key |
| hold **SPACE** | Speed up the opening crawls |
| **1 2 3** | Make a choice |
| **Q A O P** or the **cursor keys** | Steer the ring in the key game |
| hold **P** or **RIGHT** | Turn the key in the lock |
| **G** | Turn the 3D off (plain grey, no glasses) or back on |

## 🌐 Play it in a browser

[`dist/play.html`](dist/play.html) is the whole game in one 162 KB page, with a small Spectrum Next emulator built in. Download it, double-click it, and click the screen to start with sound. It works offline, and has on-screen buttons for touch screens. No glasses to hand? Press **G** to see the left eye's picture in plain grey.

The emulator isn't a lookalike: it runs the same `5DZONE.nex` you'd put on the SD card, on an emulated Z80, Layer 2 screen and three AY chips. It only emulates the parts of the Next this game uses, so it won't run other Next software.

[Download 1.1.0-alpha.2 for the Next or browser](https://github.com/waywardtech/5D-Zone-ZX-Spectrum/releases/tag/v1.1.0-alpha.2) · [Verify the downloads](docs/RELEASE.md)

## 📏 What's been tested, and what hasn't

- **Every ending is reached by a bot.** [`web/test/playall.js`](web/test/playall.js) plays every route through the story in the bundled emulator and checks that all 13 endings are found. It runs after every build.
- **It has been played in ZEsarUX**, an established Next emulator, in TBBlue mode. The first version was played there from the title through the carousel, Season One to an ending, Season Two and the key game; this version's title, crawl and teleprinter were checked there too.
- **1.1a has been played successfully on a physical ZX Spectrum Next and in an emulator.** The **G** key added in 1.1.0-alpha.2 has only been tested in the emulator. If something looks or sounds wrong on a real machine, please [open an issue](https://github.com/waywardtech/5D-Zone-ZX-Spectrum/issues).
- **The music and sound effects have been checked by recording them** (the right chips, channels, notes and timing), but not yet by a person listening on real AY chips.
- **Anaglyph 3D works best on a bright, sharp screen.** Some glasses leak a little of one colour into the other eye; the game draws in greys rather than colours to keep that ghosting low.

## 🎨 Box art

What's a Spectrum game without a cassette inlay? Both pieces are made in the house style of the Another Gomes Great! label, rendered from HTML by [`art/render.js`](art/render.js), with the comic-book 3D scene drawn by [`art/scene.py`](art/scene.py).

<table>
<tr>
<td width="62%"><img src="art/5DZONE-inlay.jpg" alt="A cassette inlay laid flat. Front panel: the 3D spiral scene with the chrome 5D ZONE title, the script tagline Thirteen stories. One more dimension, an IN 3D! starburst, and a bottom bar reading ZX Spectrum Next and 1MB/2MB with the A·G·G badge. Spine: the A·G·G badge top and bottom and a vertical chrome 5D ZONE. Back: four game screens, the tagline Seize the eye. Choose your physics. Catch the key, loading instructions, a torn £7.95 price sticker, and For ZX Spectrum Next."></td>
<td width="38%"><img src="art/5DZONE-poster.jpg" alt="A tall film-style poster. The 3D spiral scene with the eye, clock, E = MC squared and key flying out of it, under a huge chrome 5D ZONE title and a rainbow stripe. A comic caption box quotes the opening narration, an IN 3D! starburst says red over your left eye, four game screens sit in a row, then a film billing block and Now loading on ZX Spectrum Next, Red/cyan 3D, free on GitHub."></td>
</tr>
<tr>
<td><sub><b>Cassette inlay.</b> Front, spine and back flap. 10 × 6.7 in.</sub></td>
<td><sub><b>Poster.</b> 12 × 18 in.</sub></td>
</tr>
</table>

Print-ready PDFs and full-size PNGs come out of `node art/render.js`; see [box art](docs/ARCHITECTURE.md#box-art).

## 📚 Documentation

| | |
|---|---|
| [**Playing guide**](docs/PLAYING.md) | Glasses, controls, the seasons, the key game, and all 13 endings (behind a spoiler) |
| [**Hardware**](docs/HARDWARE.md) | Which Nexts it runs on, the SD card, emulators, what the game needs from the machine |
| [**Troubleshooting**](docs/TROUBLESHOOTING.md) | Won't load, no sound, the 3D looks flat or doubled, the browser version |
| [**Architecture**](docs/ARCHITECTURE.md) | How a 28 MHz Z80 draws for two eyes at once, and how it's built and tested |
| [**Roadmap**](docs/ROADMAP.md) | What's done, what's next, and what's deliberately not planned |
| [**Changelog**](CHANGELOG.md) | What changed in each version |
| [**Contributing**](CONTRIBUTING.md) | How to help, and the one rule about the words and music |

## 🧩 How it works

```mermaid
flowchart LR
    assets["<b>tools/gen_assets.py</b><br/>stereo backdrops · 3D sprites<br/>caption + crawl fonts · depth tables"]
    story["<b>tools/story.py</b><br/>the script<br/>compiled to bytecode"]
    music["<b>tools/music.py</b><br/>theme · key-game tune<br/>sound effects"]
    engine["<b>src/*.asm</b><br/>Z80N engine: story VM,<br/>Layer 2, sprites, text, IM2 sound"]
    assets --> nex
    story --> nex
    music --> nex
    engine --> nex["<b>sjasmplus</b><br/>build/5DZONE.nex"]
    nex --> pkg["<b>tools/package.py</b>"]
    pkg --> sd["<b>dist/5DZONE-SD.zip</b><br/>for the SD card"]
    pkg --> web["<b>dist/play.html</b><br/>game + emulator in one page"]
    emu["<b>web/z80.js · web/next.js</b><br/>Spectrum Next emulator"] --> web
    emu --> tests["<b>web/test/playall.js</b><br/>plays all 13 endings"]
    emu --> shots["<b>tools/screenshots.js</b><br/>the pictures on this page"]
```

The game is two parts. The **engine**, about 4,500 lines of Z80N assembly, knows how to draw stereo backdrops, scale 3D sprites, type text and play music. The **content** (pictures, story and music) is generated by three Python scripts and packed into the `.nex` as data. The story is a small bytecode language, so the script reads like a screenplay and the engine never needs to know what happens in it.

The 3D tricks, briefly:

- **Every pixel byte holds both eyes.** Layer 2 has 8 bits per pixel. The high nibble is the left (red) eye and the low nibble the right (cyan) eye, and the 256-colour palette mixes the pair. Where both eyes agree you see grey; where they differ you see the red and cyan fringe that your brain reads as depth. Drawing into one eye is a masked merge, so the eyes never disturb each other.
- **Motion for free.** Eleven of the sixteen shades are animation phases. The backdrops are drawn once with depth baked into each eye, and the interrupt rotates the palette every frame, so the spirals turn at 50 fps without redrawing a pixel.
- **Out of the screen and behind it.** One depth table gives every object its size and its left and right offsets, from far behind the screen to about 14 pixels of pop-out in front of it. Moving an object in depth is a single number.
- **A floating window.** The left edge of the left eye and the right edge of the right eye are masked off, which floats the picture's frame just in front of the glass, so things that pop out never look cut off by a frame behind them.
- **Grey, not colour.** Everything is red, cyan and their mix, which the brain reads as greyscale depth. That keeps ghosting down, and it compresses well.

The full story is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## 🧑‍💻 Develop

You need Python 3 with `numpy` and `pillow`, [sjasmplus](https://github.com/z00m128/sjasmplus) 1.20 or newer, and Node.js. The screenshots and box art also need [Playwright](https://playwright.dev) with Chromium.

```bash
./build.sh                                  # assets, story, music, assemble, package -> dist/
SJASMPLUS=/path/to/sjasmplus ./build.sh     # if sjasmplus isn't on your PATH
node web/test/playall.js                    # a bot plays every route: ALL 13 ENDINGS REACHED
node tools/screenshots.js                   # recapture docs/img/*.png from the real game
python3 art/scene.py && node art/render.js  # box art, poster and the README banner
```

```
src/                 Z80N engine: main, story VM, scenes, text and captions, sprites, key game, IM2 sound
tools/gen_assets.py  stereo backdrops, 3D sprites, caption and crawl fonts, depth and crawl tables
tools/story.py       the whole script, compiled to story bytecode
tools/music.py       the theme, the key-game tune and every sound effect
tools/package.py     dist/: the .nex, the SD card zip, the one-page web player
tools/screenshots.js the game screens in docs/img
tools/fonts/         Bangers (captions) and Inter (crawl), both SIL OFL
web/                 a small Z80 + Spectrum Next emulator, the player page, headless tests
art/                 box art: the 3D comic scene, inlay, poster, README banner
dist/                built files, committed so they can be downloaded straight from GitHub
docs/                guides, architecture, pictures
```

## 🔭 What's next

- Compare results across Next board revisions and core versions
- Listen to it on real AY chips and rebalance the mix
- More stories: a Season Three, and a season for each object on the carousel
- A green/magenta mode for the other common kind of 3D glasses

The whole list is in the [roadmap](docs/ROADMAP.md).

## 🤝 Contributing

The most useful thing you can do is play it on a real Next and say what happened: whether it loaded, what it sounded like, and whether the 3D worked with your glasses. Ideas for new stories are welcome too. See [CONTRIBUTING.md](CONTRIBUTING.md).

## 📜 License & credits

[MIT](LICENSE) © 2026 Daniel Teixeira-Gomes. The story, narration, music and pictures are original. They're written in the style of the classic anthology TV shows, borrowing a couple of their famous turns of phrase, but no scripts, theme music or names from any show are used.

The game uses the [Bangers](https://github.com/googlefonts/bangers) font for its captions and [Inter](https://github.com/rsms/inter) for the crawl, both under the [SIL Open Font License](tools/fonts/Bangers-OFL.txt), and Daniel Hepper's public-domain [font8x8](https://github.com/dhepper/font8x8) for the teleprinter. The box art also uses [Exo 2](https://github.com/googlefonts/Exo-2.0) and [Kaushan Script](https://github.com/google/fonts/tree/main/ofl/kaushanscript), under the same licence (see [`art/fonts`](art/fonts)). The build uses [sjasmplus](https://github.com/z00m128/sjasmplus) (BSD-3-Clause), and the tests use [Playwright](https://playwright.dev) (Apache-2.0).

Thanks to everyone who backed, built and keeps building the ZX Spectrum Next. And Ian: stare into the spiral.
