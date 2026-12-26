// Checks the G key: 3D off (plain grey, the left eye only) and back on.
// usage: node web/test/flat.js [outdir]
"use strict";
const H = require("./headless.js");
const path = require("path"), fs = require("fs");
const ROOT = path.join(__dirname, "..", "..");
const OUT = process.argv[2] || null;
if (OUT) fs.mkdirSync(OUT, { recursive: true });
const boot = () => { const m = H.boot(path.join(ROOT, "build", "5DZONE.nex")); m.run(150); return m; };
const snap = (m, tag) => { if (OUT) m.shot(path.join(OUT, tag + ".png")); };

let ok = true;
const check = (name, pass) => { console.log((pass ? "ok  " : "FAIL") + "  " + name); if (!pass) ok = false; };

const coloured = m => { for (let i = 0; i < m.rgba.length; i += 4) if (m.rgba[i] !== m.rgba[i + 1] || m.rgba[i] !== m.rgba[i + 2]) return true; return false; };
const lit = m => { for (let i = 0; i < m.rgba.length; i += 4) if (m.rgba[i]) return true; return false; };

// two machines in step: one stays in 3D, to compare palettes on the same frame
const a = boot(), b = boot();
check("starts in 3D", coloured(b) && b.peek("flat_mode") === 0);
snap(b, "1_3d");

b.key("g", true); a.run(10); b.run(10);
check("G turns 3D off: every pixel grey, picture still there", !coloured(b) && lit(b));
check("holding G toggles only once", b.peek("flat_mode") === 1);
b.key("g", false); a.run(10); b.run(10);
check("stays in 2D after release", b.peek("flat_mode") === 1 && !coloured(b));
snap(b, "2_2d");

// every palette entry is grey at the level the 3D palette gives the left eye
const pa = a.pal[1], pb = b.pal[1];
let match = true;
for (let i = 0; i < 256; i++) {
    const left = pa[i] >> 6, grey = (left << 6) | (left << 3) | left;
    if (pb[i] !== grey) match = false;
}
check("2D palette is exactly the left eye's levels", match);

b.tap("g"); b.run(5);
check("G again turns 3D back on", b.peek("flat_mode") === 0 && coloured(b));
snap(b, "3_3d_again");

// it works away from the title too, and does not act as a game key
b.tap(" "); b.run(100);
const hook = b.peek16("frame_hook");
b.tap("g"); b.run(5);
check("works past the title", b.peek("flat_mode") === 1 && !coloured(b));
check("G does not advance the game", b.peek16("frame_hook") === hook && b.peek("keys_now") === 0);
snap(b, "4_2d_ingame");

console.log(ok ? "FLAT TOGGLE OK" : "FLAT TOGGLE FAILED");
process.exit(ok ? 0 : 1);
