#!/usr/bin/env python3
"""
5D ZONE -- the story.

All narration here is original writing, in the spirit of late-night anthology
television.  The script compiles to a tiny bytecode that the Z80 story VM runs
(see src/story_vm.asm).  It lives in 16K bank 6, mapped at 0x4000-0x7FFF.
"""
import os, sys, textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")

# ----------------------------------------------------------------- opcodes
OP = dict(RESTART=0, TEXT=1, CHOICE=2, FLY=3, KEYGAME=4, ENDING=5, GOTO=6, BACKDROP=7,
          SPIRAL=8, STARS=9, TITLECARD=10, SETVAR=11, WAIT=12, MUSIC=13, SFX=14, TITLE=15)
BACKDROPS = dict(VORTEX=0, TUNNEL=1, FLOOR=2, GALAXY=3)
SFX = dict(CLICK=1, WHOOSH=2, SELECT=3, CHIME=4, CLUNK=5, CREAK=6, WHIFF=7, ZAP=8)
VAR_DIFFICULTY = 0

MAXCOL = 30          # characters per narration line
MAXLINES = 8         # lines per page
LINE_H = 12

def enc_char(c):
    if c == "²": return 0x80
    if c == "³": return 0x84
    o = ord(c)
    if o < 32 or o > 127:
        raise ValueError("bad char %r" % c)
    return o

def enc_line(s):
    """visible text -> bytes with pause codes after punctuation"""
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "|":                       # explicit long pause
            out.append(3); i += 1; continue
        out.append(enc_char(c))
        nxt = s[i + 1] if i + 1 < len(s) else " "
        if c in ",;:" and nxt == " ":
            out.append(1)
        elif c in ".!?" and nxt in " |":
            out.append(2)
        i += 1
    if s and s[-1] in ".!?":
        pass
    return out

def vislen(s):
    return len(s.replace("|", ""))

def layout_page(lines, bottom=178):
    n = len(lines)
    if n > MAXLINES:
        raise ValueError("page too long (%d lines): %r" % (n, lines))
    width = max(vislen(l) for l in lines)
    x0 = (256 - 8 * width) // 2
    rows = []
    for i, l in enumerate(lines):
        y = bottom - (n - 1 - i) * LINE_H
        rows.append((x0, y, l))
    return rows

def wrap(par):
    return textwrap.wrap(" ".join(par.split()), MAXCOL)

