#!/usr/bin/env python3
"""
5D ZONE music & sound effects -- original compositions.

Three AY-3-8912 chips via the Next's TurboSound:
  ch0..2 = AY#1 A,B,C     ch3..5 = AY#2 A,B,C     ch6..8 = AY#3 A,B,C
  ch0..4 music, ch5 main sound effects, ch6 teletype strikes, ch7 effect layer

Stream bytes:
  0x00 dur          rest
  0x01..0x5F dur    note (1 = C1)
  0x80+i            select instrument i
  0xFD              set loop point
  0xFE              jump to loop point
  0xFF              end of stream (channel falls silent)
"""
import os, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")
AY_CLOCK = 1750000

NAMES = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6,
         "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}

def note(n):
    """'E4' -> note index (C1 = 1)"""
    name, octv = n[:-1], int(n[-1])
    midi = 12 * (octv + 1) + NAMES[name]
    return midi - 23

def period(idx):
    midi = idx + 23
    f = 440.0 * 2 ** ((midi - 69) / 12)
    return max(1, min(4095, int(round(AY_CLOCK / (16 * f)))))

# instruments: flags(1=tone,2=noise), vib_depth, vib_speed, slide, noise_period, envelope..., 0xFF
INSTR = {}
def instr(name, flags, env, vib=0, vspeed=0, slide=0, noise=0):
    INSTR[name] = (len(INSTR), [flags, vib, vspeed, slide & 255, noise] + env + [0xFF])

instr("bell",     1, [14, 13, 12, 11, 10, 9, 9, 8, 8, 7, 7, 6, 6, 5, 5, 4, 4, 3])
instr("bellsoft", 1, [8, 8, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 1])
instr("bass",     1, [13, 13, 12, 12, 11, 11, 11, 10, 10, 10, 10, 9, 9, 9, 9, 9, 8, 8, 8, 8, 8, 8, 7])
instr("hat",      2, [10, 6, 3, 0], noise=1)
instr("hatsoft",  2, [6, 3, 0], noise=1)
instr("tom",      3, [13, 11, 9, 7, 5, 3, 1, 0], slide=6, noise=12)
instr("theremin", 1, [2, 4, 6, 8, 9, 10, 11, 11, 12], vib=3, vspeed=9)
instr("pluck",    1, [12, 9, 7, 5, 4, 3, 2, 1, 0])
instr("tick",     2, [12, 4, 0], noise=0)
instr("tock",     2, [9, 5, 2, 0], noise=6)
instr("drone",    1, [0, 1, 2, 3, 4, 5, 6, 7, 8, 8, 9], vib=1, vspeed=3)
# sfx
instr("sfx_click", 2, [8, 3, 0], noise=3)
instr("sfx_whoosh", 2, [2, 4, 6, 8, 10, 11, 12, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], noise=7)
instr("sfx_bell",  1, [15, 13, 11, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0])
instr("sfx_clunk", 3, [15, 13, 10, 7, 4, 2, 0], slide=20, noise=14)
instr("sfx_creak", 1, [6, 8, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 8, 8, 7, 7, 6, 5, 4, 3, 2, 1, 0], vib=6, vspeed=40, slide=-3)
instr("sfx_whiff", 2, [5, 8, 6, 3, 1, 0], noise=12)
instr("sfx_zap",   1, [15, 15, 14, 14, 13, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], slide=-14)
# teletype: a soft daisy-wheel tick, then a faint pitched ring from the petal
instr("tt_hit",    2, [6, 2], noise=2)
instr("tt_ping",   1, [4, 4, 3, 3, 2, 2, 2, 1, 1, 1, 0])
instr("tt_ratchet", 2, [7, 3, 0], noise=9)
instr("tt_thunk",  3, [8, 6, 3, 1, 0], slide=8, noise=20)
instr("tt_bell",   1, [7, 7, 6, 6, 5, 5, 4, 4, 4, 3, 3, 3, 2, 2, 2, 1, 1, 1, 0])
# selections, hovers and hits
instr("sfx_glide", 1, [12, 12, 11, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], vib=2, vspeed=20, slide=-6)
instr("sfx_shim",  1, [3, 6, 8, 9, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], vib=6, vspeed=36, slide=-2)
instr("sfx_blip",  1, [11, 10, 8, 6, 4, 2, 0], slide=10)
instr("sfx_rise",  1, [6, 8, 10, 11, 12, 12, 12, 12, 12, 11, 11, 10, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], vib=4, vspeed=24, slide=-9)
instr("sfx_alarm", 1, [13, 12, 12, 11])
instr("sfx_crack", 2, [13, 2, 11, 1, 12, 0, 9, 3, 10, 0, 7, 1, 6, 0, 4, 0, 2, 0], noise=4)
instr("sfx_ping",  1, [10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0])
instr("sfx_scrape", 3, [9, 10, 10, 10, 9, 9, 8, 8, 7, 6, 5, 4, 3, 2, 1, 0], slide=5, noise=3)
instr("sfx_ratchet", 3, [13, 8, 4, 1, 0], slide=-30, noise=1)
instr("sfx_stamp", 3, [15, 14, 12, 10, 8, 6, 4, 3, 2, 1, 0], slide=12, noise=18)
instr("sfx_gong",  1, [15, 14, 14, 13, 13, 12, 12, 12, 11, 11, 11, 10, 10, 10, 10, 9, 9, 9, 9, 8, 8, 8, 8,
                       7, 7, 7, 7, 6, 6, 6, 6, 5, 5, 5, 5, 4, 4, 4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 0],
      vib=2, vspeed=5)

