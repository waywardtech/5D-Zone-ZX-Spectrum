// Headless driver for the 5D ZONE player: run frames, press keys, save PNGs.
// usage from a script:  const H = require('./headless'); const m = H.boot('build/5DZONE.nex'); ...
"use strict";
const fs = require("fs"), path = require("path"), zlib = require("zlib");
global.Z80 = require("../z80.js");
const Next = require("../next.js");

const CRC = new Int32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; return c; });
function crc32(buf) { let c = -1; for (const b of buf) c = CRC[(c ^ b) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; }
function chunk(type, data) {
    const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
    const td = Buffer.concat([Buffer.from(type), data]);
    const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
    return Buffer.concat([len, td, crc]);
}
function png(rgba, w, h, scale) {
    scale = scale || 1;
    const W = w * scale, H = h * scale;
    const raw = Buffer.alloc((W * 3 + 1) * H);
    for (let y = 0; y < H; y++) {
        raw[y * (W * 3 + 1)] = 0;
        for (let x = 0; x < W; x++) {
            const s = ((y / scale | 0) * w + (x / scale | 0)) * 4, d = y * (W * 3 + 1) + 1 + x * 3;
            raw[d] = rgba[s]; raw[d + 1] = rgba[s + 1]; raw[d + 2] = rgba[s + 2];
        }
    }
    const ihdr = Buffer.alloc(13);
    ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4); ihdr[8] = 8; ihdr[9] = 2;
    return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr),
        chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}

function boot(nexPath) {
    const m = new Next();
    m.loadNex(fs.readFileSync(nexPath));
    m.sym = {};
    const symPath = path.join(path.dirname(nexPath), "5dzone.sym");
    if (fs.existsSync(symPath))
        for (const l of fs.readFileSync(symPath, "utf8").split("\n")) {
            const p = l.split(/\s+/);
            if (p[1] === "EQU") m.sym[p[0].replace(":", "")] = parseInt(p[2], 16);
        }
    m.run = n => { for (let i = 0; i < n; i++) m.runFrame(882); };
    m.tap = (k, hold) => { m.key(k, true); m.run(hold || 3); m.key(k, false); m.run(2); };
    m.peek = name => m.cpu.rd(m.sym[name]);
    m.peek16 = name => m.cpu.rd16(m.sym[name]);
    m.shot = (file, scale) => fs.writeFileSync(file, png(m.rgba, 256, 192, scale || 2));
    m.until = (fn, max) => { for (let i = 0; i < (max || 3000); i++) { if (fn()) return i; m.run(1); } throw new Error("until: timeout"); };
    return m;
}

module.exports = { boot, png };
