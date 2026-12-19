/*  A small ZX Spectrum Next machine: just enough of the Next for 5D ZONE.
 *  - 2 MB RAM in 8K pages, MMU slots (NextRegs 0x50-0x57)
 *  - Layer 2 256x192x8 display with its 9-bit palette
 *  - NEXTREG ports 0x243B/0x253B, turbo (0x07), Layer 2 port 0x123B
 *  - keyboard on port 0xFE, three AY chips (TurboSound) on 0xFFFD/0xBFFD
 *  - IM2 interrupts at 50 Hz, .nex loader
 */
(function (root) {
"use strict";
var Z80 = root.Z80 || (typeof require !== "undefined" ? require("./z80.js") : null);

// ---------------------------------------------------------------- AY-3-8912
var AY_VOL = [0, 0.0106, 0.0150, 0.0222, 0.0320, 0.0466, 0.0665, 0.1039,
              0.1237, 0.1986, 0.2803, 0.3548, 0.4702, 0.6030, 0.7530, 1.0];

function AY() { this.reset(); }
AY.prototype.reset = function () {
    this.regs = new Uint8Array(16);
    this.regs[7] = 0xFF;
    this.sel = 0;
    this.tcnt = [0, 0, 0]; this.tout = [0, 0, 0];
    this.ncnt = 0; this.nlfsr = 1; this.nout = 0; this.npre = 0;
    this.ecnt = 0; this.evol = 0; this.edir = 1; this.ehold = true;
};
AY.prototype.write = function (v) {
    var r = this.sel;
    if (r > 15) return;
    var masks = [0xFF, 0x0F, 0xFF, 0x0F, 0xFF, 0x0F, 0x1F, 0xFF, 0x1F, 0x1F, 0x1F, 0xFF, 0xFF, 0x0F, 0xFF, 0xFF];
    this.regs[r] = v & masks[r];
    if (r === 13) {
        this.ecnt = 0; this.ehold = false;
        if (v & 4) { this.evol = 0; this.edir = 1; } else { this.evol = 15; this.edir = -1; }
    }
};
// advance one tick of clock/8 and return the three channel levels (0..1)
AY.prototype.tick = function (out) {
    var R = this.regs, ch, per;
    for (ch = 0; ch < 3; ch++) {
        per = R[ch * 2] | (R[ch * 2 + 1] << 8);
        if (per < 1) per = 1;
        if (++this.tcnt[ch] >= per) { this.tcnt[ch] = 0; this.tout[ch] ^= 1; }
    }
    this.npre ^= 1;
    if (this.npre) {
        per = R[6] || 1;
        if (++this.ncnt >= per) {
            this.ncnt = 0;
            var bit = (this.nlfsr ^ (this.nlfsr >> 3)) & 1;
            this.nlfsr = (this.nlfsr >> 1) | (bit << 16);
            this.nout = this.nlfsr & 1;
        }
    }
    // envelope: one step every 2*EP ticks
    per = (R[11] | (R[12] << 8)) || 1;
    if (!this.ehold && ++this.ecnt >= per * 2) {
        this.ecnt = 0;
        var v = this.evol + this.edir, s = R[13];
        if (v < 0 || v > 15) {
            if (!(s & 8)) { v = 0; this.ehold = true; }
            else if (s & 1) { v = ((this.edir > 0) !== !!(s & 2)) ? 15 : 0; this.ehold = true; }
            else if (s & 2) { this.edir = -this.edir; v = this.edir > 0 ? 0 : 15; }
            else v = this.edir > 0 ? 0 : 15;
        }
        this.evol = v;
    }
    var mix = R[7];
    for (ch = 0; ch < 3; ch++) {
        var on = (this.tout[ch] | ((mix >> ch) & 1)) & (this.nout | ((mix >> (ch + 3)) & 1));
        var vr = R[8 + ch];
        var lev = (vr & 0x10) ? this.evol : (vr & 15);
        out[ch] = on ? AY_VOL[lev] : 0;
    }
};

// ---------------------------------------------------------------- the machine
var KEYROWS = [
    ["Shift", "z", "x", "c", "v"],
    ["a", "s", "d", "f", "g"],
    ["q", "w", "e", "r", "t"],
    ["1", "2", "3", "4", "5"],
    ["0", "9", "8", "7", "6"],
    ["p", "o", "i", "u", "y"],
    ["Enter", "l", "k", "j", "h"],
    [" ", "Sym", "m", "n", "b"]
];
var KEYPOS = {};
KEYROWS.forEach(function (row, r) { row.forEach(function (k, b) { KEYPOS[k] = [r, b]; }); });

function Next() {
    this.mem = new Uint8Array(256 * 8192);
    this.mmu = new Uint8Array([0xFF, 0xFF, 10, 11, 4, 5, 0, 1]);
    this.nr = new Uint8Array(256);
    this.pal = [];
    for (var i = 0; i < 8; i++) this.pal.push(new Uint16Array(256));
    this.palIdx = 0; this.pal9 = -1;
    this.nrSel = 0;
    this.l2ctrl = 0;
    this.border = 0;
    this.keys = new Uint8Array(8).fill(0x1F);
    this.ay = [new AY(), new AY(), new AY()];
    this.ayCur = 0;
    this.frame = 0;
    this.rgba = new Uint8ClampedArray(256 * 192 * 4);
    this.sampleRate = 44100;
    this.audioL = null; this.audioR = null;
    this.ayAcc = 0;
    this.chv = [0, 0, 0];
    this.dcL = 0; this.dcR = 0;
    this.writeHook = null;
    var self = this;
    this.cpu = new Z80({
        read: function (a) { var p = self.mmu[a >> 13]; return p === 0xFF ? 0xFF : self.mem[(p << 13) | (a & 0x1FFF)]; },
        write: function (a, v) {
            var p = self.mmu[a >> 13];
            if (p === 0xFF || (a < 0x4000 && p === 0xFF)) return;
            var o = (p << 13) | (a & 0x1FFF);
            if (self.writeHook) self.writeHook(o, v, a);
            self.mem[o] = v;
        },
        ioRead: function (port) { return self.ioRead(port); },
        ioWrite: function (port, v) { self.ioWrite(port, v); },
        nextreg: function (r, v) { self.nextreg(r, v); }
    });
    this.nr[0x43] = 0;
}
var N = Next.prototype;

N.nextreg = function (r, v) {
    this.nr[r] = v;
    if (r >= 0x50 && r <= 0x57) { this.mmu[r - 0x50] = v; return; }
    switch (r) {
        case 0x40: this.palIdx = v; this.pal9 = -1; break;
        case 0x41: {
            var b9 = (v << 1) | ((v & 3) ? 1 : 0);
            this.pal[(this.nr[0x43] >> 4) & 7][this.palIdx] = b9;
            if (!(this.nr[0x43] & 0x80)) this.palIdx = (this.palIdx + 1) & 0xFF;
            this.pal9 = -1; break;
        }
        case 0x44:
            if (this.pal9 < 0) this.pal9 = v;
            else {
                this.pal[(this.nr[0x43] >> 4) & 7][this.palIdx] = (this.pal9 << 1) | (v & 1);
                if (!(this.nr[0x43] & 0x80)) this.palIdx = (this.palIdx + 1) & 0xFF;
                this.pal9 = -1;
            }
            break;
        case 0x43: this.pal9 = -1; break;
    }
};

N.ioWrite = function (port, v) {
    if ((port & 1) === 0) { this.border = v & 7; }
    if (port === 0x123B) { this.l2ctrl = v; return; }
    if (port === 0x243B) { this.nrSel = v; return; }
    if (port === 0x253B) { this.nextreg(this.nrSel, v); return; }
    if ((port & 0xC002) === 0xC000) {          // 0xFFFD
        if ((v & 0x9C) === 0x9C) {
            var s = v & 3;
            this.ayCur = s === 3 ? 0 : s === 2 ? 1 : s === 1 ? 2 : this.ayCur;
        } else this.ay[this.ayCur].sel = v;
        return;
    }
    if ((port & 0xC002) === 0x8000) {          // 0xBFFD
        this.ay[this.ayCur].write(v);
    }
};

N.ioRead = function (port) {
    if ((port & 1) === 0) {
        var hi = port >> 8, v = 0x1F;
        for (var r = 0; r < 8; r++) if (!(hi & (1 << r))) v &= this.keys[r];
        return v | 0xE0;
    }
    if ((port & 0xC002) === 0xC000) { var ay = this.ay[this.ayCur]; return ay.sel < 16 ? ay.regs[ay.sel] : 0xFF; }
    if (port === 0x253B) return this.nr[this.nrSel];
    if (port === 0x243B) return this.nrSel;
    if (port === 0x123B) return this.l2ctrl;
    return 0xFF;
};

N.key = function (name, down) {
    var k = KEYPOS[name];
    if (!k) return;
    if (down) this.keys[k[0]] &= ~(1 << k[1]); else this.keys[k[0]] |= (1 << k[1]);
};
N.releaseAll = function () { this.keys.fill(0x1F); };

N.loadNex = function (buf) {
    var u8 = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
    var magic = String.fromCharCode(u8[0], u8[1], u8[2], u8[3]);
    if (magic !== "Next") throw new Error("not a .nex file");
    var screens = u8[10], sp = u8[12] | (u8[13] << 8), pc = u8[14] | (u8[15] << 8);
    var entryBank = u8[139];
    var off = 512;
    if (screens && !(screens & 0x80) && (screens & 0x01)) off += 512;  // palette
    if (screens & 0x01) off += 49152;
    if (screens & 0x02) off += 6912;
    var order = [5, 2, 0, 1, 3, 4];
    for (var b = 6; b < 112; b++) order.push(b);
    for (var i = 0; i < order.length; i++) {
        var bank = order[i];
        if (u8[18 + bank]) {
            this.mem.set(u8.subarray(off, off + 16384), bank * 16384);
            off += 16384;
        }
    }
    this.mmu.set([0xFF, 0xFF, 10, 11, 4, 5, entryBank * 2, entryBank * 2 + 1]);
    this.border = u8[11] & 7;
    this.cpu.reset();
    this.cpu.sp = sp; this.cpu.pc = pc;
    this.nr[0x12] = 8; this.nr[0x07] = 0;
    this.frame = 0;
};

// run one 50 Hz frame; fills this.rgba and (optionally) audio buffers
N.runFrame = function (nsamples) {
    var cpu = this.cpu;
    var mult = 1 << (this.nr[0x07] & 3);
    var T = 70000 * mult, intEnd = 32 * mult;
    var aySteps = 1750000 / 8 / 50;          // AY ticks per frame
    var tickAt = 0, tickDone = 0;
    // the interrupt is held low at the start of the frame
    cpu.interrupt(0xFF);
    while (cpu.t < T) {
        if (cpu.halted) {
            if (cpu.t < intEnd && cpu.iff1) { cpu.interrupt(0xFF); continue; }
            cpu.t = T; break;
        }
        cpu.step();
        if (cpu.t < intEnd && cpu.iff1 && !cpu.eiDelay) cpu.interrupt(0xFF);
    }
    cpu.t -= T;
    this.frame++;
    this.render();
    if (nsamples) this.genAudio(nsamples);
};

N.render = function () {
    var out = this.rgba;
    if (!(this.l2ctrl & 2)) { for (var j = 0; j < out.length; j += 4) { out[j] = out[j + 1] = out[j + 2] = 0; out[j + 3] = 255; } return; }
    var pal = this.pal[(this.nr[0x43] & 4) ? 5 : 1];
    var lut = this.lut || (this.lut = new Uint32Array(256));
    var c8 = [0, 36, 73, 109, 146, 182, 219, 255];
    for (var i = 0; i < 256; i++) {
        var p = pal[i];
        var r = c8[(p >> 6) & 7], g = c8[(p >> 3) & 7], b = c8[p & 7];
        lut[i] = (255 << 24) | (b << 16) | (g << 8) | r;   // little-endian RGBA
    }
    var base = (this.nr[0x12] * 2) << 13;
    var o32 = new Uint32Array(out.buffer);
    var mem = this.mem;
    for (var k = 0; k < 49152; k++) o32[k] = lut[mem[base + k]];
};

N.genAudio = function (n) {
    if (!this.audioL || this.audioL.length !== n) { this.audioL = new Float32Array(n); this.audioR = new Float32Array(n); }
    var L = this.audioL, R = this.audioR, ay = this.ay, ch = this.chv;
    var ticksPerSample = 1750000 / 8 / this.sampleRate;
    var acc = this.ayAcc;
    // ABC stereo: A left, B centre, C right
    for (var i = 0; i < n; i++) {
        acc += ticksPerSample;
        var cnt = 0, sl = 0, sr = 0;
        while (acc >= 1) {
            acc -= 1; cnt++;
            for (var c = 0; c < 3; c++) {
                ay[c].tick(ch);
                sl += ch[0] * 0.8 + ch[1] * 0.5 + ch[2] * 0.2;
                sr += ch[0] * 0.2 + ch[1] * 0.5 + ch[2] * 0.8;
            }
        }
        if (cnt) { sl /= cnt; sr /= cnt; }
        // DC blocker
        this.dcL += (sl - this.dcL) * 0.002; this.dcR += (sr - this.dcR) * 0.002;
        L[i] = (sl - this.dcL) * 0.35; R[i] = (sr - this.dcR) * 0.35;
    }
    this.ayAcc = acc;
};

Next.AY = AY;
Next.KEYROWS = KEYROWS;
root.Next = Next;
if (typeof module !== "undefined" && module.exports) module.exports = Next;
})(typeof window !== "undefined" ? window : globalThis);
