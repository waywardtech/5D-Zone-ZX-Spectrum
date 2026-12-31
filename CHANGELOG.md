# Changelog

All notable changes to 5D ZONE. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/).

## [1.1.0](https://github.com/waywardtech/5D-Zone-ZX-Spectrum/releases/tag/v1.1.0) - 2026-12-31

The first full release. The game is the same, byte for byte, as 1.1.0-alpha.2. The **G** key has been tested in the bundled emulator, not yet on a physical Next.

## [1.1.0-alpha.2](https://github.com/waywardtech/5D-Zone-ZX-Spectrum/releases/tag/v1.1.0-alpha.2) - 2026-12-31

### Added
- **G** turns the 3D off and on, on every screen: one eye in plain grey, for playing without glasses. Tested in the bundled emulator, not yet on a physical Next.

### Removed
- The browser player's **No glasses (2D)** button. Use **G**.

## [1.1.0-alpha.1](https://github.com/waywardtech/5D-Zone-ZX-Spectrum/releases/tag/v1.1.0-alpha.1) - 2026-12-26

The first GitHub prerelease packages the existing game as 1.1a. The maintainer confirmed play on a physical ZX Spectrum Next and in an emulator. The bundled emulator reached all 13 endings.

- Write generated text in UTF-8 across platforms.
- Check that the SD archive and browser player contain the same game as the standalone NEX.
- Keep the tested game binary unchanged.

## [0.2.0] - 2026-12-19

### Added
- **Opening crawl.** The opening narration of the title and of each season rolls away into the spiral in perspective, sloping from in front of the screen to behind it. Hold SPACE to speed it up.
- **Comic captions.** Every title, choice, object name and label is set in large outlined comic lettering (Bangers), drawn as 3D sprites over the moving picture. Title cards fly out of the screen and stamp down.
- **Teleprinter.** Narration types itself centred, building upward from the bottom of the screen, with a pitched daisy-wheel strike for each letter, a line-feed ratchet, and a bell at the end of each paragraph.
- **Sound effects** for everything you touch: each carousel object as it passes the front and when seized, each choice, and every step of the key game (glow, align, insert, ratchet, unlock). The third AY chip now carries a teleprinter channel and a second effect layer.
- The "stories found" count is shown on the title screen as well as at each ending.
- Cassette inlay, poster and README banner in the Another Gomes Great! house style (`art/`).
- Documentation: [playing guide](docs/PLAYING.md), [hardware](docs/HARDWARE.md), [troubleshooting](docs/TROUBLESHOOTING.md), [architecture](docs/ARCHITECTURE.md), [roadmap](docs/ROADMAP.md), contributing guide.
- `tools/screenshots.js` captures the README pictures from the real game.

### Changed
- All text is centred.
- README rewritten.
- The `.nex` is now 448 KB (87 KB zipped), up from 328 KB, for the caption and crawl fonts. It still fits a 1 MB Next.

## [0.1.0] - 2026-12-19

First version.

### Added
- Red/cyan 3D engine for the ZX Spectrum Next: stereo pixel bytes, palette-cycled backdrops, pre-scaled stereo sprites, floating window, double-buffered Layer 2.
- The 3D carousel, Seasons One, Two and Four, the physics detour, and 13 endings.
- The key game.
- Original theme and key-game music on TurboSound.
- SD card zip, and a one-page browser player with a built-in Next emulator.
- A bot that plays all 13 endings in the emulator.

[0.2.0]: https://github.com/waywardtech/5D-Zone-ZX-Spectrum/compare/b2907e5...claude/gifted-mayer-1cyq2r
[0.1.0]: https://github.com/waywardtech/5D-Zone-ZX-Spectrum/commit/b2907e5
