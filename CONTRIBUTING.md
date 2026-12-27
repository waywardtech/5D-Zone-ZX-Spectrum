# Contributing

Thanks for wanting to help. 5D ZONE is a small gift project, so the bar is "does it make the game better for someone playing it on their Next".

## The most useful thing: play it on a real Next

The maintainer tested 1.1a on a physical Next. To help compare boards, please [open an issue](https://github.com/waywardtech/5D-Zone-ZX-Spectrum/issues) and say:

- your board (KS1, KS2, N-Go…), RAM (1 MB or 2 MB) and core version
- whether it loaded, and whether anything looked wrong
- what it sounded like: was the music balanced, could you hear the teleprinter ticks?
- whether the 3D worked with your glasses, and which glasses they were

A photo of the screen helps (taken through one lens of the glasses, if you can manage it).

## The one rule: keep it original

The narration and music are original, written in the *style* of the classic anthology shows. Please don't contribute real episode scripts, the theme music, or names and characters from any show, even shortened or "for fun". The project is public, so that would be sharing someone else's work. Turns of phrase like "Picture, if you will" are fine; a transcript is not.

## Writing a story

The whole script is [`tools/story.py`](tools/story.py). A new branch is a label, some narration, a choice and an ending:

```python
S.label("st_new")
S.titlecard("THE", "LIGHTHOUSE")
S.text("First paragraph. | A long pause before the twist.", "Second paragraph.")
S.choice("A short prompt.", [("Option one", "st_a"), ("Option two", "st_b")])
...
S.ending("THE LIGHTHOUSE")
```

Then add the route to `ROUTES` in [`web/test/playall.js`](web/test/playall.js) and check the bot still reaches every ending. The story must fit in one 16K bank; the build will tell you if it doesn't.

## Changing the engine

Build and test before sending a change:

```bash
./build.sh
node web/test/playall.js      # must print ALL 13 ENDINGS REACHED
node tools/screenshots.js     # if what's on screen changed
```

Keep the frame budget in mind: the backdrops always run at 50 fps, and anything drawn on top should too where it can.

## Pull requests

Small and focused is best. Say what you changed, how you tested it (emulator, which one, or real hardware), and include a screenshot for anything visual. By contributing you agree your work is released under the project's [MIT licence](LICENSE).