class Story:
    def __init__(self):
        self.code = []       # list of (kind, value): ('b', int) ('w', label)
        self.data = []       # asm lines for text blocks
        self.n = 0
        self.textbytes = 0
        self.endings = []

    def lab(self):
        self.n += 1
        return "st_t%d" % self.n

    # -- emit helpers
    def b(self, *vals):
        for v in vals: self.code.append(("b", v))
    def w(self, label):
        self.code.append(("w", label))
    def label(self, name):
        self.code.append(("l", name))

    # -- text blocks
    def page_block(self, pages):
        """pages = list of list-of-(x,y,text)."""
        lab = self.lab()
        out = [lab + ":"]
        for rows in pages:
            out.append("    db %d" % len(rows))
            for (x, y, t) in rows:
                bs = enc_line(t)
                out.append("    db %d,%d,%d,%s,0" % (x, y, vislen(t), ",".join(str(v) for v in bs)))
                self.textbytes += len(bs) + 4
        out.append("    db 0")
        self.data += out
        return lab

    def paragraphs_to_pages(self, paras):
        pages = []
        for p in paras:
            ls = wrap(p)
            pages.append(layout_page(ls))
        return pages

    # -- script commands
    def text(self, *paras):
        lab = self.page_block(self.paragraphs_to_pages(paras))
        self.b(OP["TEXT"]); self.w(lab)

    def choice(self, prompt, options):
        """options: list of (text, target)"""
        paras = prompt if isinstance(prompt, (list, tuple)) else [prompt]
        pages = self.paragraphs_to_pages(paras[:-1])
        last = wrap(paras[-1])
        opt_lines = ["   " + t for (t, _) in options]
        lines = last + [""] + opt_lines
        rows = layout_page(lines)
        rows = [r for r in rows if r[2] != ""]
        pages.append(rows)
        lab = self.page_block(pages)
        self.b(OP["CHOICE"]); self.w(lab); self.b(len(options))
        opt_rows = rows[-len(options):]
        for (x, y, t), (_, target) in zip(opt_rows, options):
            self.b(x + 12, y + 3); self.w(target)

    def fly(self, items):
        self.b(OP["FLY"], len(items))
        for (obj, label, target) in items:
            lab = self.page_block([[((256 - 8 * vislen(label)) // 2, 178, label)]])
            self.b(obj); self.w(lab); self.w(target)

    def keygame(self, fast, med, slow, fail):
        self.b(OP["KEYGAME"]); self.w(fast); self.w(med); self.w(slow); self.w(fail)

    def ending(self, title):
        idx = len(self.endings)
        self.endings.append(title)
        rows = [((256 - 8 * 11) // 2, 108, "Your story:"), ((256 - 8 * len(title)) // 2, 122, title)]
        lab = self.page_block([rows])
        self.b(OP["ENDING"], idx); self.w(lab)

    def goto(self, target):
        self.b(OP["GOTO"]); self.w(target)

    def backdrop(self, name):
        self.b(OP["BACKDROP"], BACKDROPS[name])

    def spiral(self, bright, speed):
        self.b(OP["SPIRAL"], bright, speed & 255, (speed >> 8) & 255)

    def stars(self, speed):
        self.b(OP["STARS"], speed)

    def titlecard(self, *lines, hold=150):
        # big text: 16 px per char, centred, stacked around y=60
        rows = []
        n = len(lines)
        for i, l in enumerate(lines):
            if len(l) > 15: raise ValueError("titlecard line too long: " + l)
            rows.append(((256 - 16 * len(l)) // 2, 44 + i * 24 - (n - 1) * 6, l))
        lab = self.page_block([rows])
        self.b(OP["TITLECARD"]); self.w(lab); self.b(hold)

    def setvar(self, var, val):
        self.b(OP["SETVAR"], var, val)

    def wait(self, frames):
        self.b(OP["WAIT"], frames)

    def music(self, n):
        self.b(OP["MUSIC"], n)

    def sfx(self, name):
        self.b(OP["SFX"], SFX[name])

    def title(self):
        self.b(OP["TITLE"])

    def restart(self):
        self.b(OP["RESTART"])

    # -- output
    def asm(self):
        out = ["; generated by tools/story.py -- do not edit", "story_start:"]
        line = []
        def flush():
            if line:
                out.append("    db " + ",".join(line)); line.clear()
        for kind, v in self.code:
            if kind == "l":
                flush(); out.append(v + ":")
            elif kind == "b":
                line.append(str(v))
            elif kind == "w":
                flush(); out.append("    dw " + v)
        flush()
        out.append("")
        out += self.data
        out.append("")
        out.append("NUM_ENDINGS equ %d" % len(self.endings))
        return "\n".join(out) + "\n"

# ======================================================================
# THE SCRIPT
# ======================================================================
S = Story()
EYE, CLOCK, EMC2 = 0, 1, 2      # sprite ids (must match gen_assets OBJECTS order)

S.label("st_start")
S.music(1)
S.backdrop("VORTEX")
S.spiral(7, 48)
S.stars(3)
S.title()
S.spiral(4, 32)
S.text(
    "Picture, if you will, a small black computer. It was wished into being by thousands of strangers, each of whom paid for a machine they had never seen.",
    "Tonight it sits on a desk somewhere in the United Kingdom, humming at twenty-eight megahertz, waiting for somebody to stare into its spiral.",
    "You think you have loaded a game. | In a moment you will discover that the game has loaded you.",
    "The spiral is turning. Something is coming through. Choose carefully: you only get one dimension at a time.",
)
S.spiral(5, 64)
S.fly([(EYE, "THE EYE", "st_s1"), (CLOCK, "THE CLOCK", "st_s2"), (EMC2, "E = mc²", "st_physics")])

# ---------------------------------------------------------------- SEASON ONE
S.label("st_s1")
S.sfx("WHOOSH")
S.backdrop("FLOOR")
S.spiral(6, 24)
S.stars(1)
S.titlecard("SEASON ONE", "THE EYE")
S.spiral(4, 16)
S.text(
    "There is a dimension beyond the four you were promised at school. It is wider than the sky, and older than the first ghost story ever told around a fire.",
    "It lies somewhere between the things you can measure and the things you can only imagine. | You have just opened your eyes inside it.",
)
S.text(
    "Submitted for your approval: Greyfield, a town drawn on squared paper. Every house stands in its own eight-by-eight plot.",
    "Every citizen wears exactly two colours, an ink and a paper, and has done since 1982. Nobody has ever complained. Nobody has ever been allowed to.",
    "This morning a stranger walked down the high street wearing three colours. | The stranger was you.",
)
S.choice("The Mayor of Greyfield is waiting at the town hall. The law is clear: one of your colours has to go.",
         [("Give up the red", "st_s1_red"), ("Give up the cyan", "st_s1_cyan"), ("Refuse. Keep all three.", "st_s1_refuse")])

S.label("st_s1_red")
S.spiral(3, 6)
S.titlecard("THE FLAT EARTH")
S.text(
    "You handed over the red, and with it went the depth of things. Greyfield welcomed you with a brass band in two colours.",
    "Your house has an ink and a paper and no shadows at all. You never again wonder what lies behind anything, because nothing does.",
    "A traveller who swapped a dimension for a quiet life. | File under F, for Flat, in the 5D Zone.",
)
S.ending("THE FLAT EARTH")

S.label("st_s1_cyan")
S.text("Without cyan your right eye goes dark, and in the red that is left you see what nobody else in Greyfield can see. The neat little plots are not gardens. | They are cells.")
S.choice("A pot of paint sits on the town hall steps. Nobody is watching.",
         [("Paint outside the lines", "st_clash"), ("Stay inside your square", "st_eight")])

S.label("st_clash")
S.spiral(7, 140)
S.sfx("ZAP")
S.titlecard("ATTRIBUTE", "CLASH")
S.text(
    "You painted one stripe of red across one border, and the colour ran. It ran into the baker's, and the bank, and the bandstand.",
    "By teatime every square in Greyfield had caught a neighbour's colour, and the whole town flickered like a game from 1983.",
    "They called it a disaster. The children called it the best day of their lives. Colour, it turns out, does not stay where it is put. | Not even in the 5D Zone.",
)
S.ending("ATTRIBUTE CLASH")

S.label("st_eight")
S.spiral(3, 8)
S.titlecard("EIGHT BY EIGHT")
S.text(
    "You stayed inside your square. You were a model citizen. The Mayor shook your hand, carefully, so as not to cross a border.",
    "Forty years have passed. You have never left your eight-by-eight. You keep a pot of paint under the bed, unopened, just in case.",
    "Some cages are built of iron. Some are built of good behaviour. | This one is in the 5D Zone.",
)
S.ending("EIGHT BY EIGHT")

S.label("st_s1_refuse")
S.spiral(6, 40)
S.titlecard("THE THIRD", "COLOUR")
S.text(
    "You refused. The Mayor called the constable, the constable called the council, and the council called a meeting that has not yet ended.",
    "Meanwhile the children of Greyfield found that if they looked at you through one red sweet wrapper and one blue one, you stood right out of the page.",
    "Within a week the whole town wore home-made spectacles. Greyfield had gained a dimension and lost a Mayor. | In the 5D Zone, that is called progress.",
)
S.ending("THE THIRD COLOUR")

# ---------------------------------------------------------------- SEASON TWO
S.label("st_s2")
S.sfx("WHOOSH")
S.backdrop("TUNNEL")
S.spiral(6, 72)
S.stars(4)
S.titlecard("SEASON TWO", "THE CLOCK")
S.spiral(4, 40)
S.text(
    "You are travelling now, though your chair has not moved an inch. The road is built of questions, and the scenery is built of you.",
    "Keep your hands inside the carriage and your ticket in your pocket. | Next stop: the 5D Zone.",
)
S.text(
    "The 18:15 to Nowhere-on-Sea has been delayed. | It has been delayed for thirty-seven years.",
    "The passengers have formed a book club, a brass band and two marriages. Every hour, on the hour, the guard announces that the train will be leaving shortly.",
)
S.choice("You have been aboard for what feels like ten minutes. The tea trolley is approaching. So is the guard.",
         [("Ask the guard why", "st_guard"), ("Pull the emergency cord", "st_cord"), ("Buy a cup of tea", "st_tea")])

S.label("st_guard")
S.spiral(6, 90)
S.titlecard("THE DRIVER")
S.text(
    "The guard looks at you with enormous relief. The train has never left, he explains, because it has never had a driver.",
    "It has been waiting for one particular passenger: the one who would finally think to ask. He hands you a cap. It fits perfectly.",
    "The 18:15 pulls out at last, thirty-seven years late and right on time. Destination: wherever you like. | Route: the 5D Zone.",
)
S.ending("THE DRIVER")

S.label("st_cord")
S.sfx("ZAP")
S.spiral(7, -120)
S.text("You pull the cord. The brakes scream, and then something stranger happens. | The clocks in the carriage begin to run backwards.")
S.choice("The years are unspooling like tape from a cassette. You can feel the 1980s coming.",
         [("Let it rewind", "st_rewind"), ("Hold on to now", "st_pause")])

S.label("st_rewind")
S.spiral(7, -160)
S.titlecard("R TAPE", "LOADING ERROR")
S.text(
    "Back you go: 1990, 1987, 1984. You land in a front room, aged ten, in front of a rubber-keyed computer and a tape recorder.",
    "The border stripes. The speaker screeches. The game is nearly loaded, nearly, nearly...",
    "And then: R Tape loading error, 0:1. | Rewind. Press play. Try again. Forever. Some would call it a punishment. You call it a Saturday, in the 5D Zone.",
)
S.ending("R TAPE LOADING ERROR")

S.label("st_pause")
S.spiral(2, 2)
S.stars(0)
S.titlecard("THE PAUSE", "BUTTON")
S.text(
    "You grip the armrest and hold on to now, and now holds on to you. The train stops. The tea stops. A wasp stops in mid-air.",
    "Everyone else is frozen. You have all the time in the universe and nothing whatsoever to do with it.",
    "You have read every book on the train twice. You have named the wasp. Somewhere, someone is looking for the button marked RESUME. | Not in the 5D Zone.",
)
S.ending("THE PAUSE BUTTON")

S.label("st_tea")
S.spiral(5, 30)
S.titlecard("THE TEA", "TROLLEY")
S.text(
    "You buy a cup of tea, and it is perfect: hot, strong, and served exactly on time. It is the only thing on this train that ever has been.",
    "You ask the attendant how she does it. She smiles, hands you her apron, and steps off onto a platform that was not there a moment ago.",
    "That was thirty-seven years ago. The tea is still perfect. The train is still delayed. And you are still very, very happy, in the 5D Zone.",
)
S.ending("THE TEA TROLLEY")

# ---------------------------------------------------------------- PHYSICS
S.label("st_physics")
S.sfx("ZAP")
S.spiral(7, 220)
S.stars(6)
S.text("WARNING: a disturbance in the fundamentals of science. The equations are coming loose, and somebody has to decide what energy equals. | The universe has nominated you.")
S.choice("Choose your physics.",
         [("E = mc²", "st_mc2"), ("E = mc³", "st_mc3"), ("E = MC Hammer", "st_hammer")])

S.label("st_mc2")
S.spiral(5, 48)
S.text("Correct. Suspiciously correct. Albert Einstein sends a polite note of thanks, and a door appears where your bookcase used to be.")
S.setvar(VAR_DIFFICULTY, 0)
S.goto("st_s4")

S.label("st_mc3")
S.spiral(7, 96)
S.text("Bold. Everything gains one extra dimension, including your problems. A door appears where your bookcase used to be. | It is slightly bigger on the inside.")
S.setvar(VAR_DIFFICULTY, 1)
S.goto("st_s4")

S.label("st_hammer")
S.spiral(7, 180)
S.titlecard("CAN'T TOUCH", "THIS")
S.text(
    "Energy is now equal to a man in extremely large trousers. The universe begins to dance. So, unfortunately, do you.",
    "Nothing can touch you any more: not the rain, not the post, not your friends, not a single sausage roll. You glide through all of it, slightly sideways, for ever.",
    "Stop, cry the scientists. | But there is no stopping now. Not in the 5D Zone.",
)
S.ending("CAN'T TOUCH THIS")

# ---------------------------------------------------------------- SEASON FOUR
S.label("st_s4")
S.sfx("WHOOSH")
S.backdrop("VORTEX")
S.spiral(6, 56)
S.stars(3)
S.titlecard("SEASON FOUR", "THE KEY")
S.spiral(4, 32)
S.text(
    "Somewhere ahead is a door that was never built, and somewhere in the dark is the one key that fits it.",
    "Catch the key. Fit it. Turn it. Step through. | Beyond is a room you have always known about and never entered.",
    "The key swoops in and out of the screen. Steer the ring with the arrow keys or Q A O P. Press SPACE when the key is as close to you as the ring. It glows when you are near.",
)
S.music(2)
S.keygame("st_room5d", "st_keyholder", "st_backer", "st_gotaway")

S.label("st_room5d")
S.music(1)
S.spiral(6, 40)
S.titlecard("ROOM 5D")
S.text(
    "Behind the door is your bedroom in 1984: the wallpaper, the posters, and a small black computer on the desk with a cassette already in the slot.",
    "You sit down. You press play. | And for the first time in history, it loads first time.",
    "There is a room like this for everyone, somewhere. Yours was waiting just behind a door, in the 5D Zone.",
)
S.ending("ROOM 5D")

S.label("st_keyholder")
S.music(1)
S.spiral(5, 24)
S.titlecard("THE", "KEYHOLDER")
S.text(
    "Behind the door is a tiny room with a chair, a lamp and a hook on the wall. A note on the hook says: Thank you. It is your turn now.",
    "Every night since, a key has come swooping out of the dark, and a stranger has tried to catch it. You sit in the chair and wait to see who comes through.",
    "Every door needs somebody to answer it. | This one needed you, in the 5D Zone.",
)
S.ending("THE KEYHOLDER")

S.label("st_backer")
S.music(1)
S.spiral(5, 32)
S.titlecard("THE BACKER")
S.text(
    "Behind the door is a warehouse full of doors. Every one has a label. Yours reads: PLEDGED. SHIPPING SOON.",
    "You wait. You refresh. You read the updates. Years pass in the warehouse, and every so often a door opens and someone very happy goes home.",
    "And then, one morning, there is a knock. | It was worth the wait. Most things are, in the 5D Zone.",
)
S.ending("THE BACKER")

S.label("st_gotaway")
S.music(1)
S.backdrop("GALAXY")
S.spiral(4, 16)
S.titlecard("THE ONE THAT", "GOT AWAY")
S.text(
    "The key slipped past your fingers and spun back into the spiral, and the door stayed shut.",
    "You are still standing there. You can hear music on the other side, and laughter, and the clink of glasses. Sometimes someone calls your name.",
    "Some doors only open once. Some keys only come round once. | Steady hands, traveller, in the 5D Zone.",
)
S.ending("THE ONE THAT GOT AWAY")

# ---------------------------------------------------------------- UI strings
UI = {}
def ui(name, text, y=178, x=None):
    if x is None:
        x = (256 - 8 * vislen(text)) // 2
    UI[name] = S.page_block([[(x, y, text)]])

ui("ui_seize", "Seize one: press SPACE", y=8)
ui("ui_choose2", "Press 1 or 2", y=8)
ui("ui_choose3", "Press 1, 2 or 3", y=8)
ui("ui_for", "for Ian", y=96)
ui("ui_glasses", "Red over your LEFT eye", y=150)
ui("ui_space", "Press SPACE to enter", y=176)
ui("ui_catch", "Catch the key: SPACE", y=8)
ui("ui_lock", "Steer it into the lock: SPACE", y=8)
ui("ui_turn", "Now turn it: hold RIGHT", y=8)
ui("ui_through", "Step through...", y=8)
ui("ui_missed", "Missed! It is swinging back...", y=8)
ui("ui_again", "Press SPACE to play again", y=176)
ui("ui_found", "Stories found:    of %d" % 13, y=150)

def main():
    asm = S.asm()
    asm += "\n" + "\n".join("%s equ %s" % (k, v) for k, v in UI.items()) + "\n"
    open(os.path.join(OUT, "story.asm"), "w").write(asm)
    assert len(S.endings) == 13, len(S.endings)
    print("story: %d endings, %d text bytes" % (len(S.endings), S.textbytes))

if __name__ == "__main__":
    main()
