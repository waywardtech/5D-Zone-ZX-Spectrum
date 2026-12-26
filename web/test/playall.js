// Bot that plays every route of 5D ZONE in the headless emulator and checks
// that each of the 13 endings is reached.  usage: node web/test/playall.js [outdir]
"use strict";
const H = require("./headless.js");
const path = require("path"), fs = require("fs");
const ROOT = path.join(__dirname, "..", "..");
const OUT = process.argv[2] || null;
if (OUT) fs.mkdirSync(OUT, { recursive: true });
const m = H.boot(path.join(ROOT, "build", "5DZONE.nex"));
const S = m.sym, hook = () => m.peek16("frame_hook");
let shots = 0;
const snap = tag => { if (OUT) m.shot(path.join(OUT, String(++shots).padStart(3, "0") + "_" + tag + ".png")); };

const ROUTES = [
    { name: "THE FLAT EARTH", fly: 0, picks: ["1"] },
    { name: "ATTRIBUTE CLASH", fly: 0, picks: ["2", "1"] },
    { name: "EIGHT BY EIGHT", fly: 0, picks: ["2", "2"] },
    { name: "THE THIRD COLOUR", fly: 0, picks: ["3"] },
    { name: "THE DRIVER", fly: 1, picks: ["1"] },
    { name: "R TAPE LOADING ERROR", fly: 1, picks: ["2", "1"] },
    { name: "THE PAUSE BUTTON", fly: 1, picks: ["2", "2"] },
    { name: "THE TEA TROLLEY", fly: 1, picks: ["3"] },
    { name: "CAN'T TOUCH THIS", fly: 2, picks: ["3"] },
    { name: "ROOM 5D", fly: 2, picks: ["1"], kg: 20 },
    { name: "THE KEYHOLDER", fly: 2, picks: ["2"], kg: 12 },
    { name: "THE BACKER", fly: 2, picks: ["1"], kg: 6 },
    { name: "THE ONE THAT GOT AWAY", fly: 2, picks: ["2"], kg: -1 },
];

function steer(tx, ty) {
    const hx = m.peek("kg_hx"), hy = m.peek("kg_hy");
    m.key("o", tx < hx - 2); m.key("p", tx > hx + 2);
    m.key("q", ty < hy - 2); m.key("a", ty > hy + 2);
    return Math.abs(tx - hx) <= 3 && Math.abs(ty - hy) <= 3;
}

function playRoute(r) {
    const picks = r.picks.slice();
    let ended = -1, guard = 0, kgShot = 0;
    while (ended < 0) {
        if (++guard > 20000) throw new Error(r.name + ": stuck, hook " + hook().toString(16) + " pc " + m.cpu.pc.toString(16));
        const h = hook();
        if (h === S.fly_hook) {
            if (m.peek("fly_in") === 0 && m.peek("fly_out") === 0 && m.peek("fly_cur") === r.fly) { snap("carousel"); m.tap(" "); m.run(10); snap("seize"); }
            else m.run(1);
        } else if (h === S.choice_hook) {
            snap("choice"); m.tap(picks.shift()); m.run(8); snap("chosen");
        } else if (h === S.kg_catch_hook) {
            const secs = m.peek("kg_secs");
            if (kgShot === 0) { snap("keygame"); kgShot = 1; }
            if (r.kg < 0) { m.releaseAll(); m.run(1); continue; }
            const close = steer(m.peek("kg_kx"), m.peek("kg_ky"));
            if (secs <= r.kg && close && m.peek("kg_hot")) { m.releaseAll(); snap("catch"); m.tap(" ", 1); }
            else m.run(1);
        } else if (h === S.kg_lock_hook) {
            if (kgShot === 1) { snap("lock"); kgShot = 2; }
            if (steer(152, 116)) { m.releaseAll(); m.tap(" ", 1); } else m.run(1);
        } else if (h === S.kg_turn_hook) {
            if (kgShot === 2) { snap("turn"); kgShot = 3; }
            m.key("p", true); m.run(1);
        } else if (h === S.cw_hook) {
            // the crawl: hold SPACE to speed it up (snap it on the way)
            if (m.peek16("cw_scroll") >> 8 === 60 && OUT) snap("crawl");
            m.key(" ", true); m.run(1);
        } else if (h === S.tc_hook) {
            m.releaseAll(); m.run(1);
            if (m.peek16("tc_sp") === S.tc_steps + 12) snap("titlecard");
        } else if (h === S.end_hook) {
            m.releaseAll();
            m.run(70); snap("ending");
            ended = m.peek("found_count");
            for (let k = 0; k < 40 && hook() === S.end_hook; k++) { m.tap(" "); m.run(5); }
            m.until(() => hook() !== S.end_hook); m.run(10);
        } else {
            // text, title cards and the title screen: keep pressing SPACE
            m.releaseAll();
            m.tap(" "); m.run(6);
        }
    }
    return ended;
}

const names = [];
let ok = true;
for (const r of ROUTES) {
    const before = m.peek("found_count");
    const t0 = Date.now(), f0 = m.frame;
    const n = playRoute(r);
    const bits = m.peek16("found_bits");
    const gained = n === before + 1;
    console.log((gained ? "ok  " : "FAIL") + "  " + r.name.padEnd(24) + " found=" + n + " bits=" + bits.toString(2).padStart(13, "0") +
        "  " + (m.frame - f0) + " frames (" + ((m.frame - f0) / 50).toFixed(0) + " s), " + (Date.now() - t0) + " ms");
    if (!gained) ok = false;
}
console.log(ok && m.peek("found_count") === 13 ? "ALL 13 ENDINGS REACHED" : "SOME ENDINGS MISSING");
process.exit(ok ? 0 : 1);
