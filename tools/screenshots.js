// Capture the README and cassette-inlay screenshots from the real game,
// running in the headless Next emulator.   usage: node tools/screenshots.js [outdir]
// Writes 512x384 PNGs (each Spectrum pixel doubled) to docs/img by default.
"use strict";
const path = require("path"), fs = require("fs");
const H = require("../web/test/headless.js");
const ROOT = path.join(__dirname, "..");
const OUT = process.argv[2] || path.join(ROOT, "docs", "img");
fs.mkdirSync(OUT, { recursive: true });

const m = H.boot(path.join(ROOT, "build", "5DZONE.nex"));
const S = m.sym, hook = () => m.peek16("frame_hook");
const shot = name => { m.shot(path.join(OUT, name + ".png"), 2); console.log("  " + name + ".png"); };
const until = (fn, max) => m.until(fn, max || 20000);
const space = () => { m.tap(" "); m.run(4); };

// title screen, letters mid-wave
until(() => hook() === S.title_hook); m.run(130); shot("title");
space();

// the opening crawl, once a few paragraphs are on the plane
until(() => hook() === S.cw_hook);
m.run(1500); shot("crawl");
m.key(" ", true); until(() => hook() !== S.cw_hook); m.key(" ", false);

// the teleprinter, a paragraph fully typed
until(() => hook() === S.arrow_hook); m.run(10); shot("teletype");
while (hook() !== S.fly_hook) { space(); }

// the carousel: wait for the eye to come to the front, then for the clock
until(() => m.peek("fly_in") === 0 && m.peek("fly_cur") === 0); m.run(36); shot("carousel");
until(() => m.peek("fly_cur") === 2); m.run(36); shot("carousel_emc2");
until(() => m.peek("fly_cur") === 0); space();

// Season One title card, landed
until(() => hook() === S.tc_hook); until(() => hook() !== S.tc_hook); m.run(20); shot("titlecard");

// skip the crawl and teletype to the first choice
for (;;) {
    const h = hook();
    if (h === S.choice_hook) break;
    if (h === S.cw_hook) { m.key(" ", true); m.run(1); continue; }
    m.key(" ", false); space();
}
m.key(" ", false); m.run(40); shot("choice");
m.tap("1"); m.run(8); shot("chosen");

// The Flat Earth: ending screen with THE END letters landed
while (hook() !== S.end_hook) space();
m.run(120); shot("ending");
for (let k = 0; k < 40 && hook() === S.end_hook; k++) space();

// back round to the carousel for E = mc2 and the physics choice
until(() => hook() === S.title_hook); m.run(60); space();
for (;;) {
    const h = hook();
    if (h === S.fly_hook) break;
    if (h === S.cw_hook) { m.key(" ", true); m.run(1); continue; }
    m.key(" ", false); space();
}
m.key(" ", false);
until(() => m.peek("fly_in") === 0 && m.peek("fly_cur") === 2); space();
for (;;) {
    const h = hook();
    if (h === S.choice_hook) break;
    space();
}
m.run(40); shot("physics");
m.tap("1"); m.run(8);

// Season Four: the key game
for (;;) {
    const h = hook();
    if (h === S.kg_catch_hook) break;
    if (h === S.cw_hook) { m.key(" ", true); m.run(1); continue; }
    m.key(" ", false);
    if (h === S.tc_hook) m.run(1); else space();
}
m.key(" ", false);
m.run(100); until(() => m.peek("kg_kz") < 64); shot("keygame");
function steer(tx, ty) {
    const hx = m.peek("kg_hx"), hy = m.peek("kg_hy");
    m.key("o", tx < hx - 2); m.key("p", tx > hx + 2);
    m.key("q", ty < hy - 2); m.key("a", ty > hy + 2);
    return Math.abs(tx - hx) <= 3 && Math.abs(ty - hy) <= 3;
}
let caught = false;
for (let i = 0; i < 3000 && hook() === S.kg_catch_hook; i++) {
    const close = steer(m.peek("kg_kx"), m.peek("kg_ky"));
    if (close && m.peek("kg_hot")) { m.releaseAll(); m.tap(" ", 1); caught = true; } else m.run(1);
}
until(() => hook() === S.kg_lock_hook);
for (let i = 0; i < 400 && !steer(124, 128); i++) m.run(1);
m.releaseAll(); m.run(10); shot("lock");
for (let i = 0; i < 400 && hook() === S.kg_lock_hook; i++) { if (steer(152, 116)) { m.releaseAll(); m.tap(" ", 1); } else m.run(1); }
until(() => hook() === S.kg_turn_hook); m.key("p", true); m.run(30); shot("turn"); m.releaseAll();
console.log(caught ? "done" : "done (key not caught)");
