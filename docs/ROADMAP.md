# Roadmap

What's done, what's next, and what's deliberately not planned.

## Done

- [x] Four stereo backdrops (vortex, tunnel, chequered floor, galaxy), animated by palette cycling at 50 fps
- [x] A depth model shared by every sprite, from well behind the screen to well in front of it, with a floating stereo window
- [x] The 3D carousel: the eye, the clock and E = mc²
- [x] Seasons One, Two and Four, the physics detour, and 13 endings with a found counter
- [x] The key game: catch, fit, turn, with four outcomes by catch time
- [x] Original theme, key-game tune and sound effects on three AY chips
- [x] Opening narration as a perspective crawl into the spiral
- [x] Teleprinter text, centred and built upward from the bottom of the screen, with a daisy-wheel strike for every letter
- [x] Comic caption lettering for every title, choice and label
- [x] A distinct sound for each object, choice and key-game step
- [x] SD card pack, one-page browser player with its own Next emulator
- [x] A bot that plays every ending, and screenshots captured from the real game
- [x] Cassette inlay and poster

## Next

- [ ] Run it on a real Next and fix whatever that turns up
- [ ] Listen on real AY chips and rebalance the mix (the teleprinter ticks especially)
- [ ] A GitHub release, so the download link doesn't depend on a branch
- [ ] Remember the endings found across sessions, in a small file on the SD card

## Later, maybe

- [ ] Season Three
- [ ] A season of its own for E = mc² before the key, and more objects on the carousel
- [ ] A green/magenta palette for the other common kind of 3D glasses
- [ ] Kempston joystick support for the key game
- [ ] A cassette (`.tap`) loader screen in the style of the old days, for show

## Not planned

- **Running on 48K/128K Spectrums.** The whole game is built on the Next's Layer 2, memory and speed. A classic Spectrum version would be a different game.
- **Real show scripts or theme music.** Everything stays original. See [CONTRIBUTING.md](../CONTRIBUTING.md).
- **Colour 3D.** Red/cyan glasses can't show colour and depth at once without ghosting. Greys are the point.
