// fx/reverb.js: the reverb return of the ThreeB3 VAM effects (effects/src/reverb.cpp, Apache-2.0): a predelay, four Schroeder allpass diffusers, then an eight-line feedback delay network closed by a Householder
// reflection, each line damped by one pole and scaled so its own loop loses 60 dB in the requested T60. A return: send in, wet out.
// Same arithmetic as the C++; tests/fx.test.js compares the two.
const BASE = [1433, 1601, 1867, 2053, 2251, 2399, 2617, 2797], DIFFUSER = [142, 107, 379, 277];                      // samples at 44.1 kHz
const MAX_SCALE = 2, DIFFUSION = 0.6, INJECTION = 0.35, WET_TRIM = 0.6, PREDELAY_MAX_S = 0.1, SMOOTH_S = 0.02, SETTLED = 1e-9, TWO_PI = 2 * Math.PI;
const clamp01 = v => v < 0 ? 0 : v > 1 ? 1 : v;
export const reverbT60 = size => 0.4 + 5 * clamp01(size) ** 2;
export const reverbDampingHz = d => 12000 * 0.08 ** clamp01(d);

export class Reverb {
  constructor() { this.params = { size: 0.35, damping: 0.5, predelay: 0.1, level: 0.89, enabled: false }; this.rate = 48000; }

  prepare(rate) {
    this.rate = rate; this.preLen = Math.trunc(PREDELAY_MAX_S * rate) + 2; this.preL = new Float32Array(this.preLen); this.preR = new Float32Array(this.preLen);
    this.diffLen = DIFFUSER.map(d => Math.max(1, Math.trunc(d * rate / 44100))); this.diff = this.diffLen.map(n => new Float32Array(n));
    this.lineLen = BASE.map(b => Math.ceil(b * MAX_SCALE * rate / 44100) + 2); this.line = this.lineLen.map(n => new Float32Array(n)); this.gain = new Float64Array(8); this.gainT = new Float64Array(8); this.reset();
  }

  clearTanks() {
    this.preL.fill(0); this.preR.fill(0); this.prePos = 0; this.diff.forEach(d => d.fill(0)); this.diffPos = [0, 0, 0, 0]; this.line.forEach(l => l.fill(0)); this.linePos = new Array(8).fill(0); this.lineLp = new Float64Array(8);
  }

  updateCoefficients(size, damping) {                                                                                  // each line loses 60 dB in T60 over its own length; both are targets, ramped per sample
    const scale = (0.5 + 1.5 * size) * this.rate / 44100, t60 = reverbT60(size);
    for (let n = 0; n < 8; n++) this.gainT[n] = 10 ** (-3 * BASE[n] * scale / (this.rate * t60));
    this.dampT = Math.exp(-TWO_PI * reverbDampingHz(damping) / this.rate);
  }

  reset() {
    const p = this.params, size = clamp01(p.size); this.updateCoefficients(size, clamp01(p.damping));
    this.size = size; this.predelay = clamp01(p.predelay); this.level = clamp01(p.level); this.damp = this.dampT; this.gain.set(this.gainT); this.clearTanks(); this.cleared = true;
  }

  setParams(p) { Object.assign(this.params, p); }

  static readAt(buf, write, delay) {
    const n = buf.length; let position = write - delay; while (position < 0) position += n;
    const i0 = Math.trunc(position), fr = position - i0, i1 = i0 + 1 === n ? 0 : i0 + 1, y0 = buf[i0];
    return y0 + (buf[i1] - y0) * fr;
  }

  process(left, right, frames = left.length) {
    const p = this.params;
    if (!p.enabled) { if (!this.cleared) { this.clearTanks(); this.cleared = true; } left.fill(0, 0, frames); right.fill(0, 0, frames); return; }
    this.cleared = false;
    const sizeT = clamp01(p.size), dampingT = clamp01(p.damping), preT = clamp01(p.predelay), levelT = clamp01(p.level);
    this.updateCoefficients(sizeT, dampingT);
    let gainsAtTarget = true; for (let n = 0; n < 8; n++) gainsAtTarget = gainsAtTarget && this.gain[n] === this.gainT[n];
    const settled = this.size === sizeT && this.predelay === preT && this.level === levelT && this.damp === this.dampT && gainsAtTarget;
    const ramp = 1 - Math.exp(-1 / (SMOOTH_S * this.rate)), preMax = PREDELAY_MAX_S * this.rate, s = new Float64Array(8), line = this.line, linePos = this.linePos, lineLen = this.lineLen, lineLp = this.lineLp;
    for (let i = 0; i < frames; i++) {
      if (!settled) {
        this.size += (sizeT - this.size) * ramp; if (Math.abs(sizeT - this.size) < SETTLED) this.size = sizeT;
        this.predelay += (preT - this.predelay) * ramp; if (Math.abs(preT - this.predelay) < SETTLED) this.predelay = preT;
        this.level += (levelT - this.level) * ramp; if (Math.abs(levelT - this.level) < SETTLED) this.level = levelT;
        this.damp += (this.dampT - this.damp) * ramp; if (Math.abs(this.dampT - this.damp) < SETTLED) this.damp = this.dampT;
        for (let n = 0; n < 8; n++) { this.gain[n] += (this.gainT[n] - this.gain[n]) * ramp; if (Math.abs(this.gainT[n] - this.gain[n]) < SETTLED) this.gain[n] = this.gainT[n]; }
      }
      const scaleNow = (0.5 + 1.5 * this.size) * this.rate / 44100;
      this.preL[this.prePos] = left[i]; this.preR[this.prePos] = right[i];
      const preN = this.predelay * preMax;
      let x = 0.5 * (Reverb.readAt(this.preL, this.prePos, preN) + Reverb.readAt(this.preR, this.prePos, preN));
      this.prePos = this.prePos + 1 === this.preLen ? 0 : this.prePos + 1; if (!Number.isFinite(x)) x = 0;
      for (let d = 0; d < 4; d++) {                                                                                      // four allpass diffusers in series
        const at = this.diffPos[d], delayed = this.diff[d][at], out = delayed - DIFFUSION * x;
        this.diff[d][at] = x + DIFFUSION * out; this.diffPos[d] = at + 1 === this.diffLen[d] ? 0 : at + 1; x = out;
      }
      let sum = 0;
      for (let n = 0; n < 8; n++) { const y = Reverb.readAt(line[n], linePos[n], BASE[n] * scaleNow); lineLp[n] = y + this.damp * (lineLp[n] - y); s[n] = this.gain[n] * lineLp[n]; sum += s[n]; }
      sum *= 2 / 8;                                                                                                      // the Householder reflection
      for (let n = 0; n < 8; n++) { line[n][linePos[n]] = s[n] - sum + x * INJECTION; linePos[n] = linePos[n] + 1 === lineLen[n] ? 0 : linePos[n] + 1; }
      const out = WET_TRIM * this.level;
      left[i] = (s[0] - s[2] + s[4] - s[6]) * out; right[i] = (s[1] - s[3] + s[5] - s[7]) * out;
    }
  }
}
