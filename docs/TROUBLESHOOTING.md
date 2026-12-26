# Troubleshooting

Something not right? Find the symptom below. If it isn't here, please [open an issue](https://github.com/waywardtech/5D-Zone-ZX-Spectrum/issues) and say which machine you're on (real Next, which emulator, or the browser), and what you saw and heard.

## Loading

### The Browser doesn't show the `5DZONE` folder
- Check the folder made it onto the card: put the card in your computer and look for `5DZONE/5DZONE.nex`.
- If you unzipped on a Mac, make sure you copied the `5DZONE` folder, not the zip and not a `__MACOSX` folder.
- Eject the card properly from your computer before taking it out, or the copy may not have finished.

### It says the core is too old
The game asks for **core 2.00.28** or newer. Update your Next's system and core from the official ZX Spectrum Next distribution, then try again.

### It loads in an emulator but shows garbage
Make sure the emulator is set to the **Next** (in ZEsarUX the machine is called *TBBlue*), and that you loaded the `.nex` with the emulator's "smart load" or `.nex` loader, not as a tape or snapshot.

## Sound

### No sound at all
Check the Next's volume and the speaker or TV's volume. The music starts on the title screen.

### The music plays but some effects are missing, or the teleprinter is silent
The teleprinter ticks are deliberately quiet, under the music. Turn the volume up. If the carousel, choices and key game are silent too, TurboSound may have been switched off by something else; power-cycle the Next and load the game straight from the Browser.

### In the browser, there's no sound
Browsers won't play sound until you click. Click the screen (the *Click to enter the 5D Zone* button) rather than pressing a key first. Check *Sound on* is lit, and that the tab isn't muted.

## The 3D

### The 3D looks flat
- **Red goes over your left eye.** If the glasses are on back to front, the depth turns inside out and your brain often gives up and sees it flat.
- Look at the title screen for a few seconds. The waving letters are the easiest thing to fuse.
- Sit straight on to the screen. Looking from an angle, or with your head tilted, pulls the two pictures apart.
- Some people need a minute the first time. Some people (a few in a hundred) don't see stereo 3D at all; the game still plays, just flat.

### The 3D looks doubled or ghosty
A faint copy of the picture through one lens is **crosstalk**: the glasses or the screen let a little of one colour through to the wrong eye.
- Turn the brightness up and the contrast down a little.
- Try different glasses. Plastic ones with deeper red and cyan filters ghost less than thin cardboard ones.
- On a TV, turn off "vivid" or "dynamic" picture modes and any motion smoothing, which smear the red and cyan edges.
- CRT and some older LCD screens have a red that leaks into the cyan lens. There's not much to do about that except use different glasses.

### Things that should pop out look like they're behind the screen
Your glasses are on back to front: **red over the left eye**.

### It gives me a headache
Take the glasses off between stories. Anaglyph 3D is hard work for the eyes, and a few minutes at a time is plenty. Press **G** to play in 2D; the browser version also has a **No glasses (2D)** button.

## Playing

### The crawl is too slow
Hold **SPACE**. The crawl speeds up and finishes in a few seconds.

### Pressing SPACE on the carousel does nothing
The objects take about four seconds to fly out of the spiral, and SPACE does nothing until they're all out. After that, SPACE seizes whichever object is at the front, the one with its name underneath. To get a particular one, wait for it to swing round to the front.

### I can never catch the key
- Don't chase it. Watch its size: it glows on its way toward you, so put the ring where it's heading and wait.
- The ring has to be over the key when it glows. Pressing SPACE when it isn't glowing is a miss, but costs only a moment.
- If you chose E = mc³, the key is faster. E = mc² makes Season Four easier.

### The key won't go into the lock
Steer the key over the keyhole plate on the door (it pings when it lines up), then press SPACE. To turn it, **hold** P or RIGHT; tapping isn't enough.

### "Stories found" went back to zero
The count is kept until you switch off or reset. There's no save file.

## The browser version

### The page is blank, or says it can't start
`play.html` needs a modern browser (Chrome, Edge, Firefox or Safari from the last few years) with JavaScript on. Open the file you downloaded; viewing it on GitHub only shows its source.

### The keys don't work
Click on the game screen first so the page has focus. If a button is highlighted, clicking the screen moves focus back to the game.

### It runs slowly
The emulator runs a real 28 MHz Z80 in JavaScript. On an older phone or laptop close other tabs, or use full screen.
