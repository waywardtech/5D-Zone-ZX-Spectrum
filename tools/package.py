#!/usr/bin/env python3
"""Package 5D ZONE for distribution.

dist/5DZONE.nex       the game, for the Next's SD card or any Next emulator
dist/5DZONE-SD.zip    a 5DZONE folder (game + README.txt) ready to copy to the SD card
dist/play.html        one self-contained page: emulator + game, opens in any modern browser
"""
import base64, gzip, os, shutil, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda *p: os.path.join(ROOT, *p)

README = """5D ZONE
=======
A red/cyan 3D story for the ZX Spectrum Next.

Putting it on your Next
-----------------------
1. Copy this whole 5DZONE folder onto the Next's SD card
   (anywhere is fine, for example into the games folder).
2. Switch on, choose Browser from the NextZXOS menu,
   go into the 5DZONE folder and press ENTER on 5DZONE.nex.

Works on every Next (1 MB or 2 MB), at 28 MHz, using Layer 2 and
the three AY sound chips. Turn the volume up.

Playing
-------
Put on red/cyan 3D glasses: RED over your LEFT eye.

  SPACE       turn the page / seize the thing at the front
  1 2 3       make a choice
  Q A O P     steer the ring (cursor keys work too)
  hold P      turn the key in the lock
  G           3D off / on (play without glasses)

Catch the key when it glows. The faster you catch it,
the better the door. There are 13 stories to find.

Also runs in the ZEsarUX and CSpect emulators (load 5DZONE.nex).
"""


def main():
    nex = open(B("build", "5DZONE.nex"), "rb").read()
    os.makedirs(B("dist"), exist_ok=True)
    shutil.copyfile(B("build", "5DZONE.nex"), B("dist", "5DZONE.nex"))

    # SD card pack: fixed timestamps so rebuilding gives the same zip
    zpath = B("dist", "5DZONE-SD.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in (("5DZONE/5DZONE.nex", nex), ("5DZONE/README.txt", README.encode())):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 25, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)

    # web player: inline the emulator and the gzipped game
    page = open(B("web", "play.html"), encoding="utf-8").read()
    gz = gzip.compress(nex, compresslevel=9, mtime=0)
    b64 = base64.b64encode(gz).decode()
    parts = {
        "/*@Z80@*/": open(B("web", "z80.js"), encoding="utf-8").read(),
        "/*@NEXT@*/": open(B("web", "next.js"), encoding="utf-8").read(),
        "@NEX_GZ_B64@": b64,
    }
    for k, v in parts.items():
        assert page.count(k) == 1, k
        assert "</script" not in v.lower(), k
        page = page.replace(k, v)
    open(B("dist", "play.html"), "w", encoding="utf-8").write(page)
    print("dist: 5DZONE.nex %d bytes, 5DZONE-SD.zip %d bytes, play.html %d bytes (game gz %d)" % (
        len(nex), os.path.getsize(zpath), len(page), len(gz)))


if __name__ == "__main__":
    main()
