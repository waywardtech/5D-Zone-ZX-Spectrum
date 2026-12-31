# 5D Zone · reproducible build

The 1.1.0-alpha.1 game (commit 84d80fca01b5f0376089aea8e09efe3d2c1c591e) rebuilt to the same 459,264 bytes as the shipped NEX, the game inside the SD ZIP and the decompressed payload inside the web player. This checks the game payload. Packaging metadata and the surrounding HTML may differ.

**Expected NEX SHA-256 for 1.1.0** `b147ce2ee9b4a3378a6ecbe59c15b6635f9a8394f79115972ce13db849d54e61`

The 1.1.0 game, the same as 1.1.0-alpha.2 with the G key, was made on Linux x86-64 with sjasmplus 1.24.1, Pillow 13.0.0 (FreeType 2.14.3, RAQM) and NumPy 2.5.3.

## Tested setup

Use Linux x86-64 for the Python generators with CPython 3.12.3, NumPy 2.4.4 and Pillow 13.0.0. Pillow reported FreeType 2.14.3 and RAQM enabled. The verified assembly used the Windows build of sjasmplus 1.24.1 on the generated files. The route runner used Node.js 24.15.0.

Run these commands in a fresh checkout with an isolated Python environment. Keep the tracked distribution intact for comparison.

~~~sh
python3 -m pip install numpy==2.4.4 Pillow==13.0.0
python3 -c "from PIL import features; assert features.check('raqm'); print(features.version('freetype2'))"
mkdir -p build
python3 tools/gen_assets.py
python3 tools/story.py
python3 tools/music.py
~~~

From src, run the assembler against those inputs. Substitute the path to sjasmplus if needed.

~~~sh
sjasmplus --nologo --msg=war --lst=../build/5dzone.lst --sym=../build/5dzone.sym main.asm
~~~

From the checkout root, compare the NEX and run the 13 routes.

~~~sh
python3 -c "from pathlib import Path; import hashlib; b=Path('build/5DZONE.nex').read_bytes(); print(hashlib.sha256(b).hexdigest()); assert b==Path('dist/5DZONE.nex').read_bytes()"
node web/test/playall.js
~~~

## Why compare before packaging

The build script normally regenerates dist. Comparing with that newly generated directory would lose the independent reference. The Windows generator run with RAQM unavailable differed from the tracked image in 5,218 bytes, including character advances and sprite tables. It also passed the route tests. Font rendering is a likely contributor. The two environments differ in other respects as well.

Run `python3 tools/verify_downloads.py` from the project root to compare the shipped game across all three downloads.