class Stream:
    def __init__(self):
        self.b = []
    def i(self, name):
        self.b.append(0x80 + INSTR[name][0]); return self
    def n(self, nm, dur):
        while dur > 0:
            d = min(dur, 255)
            self.b += [note(nm) if nm else 0, d]
            dur -= d
        return self
    def r(self, dur):
        return self.n(None, dur)
    def seq(self, notes, dur):
        for nm in notes.split():
            self.n(None if nm == "." else nm, dur)
        return self
    def loop(self):
        self.b.append(0xFD); return self
    def again(self):
        self.b.append(0xFE); return self
    def end(self):
        self.b.append(0xFF); return self

BAR = 96
E8 = 12

# ------------------------------------------------------------------ song 1: theme
OST = ["E4 B4 F5 B4 E4 B4 F5 B4", "E4 A#4 E5 A#4 E4 A#4 E5 A#4",
       "E4 A4 D#5 A4 E4 A4 D#5 A4", "E4 G#4 D5 G#4 E4 G#4 D5 G#4"]
OST_TURN = "E4 G4 C#5 G4 E4 G4 C#5 A#4"

def theme():
    ch0 = Stream().i("bell").loop()
    for b in OST: ch0.seq(b, E8)
    for b in OST[:3]: ch0.seq(b, E8)
    ch0.seq(OST_TURN, E8).again()

    ch1 = Stream().i("bass").loop()
    for nm in ["E2", "E2", "C2", "B1", "E2", "E2", "C2", "B1"]:
        ch1.n(nm, BAR)
    ch1.again()

    ch2 = Stream().loop()
    for bar in range(8):
        ch2.i("tom").n("A2", 12).i("hat").n("C6", 12).i("hatsoft").n("C6", 12).i("hat").n("C6", 12)
        ch2.i("hatsoft").n("C6", 12).i("hat").n("C6", 12)
        if bar % 2:
            ch2.i("tom").n("E2", 6).i("tom").n("E2", 6).i("tom").n("B1", 12)
        else:
            ch2.i("hatsoft").n("C6", 12).i("tom").n("E2", 12)
    ch2.again()

    ch3 = Stream().i("bellsoft").r(4).loop()
    for b in OST: ch3.seq(b, E8)
    for b in OST[:3]: ch3.seq(b, E8)
    ch3.seq(OST_TURN, E8).again()

    ch4 = Stream().i("theremin").loop()
    ch4.r(BAR * 4)
    ch4.n("B4", 48).n("D5", 24).n("F5", 24)
    ch4.n("E5", BAR)
    ch4.n("C5", 48).n("A#4", 48)
    ch4.n("B4", BAR - 8).r(8)
    ch4.again()
    return [ch0, ch1, ch2, ch3, ch4]

# ------------------------------------------------------------------ song 2: clockwork (key game)
def clockwork():
    S16 = 6
    ch0 = Stream().i("pluck").loop()
    pat = ["E5 B4 E5 B4 F5 B4 E5 B4", "E5 A#4 E5 A#4 F5 A#4 E5 A#4"]
    for k in range(4):
        ch0.seq(pat[k % 2], S16).seq(pat[k % 2], S16)
    ch0.again()
    ch1 = Stream().i("bass").loop()
    for nm in ["E2", "E2", "F2", "E2"]:
        ch1.seq(" ".join([nm] * 8), E8)
    ch1.again()
    ch2 = Stream().loop()
    for _ in range(16):
        ch2.i("tick").n("C6", 24).i("tock").n("C6", 24)
    ch2.again()
    ch3 = Stream().i("bellsoft").r(3).loop()
    for k in range(4):
        ch3.seq(pat[k % 2], S16).seq(pat[k % 2], S16)
    ch3.again()
    ch4 = Stream().i("drone").loop().n("E4", 192).n("F4", 192).again()
    return [ch0, ch1, ch2, ch3, ch4]

SONGS = [theme(), clockwork()]

