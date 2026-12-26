/*  Z80 / Z80N CPU core for the 5D ZONE player.
 *  Documented + undocumented Z80 instructions (IXH/IXL, SLL, DDCB register
 *  copies, X/Y flags), plus the ZX Spectrum Next extensions the game uses
 *  (NEXTREG, MUL and a handful of other easy Z80N ops).
 *  bus = { read(a), write(a,v), ioRead(port), ioWrite(port,v), nextreg(r,v) }
 */
(function (root) {
"use strict";
var FC = 1, FN = 2, FP = 4, F3 = 8, FH = 16, F5 = 32, FZ = 64, FS = 128;
var SZ53 = new Uint8Array(256), SZ53P = new Uint8Array(256), PAR = new Uint8Array(256);
(function () {
    for (var i = 0; i < 256; i++) {
        var p = i, n = 0;
        while (p) { n ^= p & 1; p >>= 1; }
        PAR[i] = n ? 0 : FP;
        SZ53[i] = (i & (FS | F3 | F5)) | (i ? 0 : FZ);
        SZ53P[i] = SZ53[i] | PAR[i];
    }
})();

function Z80(bus) {
    this.bus = bus;
    this.reset();
}
var P = Z80.prototype;

P.reset = function () {
    this.a = 0xFF; this.f = 0xFF; this.b = 0; this.c = 0; this.d = 0; this.e = 0; this.h = 0; this.l = 0;
    this.a_ = 0; this.f_ = 0; this.b_ = 0; this.c_ = 0; this.d_ = 0; this.e_ = 0; this.h_ = 0; this.l_ = 0;
    this.ix = 0xFFFF; this.iy = 0xFFFF; this.sp = 0xFFFF; this.pc = 0;
    this.i = 0; this.r = 0; this.iff1 = 0; this.iff2 = 0; this.im = 0;
    this.halted = false; this.eiDelay = false; this.t = 0;
};

// ---------------------------------------------------------------- helpers
P.rd = function (a) { return this.bus.read(a & 0xFFFF); };
P.wr = function (a, v) { this.bus.write(a & 0xFFFF, v & 0xFF); };
P.fetch = function () { var v = this.bus.read(this.pc); this.pc = (this.pc + 1) & 0xFFFF; return v; };
P.fetch16 = function () { var lo = this.fetch(); return lo | (this.fetch() << 8); };
P.rd16 = function (a) { return this.rd(a) | (this.rd(a + 1) << 8); };
P.wr16 = function (a, v) { this.wr(a, v & 0xFF); this.wr(a + 1, v >> 8); };
P.push = function (v) { this.sp = (this.sp - 2) & 0xFFFF; this.wr16(this.sp, v); };
P.pop = function () { var v = this.rd16(this.sp); this.sp = (this.sp + 2) & 0xFFFF; return v; };
P.incR = function () { this.r = (this.r & 0x80) | ((this.r + 1) & 0x7F); };
P.bc = function () { return (this.b << 8) | this.c; };
P.de = function () { return (this.d << 8) | this.e; };
P.hl = function () { return (this.h << 8) | this.l; };
P.setBC = function (v) { this.b = (v >> 8) & 0xFF; this.c = v & 0xFF; };
P.setDE = function (v) { this.d = (v >> 8) & 0xFF; this.e = v & 0xFF; };
P.setHL = function (v) { this.h = (v >> 8) & 0xFF; this.l = v & 0xFF; };
P.disp = function () { var d = this.fetch(); return d < 128 ? d : d - 256; };

// index-mode aware accessors: mode 0 = HL, 1 = IX, 2 = IY
P.getXY = function (m) { return m === 0 ? this.hl() : m === 1 ? this.ix : this.iy; };
P.setXY = function (m, v) { v &= 0xFFFF; if (m === 0) this.setHL(v); else if (m === 1) this.ix = v; else this.iy = v; };
P.getR = function (i, m) {
    switch (i) {
        case 0: return this.b; case 1: return this.c; case 2: return this.d; case 3: return this.e;
        case 4: return m === 0 ? this.h : m === 1 ? this.ix >> 8 : this.iy >> 8;
        case 5: return m === 0 ? this.l : m === 1 ? this.ix & 0xFF : this.iy & 0xFF;
        case 7: return this.a;
    }
    throw new Error("getR " + i);
};
P.setR = function (i, v, m) {
    v &= 0xFF;
    switch (i) {
        case 0: this.b = v; return; case 1: this.c = v; return; case 2: this.d = v; return; case 3: this.e = v; return;
        case 4: if (m === 0) this.h = v; else if (m === 1) this.ix = (this.ix & 0xFF) | (v << 8); else this.iy = (this.iy & 0xFF) | (v << 8); return;
        case 5: if (m === 0) this.l = v; else if (m === 1) this.ix = (this.ix & 0xFF00) | v; else this.iy = (this.iy & 0xFF00) | v; return;
        case 7: this.a = v; return;
    }
    throw new Error("setR " + i);
};
P.getRP = function (p, m) {
    switch (p) { case 0: return this.bc(); case 1: return this.de(); case 2: return this.getXY(m); case 3: return this.sp; }
};
P.setRP = function (p, v, m) {
    v &= 0xFFFF;
    switch (p) { case 0: this.setBC(v); break; case 1: this.setDE(v); break; case 2: this.setXY(m, v); break; case 3: this.sp = v; break; }
};
P.getRP2 = function (p, m) { return p === 3 ? (this.a << 8) | this.f : this.getRP(p, m); };
P.setRP2 = function (p, v, m) { if (p === 3) { this.a = (v >> 8) & 0xFF; this.f = v & 0xFF; } else this.setRP(p, v, m); };
P.cond = function (y) {
    var f = this.f;
    switch (y) {
        case 0: return !(f & FZ); case 1: return !!(f & FZ); case 2: return !(f & FC); case 3: return !!(f & FC);
        case 4: return !(f & FP); case 5: return !!(f & FP); case 6: return !(f & FS); case 7: return !!(f & FS);
    }
};

// ---------------------------------------------------------------- ALU
P.alu = function (op, v) {
    var a = this.a, r;
    switch (op) {
        case 0: r = a + v;
            this.f = (r & 0x100 ? FC : 0) | ((a ^ v ^ r) & FH) | (((a ^ ~v) & (a ^ r) & 0x80) ? FP : 0) | SZ53[r & 0xFF];
            this.a = r & 0xFF; return;
        case 1: r = a + v + (this.f & FC);
            this.f = (r & 0x100 ? FC : 0) | ((a ^ v ^ r) & FH) | (((a ^ ~v) & (a ^ r) & 0x80) ? FP : 0) | SZ53[r & 0xFF];
            this.a = r & 0xFF; return;
        case 2: r = a - v;
            this.f = FN | (r & 0x100 ? FC : 0) | ((a ^ v ^ r) & FH) | (((a ^ v) & (a ^ r) & 0x80) ? FP : 0) | SZ53[r & 0xFF];
            this.a = r & 0xFF; return;
        case 3: r = a - v - (this.f & FC);
            this.f = FN | (r & 0x100 ? FC : 0) | ((a ^ v ^ r) & FH) | (((a ^ v) & (a ^ r) & 0x80) ? FP : 0) | SZ53[r & 0xFF];
            this.a = r & 0xFF; return;
        case 4: this.a = a & v; this.f = SZ53P[this.a] | FH; return;
        case 5: this.a = a ^ v; this.f = SZ53P[this.a]; return;
        case 6: this.a = a | v; this.f = SZ53P[this.a]; return;
        case 7: r = a - v;
            this.f = FN | (r & 0x100 ? FC : 0) | ((a ^ v ^ r) & FH) | (((a ^ v) & (a ^ r) & 0x80) ? FP : 0) |
                (r & 0xFF ? 0 : FZ) | (r & FS) | (v & (F3 | F5));
            return;
    }
};
P.inc8 = function (v) {
    var r = (v + 1) & 0xFF;
    this.f = (this.f & FC) | (r === 0x80 ? FP : 0) | ((r & 0x0F) === 0 ? FH : 0) | SZ53[r];
    return r;
};
P.dec8 = function (v) {
    var r = (v - 1) & 0xFF;
    this.f = (this.f & FC) | FN | (v === 0x80 ? FP : 0) | ((v & 0x0F) === 0 ? FH : 0) | SZ53[r];
    return r;
};
P.add16 = function (x, y) {
    var r = x + y;
    this.f = (this.f & (FS | FZ | FP)) | ((r >> 16) & FC) | (((x ^ y ^ r) >> 8) & FH) | ((r >> 8) & (F3 | F5));
    return r & 0xFFFF;
};
P.adc16 = function (v) {
    var x = this.hl(), r = x + v + (this.f & FC);
    this.f = ((r >> 16) & FC) | (((x ^ ~v) & (x ^ r) & 0x8000) ? FP : 0) | (((x ^ v ^ r) >> 8) & FH) |
        ((r & 0xFFFF) ? 0 : FZ) | ((r >> 8) & (FS | F3 | F5));
    this.setHL(r);
};
P.sbc16 = function (v) {
    var x = this.hl(), r = x - v - (this.f & FC);
    this.f = FN | ((r >> 16) & FC) | (((x ^ v) & (x ^ r) & 0x8000) ? FP : 0) | (((x ^ v ^ r) >> 8) & FH) |
        ((r & 0xFFFF) ? 0 : FZ) | ((r >> 8) & (FS | F3 | F5));
    this.setHL(r);
};
P.rot = function (op, v) {
    var c, r;
    switch (op) {
        case 0: c = v >> 7; r = ((v << 1) | c) & 0xFF; break;            // RLC
        case 1: c = v & 1; r = (v >> 1) | (c << 7); break;               // RRC
        case 2: c = v >> 7; r = ((v << 1) | (this.f & FC)) & 0xFF; break; // RL
        case 3: c = v & 1; r = (v >> 1) | ((this.f & FC) << 7); break;    // RR
        case 4: c = v >> 7; r = (v << 1) & 0xFF; break;                   // SLA
        case 5: c = v & 1; r = (v >> 1) | (v & 0x80); break;              // SRA
        case 6: c = v >> 7; r = ((v << 1) | 1) & 0xFF; break;             // SLL
        case 7: c = v & 1; r = v >> 1; break;                             // SRL
    }
    this.f = SZ53P[r] | c;
    return r;
};
P.bit = function (n, v, xy) {
    var m = v & (1 << n);
    this.f = (this.f & FC) | FH | (xy & (F3 | F5)) | (m ? (m & FS) : (FZ | FP));
};
P.daa = function () {
    var a = this.a, f = this.f, add = 0, c = f & FC;
    if ((f & FH) || (a & 0x0F) > 9) add = 6;
    if (c || a > 0x99) { add |= 0x60; c = FC; }
    var r;
    if (f & FN) { r = (a - add) & 0xFF; } else { r = (a + add) & 0xFF; }
    this.f = (f & FN) | c | ((a ^ r) & FH) | SZ53P[r];
    this.a = r;
};

// ---------------------------------------------------------------- interrupts
P.interrupt = function (vector) {
    if (!this.iff1 || this.eiDelay) return false;
    this.halted = false;
    this.iff1 = this.iff2 = 0;
    this.incR();
    if (this.im === 2) {
        this.push(this.pc);
        this.pc = this.rd16((this.i << 8) | (vector & 0xFF));
        this.t += 19;
    } else {
        this.push(this.pc);
        this.pc = 0x38;
        this.t += 13;
    }
    return true;
};

// ---------------------------------------------------------------- execute one instruction
P.step = function () {
    this.eiDelay = false;
    if (this.halted) { this.t += 4; this.incR(); return; }
    var op = this.fetch();
    this.incR();
    this.exec(op, 0);
};

P.exec = function (op, m) {
    var x = op >> 6, y = (op >> 3) & 7, z = op & 7, p = y >> 1, q = y & 1, v, a, d, t;
    var xt = m ? 4 : 0;    // extra cycles for an index prefix
    switch (x) {
    case 0:
        switch (z) {
        case 0:
            switch (y) {
                case 0: this.t += 4; return;
                case 1: t = this.a; this.a = this.a_; this.a_ = t; t = this.f; this.f = this.f_; this.f_ = t; this.t += 4; return;
                case 2: d = this.disp(); this.b = (this.b - 1) & 0xFF;
                    if (this.b) { this.pc = (this.pc + d) & 0xFFFF; this.t += 13; } else this.t += 8; return;
                case 3: d = this.disp(); this.pc = (this.pc + d) & 0xFFFF; this.t += 12; return;
                default: d = this.disp();
                    if (this.cond(y - 4)) { this.pc = (this.pc + d) & 0xFFFF; this.t += 12; } else this.t += 7; return;
            }
        case 1:
            if (q === 0) { this.setRP(p, this.fetch16(), m); this.t += 10 + xt; }
            else { this.setXY(m, this.add16(this.getXY(m), this.getRP(p, m))); this.t += 11 + xt; }
            return;
        case 2:
            switch (y) {
                case 0: this.wr(this.bc(), this.a); this.t += 7; return;
                case 1: this.a = this.rd(this.bc()); this.t += 7; return;
                case 2: this.wr(this.de(), this.a); this.t += 7; return;
                case 3: this.a = this.rd(this.de()); this.t += 7; return;
                case 4: this.wr16(this.fetch16(), this.getXY(m)); this.t += 16 + xt; return;
                case 5: this.setXY(m, this.rd16(this.fetch16())); this.t += 16 + xt; return;
                case 6: this.wr(this.fetch16(), this.a); this.t += 13; return;
                case 7: this.a = this.rd(this.fetch16()); this.t += 13; return;
            }
        case 3:
            this.setRP(p, this.getRP(p, m) + (q ? -1 : 1), m); this.t += 6 + xt; return;
        case 4: case 5:
            if (y === 6) {
                a = m ? (this.getXY(m) + this.disp()) & 0xFFFF : this.hl();
                v = this.rd(a); this.wr(a, z === 4 ? this.inc8(v) : this.dec8(v)); this.t += m ? 23 : 11;
            } else {
                v = this.getR(y, m); this.setR(y, z === 4 ? this.inc8(v) : this.dec8(v), m); this.t += 4 + xt;
            }
            return;
        case 6:
            if (y === 6) {
                if (m) { a = (this.getXY(m) + this.disp()) & 0xFFFF; this.wr(a, this.fetch()); this.t += 19; }
                else { this.wr(this.hl(), this.fetch()); this.t += 10; }
            } else { this.setR(y, this.fetch(), m); this.t += 7 + xt; }
            return;
        case 7:
            switch (y) {
                case 0: a = this.a; this.a = ((a << 1) | (a >> 7)) & 0xFF; this.f = (this.f & (FS | FZ | FP)) | (this.a & (F3 | F5 | FC)); break;
                case 1: a = this.a; this.a = (a >> 1) | ((a & 1) << 7); this.f = (this.f & (FS | FZ | FP)) | (this.a & (F3 | F5)) | (a & 1); break;
                case 2: a = this.a; this.a = ((a << 1) | (this.f & FC)) & 0xFF; this.f = (this.f & (FS | FZ | FP)) | (this.a & (F3 | F5)) | (a >> 7); break;
                case 3: a = this.a; this.a = (a >> 1) | ((this.f & FC) << 7); this.f = (this.f & (FS | FZ | FP)) | (this.a & (F3 | F5)) | (a & 1); break;
                case 4: this.daa(); break;
                case 5: this.a ^= 0xFF; this.f = (this.f & (FS | FZ | FP | FC)) | FH | FN | (this.a & (F3 | F5)); break;
                case 6: this.f = (this.f & (FS | FZ | FP)) | FC | (this.a & (F3 | F5)); break;
                case 7: this.f = (this.f & (FS | FZ | FP)) | ((this.f & FC) ? FH : FC) | (this.a & (F3 | F5)); break;
            }
            this.t += 4; return;
        }
        return;
    case 1:
        if (op === 0x76) { this.halted = true; this.t += 4; return; }
        if (y === 6) {
            a = m ? (this.getXY(m) + this.disp()) & 0xFFFF : this.hl();
            this.wr(a, this.getR(z, 0)); this.t += m ? 19 : 7;
        } else if (z === 6) {
            a = m ? (this.getXY(m) + this.disp()) & 0xFFFF : this.hl();
            this.setR(y, this.rd(a), 0); this.t += m ? 19 : 7;
        } else { this.setR(y, this.getR(z, m), m); this.t += 4 + xt; }
        return;
    case 2:
        if (z === 6) {
            a = m ? (this.getXY(m) + this.disp()) & 0xFFFF : this.hl();
            this.alu(y, this.rd(a)); this.t += m ? 19 : 7;
        } else { this.alu(y, this.getR(z, m)); this.t += 4 + xt; }
        return;
    case 3:
        switch (z) {
        case 0: if (this.cond(y)) { this.pc = this.pop(); this.t += 11; } else this.t += 5; return;
        case 1:
            if (q === 0) { this.setRP2(p, this.pop(), m); this.t += 10 + xt; return; }
            switch (p) {
                case 0: this.pc = this.pop(); this.t += 10; return;
                case 1:
                    t = this.b; this.b = this.b_; this.b_ = t; t = this.c; this.c = this.c_; this.c_ = t;
                    t = this.d; this.d = this.d_; this.d_ = t; t = this.e; this.e = this.e_; this.e_ = t;
                    t = this.h; this.h = this.h_; this.h_ = t; t = this.l; this.l = this.l_; this.l_ = t;
                    this.t += 4; return;
                case 2: this.pc = this.getXY(m); this.t += 4 + xt; return;
                case 3: this.sp = this.getXY(m); this.t += 6 + xt; return;
            }
            return;
        case 2: a = this.fetch16(); if (this.cond(y)) this.pc = a; this.t += 10; return;
        case 3:
            switch (y) {
                case 0: this.pc = this.fetch16(); this.t += 10; return;
                case 1: if (m) this.execIdxCB(m); else this.execCB(); return;
                case 2: v = this.fetch(); this.bus.ioWrite((this.a << 8) | v, this.a); this.t += 11; return;
                case 3: v = this.fetch(); this.a = this.bus.ioRead((this.a << 8) | v); this.t += 11; return;
                case 4: v = this.rd16(this.sp); this.wr16(this.sp, this.getXY(m)); this.setXY(m, v); this.t += 19 + xt; return;
                case 5: v = this.de(); this.setDE(this.hl()); this.setHL(v); this.t += 4; return;
                case 6: this.iff1 = this.iff2 = 0; this.t += 4; return;
                case 7: this.iff1 = this.iff2 = 1; this.eiDelay = true; this.t += 4; return;
            }
            return;
        case 4: a = this.fetch16(); if (this.cond(y)) { this.push(this.pc); this.pc = a; this.t += 17; } else this.t += 10; return;
        case 5:
            if (q === 0) { this.push(this.getRP2(p, m)); this.t += 11 + xt; return; }
            switch (p) {
                case 0: a = this.fetch16(); this.push(this.pc); this.pc = a; this.t += 17; return;
                case 1: case 3: {
                    // DD / FD prefix: the next opcode uses IX / IY
                    var nm = p === 1 ? 1 : 2, nop = this.fetch();
                    this.incR();
                    if (nop === 0xDD || nop === 0xFD || nop === 0xED) { this.t += 4; this.pc = (this.pc - 1) & 0xFFFF; return; }
                    this.exec(nop, nm); return;
                }
                case 2: this.execED(); return;
            }
            return;
        case 6: this.alu(y, this.fetch()); this.t += 7; return;
        case 7: this.push(this.pc); this.pc = y * 8; this.t += 11; return;
        }
    }
};

P.execCB = function () {
    var op = this.fetch(); this.incR();
    var x = op >> 6, y = (op >> 3) & 7, z = op & 7, v, a;
    if (z === 6) {
        a = this.hl(); v = this.rd(a);
        if (x === 0) { this.wr(a, this.rot(y, v)); this.t += 15; }
        else if (x === 1) { this.bit(y, v, a >> 8); this.t += 12; }
        else if (x === 2) { this.wr(a, v & ~(1 << y)); this.t += 15; }
        else { this.wr(a, v | (1 << y)); this.t += 15; }
        return;
    }
    v = this.getR(z, 0);
    if (x === 0) this.setR(z, this.rot(y, v), 0);
    else if (x === 1) this.bit(y, v, v);
    else if (x === 2) this.setR(z, v & ~(1 << y), 0);
    else this.setR(z, v | (1 << y), 0);
    this.t += 8;
};

P.execIdxCB = function (m) {
    var a = (this.getXY(m) + this.disp()) & 0xFFFF;
    var op = this.fetch();
    var x = op >> 6, y = (op >> 3) & 7, z = op & 7, v = this.rd(a), r;
    if (x === 1) { this.bit(y, v, a >> 8); this.t += 20; return; }
    if (x === 0) r = this.rot(y, v);
    else if (x === 2) r = v & ~(1 << y);
    else r = v | (1 << y);
    this.wr(a, r);
    if (z !== 6) this.setR(z, r, 0);
    this.t += 23;
};

P.execED = function () {
    var op = this.fetch(); this.incR();
    var x = op >> 6, y = (op >> 3) & 7, z = op & 7, p = y >> 1, q = y & 1, v, a, n, bc, hl, de;
    // ---- Z80N extensions
    switch (op) {
        case 0x91: n = this.fetch(); v = this.fetch(); this.bus.nextreg(n, v); this.t += 20; return;
        case 0x92: n = this.fetch(); this.bus.nextreg(n, this.a); this.t += 17; return;
        case 0x30: v = this.d * this.e; this.setDE(v); this.t += 8; return;
        case 0x23: this.a = ((this.a << 4) | (this.a >> 4)) & 0xFF; this.t += 8; return;
        case 0x24: v = this.a, n = 0; for (a = 0; a < 8; a++) { n = (n << 1) | (v & 1); v >>= 1; } this.a = n; this.t += 8; return;
        case 0x27: v = this.fetch(); this.f = SZ53P[this.a & v] | FH; this.t += 11; return;
        case 0x31: this.setHL(this.hl() + this.a); this.t += 8; return;
        case 0x32: this.setDE(this.de() + this.a); this.t += 8; return;
        case 0x33: this.setBC(this.bc() + this.a); this.t += 8; return;
        case 0x34: this.setHL(this.hl() + this.fetch16()); this.t += 16; return;
        case 0x35: this.setDE(this.de() + this.fetch16()); this.t += 16; return;
        case 0x36: this.setBC(this.bc() + this.fetch16()); this.t += 16; return;
        case 0x8A: v = this.fetch(); n = this.fetch(); this.push((v << 8) | n); this.t += 23; return;
    }
    if (x === 1) {
        switch (z) {
        case 0: v = this.bus.ioRead(this.bc()); if (y !== 6) this.setR(y, v, 0); this.f = (this.f & FC) | SZ53P[v]; this.t += 12; return;
        case 1: this.bus.ioWrite(this.bc(), y === 6 ? 0 : this.getR(y, 0)); this.t += 12; return;
        case 2: if (q === 0) this.sbc16(this.getRP(p, 0)); else this.adc16(this.getRP(p, 0)); this.t += 15; return;
        case 3: a = this.fetch16();
            if (q === 0) this.wr16(a, this.getRP(p, 0)); else this.setRP(p, this.rd16(a), 0);
            this.t += 20; return;
        case 4: v = this.a; this.a = 0; this.alu(2, v); this.t += 8; return;
        case 5: this.pc = this.pop(); this.iff1 = this.iff2; this.t += 14; return;
        case 6: this.im = [0, 0, 1, 2, 0, 0, 1, 2][y]; this.t += 8; return;
        case 7:
            switch (y) {
                case 0: this.i = this.a; this.t += 9; return;
                case 1: this.r = this.a; this.t += 9; return;
                case 2: this.a = this.i; this.f = (this.f & FC) | SZ53[this.a] | (this.iff2 ? FP : 0); this.t += 9; return;
                case 3: this.a = this.r; this.f = (this.f & FC) | SZ53[this.a] | (this.iff2 ? FP : 0); this.t += 9; return;
                case 4: // RRD
                    a = this.hl(); v = this.rd(a);
                    this.wr(a, ((this.a << 4) | (v >> 4)) & 0xFF);
                    this.a = (this.a & 0xF0) | (v & 0x0F);
                    this.f = (this.f & FC) | SZ53P[this.a]; this.t += 18; return;
                case 5: // RLD
                    a = this.hl(); v = this.rd(a);
                    this.wr(a, ((v << 4) | (this.a & 0x0F)) & 0xFF);
                    this.a = (this.a & 0xF0) | (v >> 4);
                    this.f = (this.f & FC) | SZ53P[this.a]; this.t += 18; return;
                default: this.t += 8; return;
            }
        }
    }
    if (x === 2 && z <= 3 && y >= 4) {
        var inc = (y & 1) ? -1 : 1, rep = y >= 6;
        switch (z) {
        case 0: // LDI LDD LDIR LDDR
            v = this.rd(this.hl()); this.wr(this.de(), v);
            this.setHL(this.hl() + inc); this.setDE(this.de() + inc);
            bc = (this.bc() - 1) & 0xFFFF; this.setBC(bc);
            n = (v + this.a) & 0xFF;
            this.f = (this.f & (FS | FZ | FC)) | (bc ? FP : 0) | (n & F3) | ((n & 2) ? F5 : 0);
            if (rep && bc) { this.pc = (this.pc - 2) & 0xFFFF; this.t += 21; } else this.t += 16;
            return;
        case 1: // CPI CPD CPIR CPDR
            v = this.rd(this.hl()); n = (this.a - v) & 0xFF;
            this.setHL(this.hl() + inc);
            bc = (this.bc() - 1) & 0xFFFF; this.setBC(bc);
            var hf = (this.a ^ v ^ n) & FH;
            var nn = (n - (hf ? 1 : 0)) & 0xFF;
            this.f = (this.f & FC) | FN | hf | (bc ? FP : 0) | (n ? 0 : FZ) | (n & FS) | (nn & F3) | ((nn & 2) ? F5 : 0);
            if (rep && bc && n) { this.pc = (this.pc - 2) & 0xFFFF; this.t += 21; } else this.t += 16;
            return;
        case 2: // INI IND INIR INDR
            v = this.bus.ioRead(this.bc()); this.wr(this.hl(), v);
            this.setHL(this.hl() + inc); this.b = (this.b - 1) & 0xFF;
            this.f = SZ53[this.b] | FN;
            if (rep && this.b) { this.pc = (this.pc - 2) & 0xFFFF; this.t += 21; } else this.t += 16;
            return;
        case 3: // OUTI OUTD OTIR OTDR
            v = this.rd(this.hl()); this.b = (this.b - 1) & 0xFF;
            this.bus.ioWrite(this.bc(), v);
            this.setHL(this.hl() + inc);
            this.f = SZ53[this.b] | FN;
            if (rep && this.b) { this.pc = (this.pc - 2) & 0xFFFF; this.t += 21; } else this.t += 16;
            return;
        }
    }
    this.t += 8; // undefined ED opcode: NOP
};

root.Z80 = Z80;
if (typeof module !== "undefined" && module.exports) module.exports = Z80;
})(typeof window !== "undefined" ? window : globalThis);
