#!/bin/sh
# Build 5D ZONE: generate assets, assemble the .nex, package the web player.
# Needs python3 (numpy, pillow) and sjasmplus (https://github.com/z00m128/sjasmplus).
set -e
cd "$(dirname "$0")"
SJASMPLUS="${SJASMPLUS:-sjasmplus}"
mkdir -p build dist
python3 tools/gen_assets.py
python3 tools/story.py
python3 tools/music.py
(cd src && "$SJASMPLUS" --nologo --msg=war --lst=../build/5dzone.lst --sym=../build/5dzone.sym main.asm)
ls -l build/5DZONE.nex
if [ -f tools/package.py ]; then python3 tools/package.py; fi