# ------------------------------------------------------------------ sound effects
# Any effect can be played on ch5 (sfx_req), ch6 (sfx2_req) or ch7 (sfx3_req).
TT_NOTES = ["E5", "G5", "A5", "B5", "D6", "E6", "G6", "A6"]     # E minor pentatonic petals
SFX = [
    ("CLICK", Stream().i("sfx_click").n("C6", 3).end()),
    ("WHOOSH", Stream().i("sfx_whoosh").n("C6", 20).end()),
    ("SELECT", Stream().i("sfx_bell").n("C6", 3).n("G6", 8).end()),
    ("CHIME", Stream().i("sfx_bell").seq("E5 G#5 B5", 4).n("E6", 14).end()),
    ("CLUNK", Stream().i("sfx_clunk").n("E3", 8).end()),
    ("CREAK", Stream().i("sfx_creak").n("A3", 40).end()),
    ("WHIFF", Stream().i("sfx_whiff").n("C6", 6).end()),
    ("ZAP", Stream().i("sfx_zap").n("C4", 20).end()),
]
for k, nm in enumerate(TT_NOTES):        # one strike per daisy-wheel petal
    SFX.append(("STRIKE%d" % k, Stream().i("tt_hit").n("C6", 1).i("tt_ping").n(nm, 10).end()))
SFX += [
    ("FEED", Stream().i("tt_thunk").n("A2", 3).i("tt_ratchet").n("C6", 2).r(1).n("C6", 2).r(1).n("C6", 2).end()),
    ("TTBELL", Stream().i("tt_bell").n("E6", 20).end()),
    ("SEL1", Stream().i("sfx_bell").n("G5", 3).n("C6", 3).n("E6", 3).n("G6", 10).end()),
    ("SEL2", Stream().i("sfx_glide").n("A4", 16).end()),
    ("SEL3", Stream().i("sfx_stamp").n("E2", 4).i("sfx_bell").seq("B5 E6 G6", 3).n("B6", 10).end()),
    ("HOV_EYE", Stream().i("sfx_shim").n("B5", 14).end()),
    ("HOV_CLOCK", Stream().i("tick").n("C6", 4).i("tock").n("C6", 6).end()),
    ("HOV_EMC", Stream().i("sfx_blip").n("E6", 3).n("B5", 5).end()),
    ("SEIZE_EYE", Stream().i("sfx_rise").n("E4", 24).i("sfx_bell").n("B5", 3).n("E6", 12).end()),
    ("SEIZE_CLOCK", Stream().i("sfx_alarm").seq(" ".join(["C6", "D6"] * 9), 2).i("sfx_bell").n("C6", 10).end()),
    ("SEIZE_EMC", Stream().i("sfx_zap").n("C4", 10).i("sfx_crack").n("C6", 18).end()),
    ("GLOW", Stream().i("sfx_ping").n("G6", 10).end()),
    ("ALIGN", Stream().i("sfx_ping").n("B6", 3).n("E7", 6).end()),
    ("INSERT", Stream().i("sfx_scrape").n("E4", 12).i("sfx_clunk").n("E3", 8).end()),
    ("RATCHET", Stream().i("sfx_ratchet").n("C6", 5).end()),
    ("UNLOCK", Stream().i("sfx_clunk").n("C3", 6).i("sfx_bell").seq("E6 G#6", 3).n("B6", 14).end()),
    ("STAMP", Stream().i("sfx_stamp").n("A1", 12).end()),
    ("GONG", Stream().i("sfx_gong").n("E3", 70).end()),
    ("CATCH", Stream().i("sfx_clunk").n("E4", 3).i("sfx_bell").seq("E5 G#5 B5", 3).n("E6", 14).end()),
]

def main():
    out = ["; generated by tools/music.py -- do not edit", ""]
    out.append("note_periods:")
    out.append("    dw 0," + ",".join(str(period(i)) for i in range(1, 96)))
    out.append("instr_table:")
    for name, (idx, data) in sorted(INSTR.items(), key=lambda kv: kv[1][0]):
        out.append("    dw in_%s" % name)
    for name, (idx, data) in sorted(INSTR.items(), key=lambda kv: kv[1][0]):
        out.append("in_%s: db %s" % (name, ",".join(str(v) for v in data)))
    out.append("song_table:")
    for s in range(len(SONGS)):
        out.append("    dw " + ",".join("song%d_ch%d" % (s, c) for c in range(5)))
    for s, chans in enumerate(SONGS):
        for c, st in enumerate(chans):
            out.append("song%d_ch%d: db %s" % (s, c, ",".join(str(v) for v in st.b)))
    out.append("sfx_table:")
    out.append("    dw 0," + ",".join("sfx_%s" % n.lower() for n, _ in SFX))
    for n, st in SFX:
        out.append("sfx_%s: db %s" % (n.lower(), ",".join(str(v) for v in st.b)))
    for i, (n, _) in enumerate(SFX):
        out.append("SFX_%s equ %d" % (n, i + 1))
    open(os.path.join(OUT, "music.asm"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    total = sum(len(st.b) for ch in SONGS for st in ch)
    print("music: %d songs, %d stream bytes, %d instruments" % (len(SONGS), total, len(INSTR)))

if __name__ == "__main__":
    main()
