// distortion.js: exact port of ThreeB3's PedalDrive + 4x polyphase Oversampler (threeb3_fx: pedal_drive.cpp, oversampler.cpp).
// Five pedal personalities in volts of J6 (9 V battery rail = 4.5 V, silicon diode drop = 0.6 V):
//   0 TS808, 1 RAT (Hard Acid), 2 Big Muff, 3 Hollow Clip (DS-1), 4 Studio Clip.
// tests/fx.test.js checks all five types against the C++ reference to <-100 dB.
const PI = Math.PI, RAIL = 4.5, DIODE = 0.6, OS = 4;
const clamp01 = v => (v < 0 ? 0 : v > 1 ? 1 : v);
const pole = (hz, rate) => Math.exp(-2 * PI * hz / rate);
const taperA = x => (Math.pow(10, 2 * x) - 1) / 99;
const sinc = u => (Math.abs(u) < 1e-12 ? 1 : Math.fround(Math.sin(PI * u) / (PI * u)));

function softRail(v, rail, p) {
  const x = Math.abs(v / rail), x2 = x * x;
  const root = p === 8 ? Math.sqrt(Math.sqrt(Math.sqrt(1 + (x2 * x2) * (x2 * x2)))) : Math.cbrt(Math.sqrt(1 + x2 * x2 * x2));
  return v / root;
}
const diodesToGround = (v, vd) => { const x = v / vd; return vd * x / Math.pow(1 + Math.pow(Math.abs(x), 2.5), 0.4); };
const diodesInFeedback = (v, vd, asym) => (v >= 0 ? vd * Math.tanh(v / vd) : asym * vd * Math.tanh(v / (asym * vd)));

function hollowStack(tone, rate) {
  const ra = 20e3 * tone, rb = 20e3 * (1 - tone), load = 100e3;
  const s = 20e3 + ra * rb / load, wa = rb / s, wb = ra / s, k = 1 / s;
  const l = 1 / 6.8e3, a = l + (1 + rb / load) / s, b = l + (1 + ra / load) / s, c = 100e-9, h = 22e-9, r = 2.2e3;
  const n0 = l * (wa * b + wb * k), n1 = n0 * r * h + h * (wa * l + wa * k + wb * a), n2 = h * wb * c;
  const d0 = a * b - k * k, d1 = d0 * r * h + c * b + a * h, d2 = c * h * (1 + b * r);
  const w = 2 * rate, w2 = w * w, norm = d0 + w * d1 + w2 * d2;
  return [(n0 + w * n1 + w2 * n2) / norm, (2 * n0 - 2 * w2 * n2) / norm, (n0 - w * n1 + w2 * n2) / norm, (2 * d0 - 2 * w2 * d2) / norm, (d0 - w * d1 + w2 * d2) / norm];
}

class Oversampler {
  prepare(factor) {
    this.factor = factor === 1 || factor === 2 ? factor : 4;
    this.upPos = 0; this.downPos = 0;
    if (this.factor === 1) { this.perPhase = 1; this.latency = 0; this.kernel = new Float32Array([1]); this.upHist = new Float32Array(2); this.downRing = new Float32Array(4); return; }
    const taps = 16 * this.factor + 1;
    this.perPhase = ((taps - 1) / this.factor) + 1;
    this.latency = (taps - 1) / this.factor;
    this.upHist = new Float32Array(2 * this.perPhase);
    this.downRing = new Float32Array(2 * (this.perPhase + 1) * this.factor);
    const half = (taps - 1) / 2, fc = 0.45 / this.factor, h = new Float64Array(taps);
    for (let m = 0; m < taps; m++) {
      const w = 0.42 - 0.5 * Math.cos(2 * PI * m / (taps - 1)) + 0.08 * Math.cos(4 * PI * m / (taps - 1));
      h[m] = 2 * fc * sinc(2 * fc * (m - half)) * w;
    }
    this.kernel = new Float32Array(this.factor * this.perPhase);
    for (let p = 0; p < this.factor; p++) {
      let sum = 0;
      for (let k = 0; k < this.perPhase; k++) if (p + this.factor * k < taps) sum += h[p + this.factor * k];
      const scale = sum !== 0 ? 1 / sum : 0;
      for (let k = 0; k < this.perPhase; k++) if (p + this.factor * k < taps) this.kernel[p * this.perPhase + k] = h[p + this.factor * k] * scale;
    }
  }
  reset() { this.upHist.fill(0); this.downRing.fill(0); this.upPos = 0; this.downPos = 0; }
  up(inp, frames, out) {
    const f = this.factor, pp = this.perPhase, hist = this.upHist, ker = this.kernel;
    if (f === 1) { out.set(inp.subarray(0, frames)); return; }
    let pos = this.upPos;
    for (let i = 0; i < frames; i++) {
      hist[pos] = hist[pos + pp] = inp[i];
      const newest = pos + pp;
      for (let p = 0; p < f; p++) {
        let acc = 0; const base = p * pp;
        for (let k = 0; k < pp; k++) acc += ker[base + k] * hist[newest - k];
        out[i * f + p] = acc;
      }
      if (++pos >= pp) pos = 0;
    }
    this.upPos = pos;
  }
  push(inp, frames) {
    if (this.factor === 1) return;
    const pp = this.perPhase, hist = this.upHist; let pos = this.upPos;
    for (let i = 0; i < frames; i++) { hist[pos] = hist[pos + pp] = inp[i]; if (++pos >= pp) pos = 0; }
    this.upPos = pos;
  }
  down(inp, frames, out) {
    const f = this.factor, pp = this.perPhase, ring = (pp + 1) * f, dr = this.downRing, ker = this.kernel, norm = 1 / f;
    if (f === 1) { out.set(inp.subarray(0, frames)); return; }
    let pos = this.downPos;
    for (let n = 0; n < frames; n++) {
      for (let p = 0; p < f; p++) { dr[pos] = dr[pos + ring] = inp[n * f + p]; if (++pos >= ring) pos = 0; }
      const newest = pos + ring - 1; let acc = 0;
      for (let k = 0; k < pp; k++) for (let p = 0; p < f; p++) acc += ker[p * pp + k] * dr[newest - (k * f + p + f - 1)];
      out[n] = acc * norm;
    }
    this.downPos = pos;
  }
}

const makeWire = () => ({ hp720: 0, hp60: 0, hp1500: 0, gbw: 0, couple1: 0, couple2: 0, muffLp1: 0, muffLp2: 0, dc: 0, tone: 0, tone2: 0, antialias: 0, boostLow: 0, gainLow: 0, boostCoupling: 0, stackZ1: 0, stackZ2: 0 });

export const PEDAL_TYPES = ['TS808', 'Hard Acid (RAT)', 'Big Muff', 'Hollow Clip (DS-1)', 'Studio Clip'];

export class Distortion {
  constructor() {
    this.p = { type: 1, drive: 0.5, tone: 0.5, level: 0.85, mix: 1.0, enabled: false };
    this.rate = 48000; this.maxBlock = 512;
    this.os = [[new Oversampler(), new Oversampler()], [new Oversampler(), new Oversampler()]];
    this.wire = [makeWire(), makeWire()];
    this.pre = [new Float32Array(0), new Float32Array(0)]; this.dry = [new Float32Array(0), new Float32Array(0)];
    this.up = [[new Float32Array(0), new Float32Array(0)], [new Float32Array(0), new Float32Array(0)]];
    this.mixed = [new Float32Array(0), new Float32Array(0)]; this.wet = [new Float32Array(0), new Float32Array(0)];
    this.dryDelay = [new Float32Array(0), new Float32Array(0)]; this.dryPos = [0, 0];
  }

  prepare(sampleRate, maxBlock = 512) {
    this.rate = sampleRate > 0 ? sampleRate : 48000;
    this.maxBlock = Math.max(1, maxBlock);
    for (let ch = 0; ch < 2; ch++) for (let p = 0; p < 2; p++) this.os[ch][p].prepare(OS);
    const lat = this.os[0][0].latency, internal = this.maxBlock * OS;
    for (let ch = 0; ch < 2; ch++) {
      this.pre[ch] = new Float32Array(this.maxBlock); this.dry[ch] = new Float32Array(this.maxBlock);
      this.mixed[ch] = new Float32Array(internal); this.wet[ch] = new Float32Array(this.maxBlock);
      this.dryDelay[ch] = new Float32Array(lat); this.up[ch][0] = new Float32Array(internal); this.up[ch][1] = new Float32Array(internal);
    }
    this.reset();
  }

  reset() {
    for (let ch = 0; ch < 2; ch++) {
      for (let p = 0; p < 2; p++) this.os[ch][p].reset();
      this.wire[ch] = makeWire(); this.dryDelay[ch].fill(0); this.dryPos[ch] = 0;
    }
  }

  setParams(o) {
    const p = this.p;
    if (o.type !== undefined) p.type = Math.min(4, Math.max(0, o.type | 0));
    if (o.drive !== undefined) p.drive = clamp01(o.drive);
    if (o.tone !== undefined) p.tone = clamp01(o.tone);
    if (o.level !== undefined) p.level = clamp01(o.level);
    if (o.mix !== undefined) p.mix = clamp01(o.mix);
    if (o.enabled !== undefined) p.enabled = !!o.enabled;
  }

  process(left, right, frames = left.length) {
    if (frames <= 0 || !this.p.enabled) return;
    for (let done = 0; done < frames; done += this.maxBlock) {
      const n = Math.min(this.maxBlock, frames - done);
      this._chunk(left.subarray(done, done + n), right.subarray(done, done + n), n, 2);
    }
  }

  processMono(samples, frames = samples.length) {
    if (frames <= 0 || !this.p.enabled) return;
    for (let done = 0; done < frames; done += this.maxBlock) {
      const n = Math.min(this.maxBlock, frames - done);
      this._chunk(samples.subarray(done, done + n), null, n, 1);
    }
  }

  _chunk(left, right, frames, chCount) {
    const { type, drive, tone, level, mix } = this.p, rate = this.rate, sro = rate * OS;
    const taper = taperA(drive), outputGain = type >= 3 ? level : taperA(level);
    let clg = 1;
    if (type === 0) clg = 1 + (51e3 + 500e3 * taper) / 4.7e3;
    else if (type === 1) clg = 1 + 100e3 * taper / 43.4;

    const hp720A = pole(720, rate), hp60A = pole(60, rate), hp1500A = pole(1500, rate), aaA = pole(7000, sro);
    const gbwA = pole(Math.max(1000, Math.min(20000, 1e6 / clg)), sro), lm308Slew = 0.3e6 / sro, coupleA = pole(100, sro), muffFbA = pole(2200, sro), dcA = pole(10, rate);
    const slo = type === 0 ? 500 : 475, shi = type === 0 ? 6000 : 20000;
    const toneA = pole(slo * Math.pow(shi / slo, tone), rate), stackLoA = pole(408, rate), stackHiA = pole(1855, rate);
    const stack = type === 3 ? hollowStack(tone, rate) : null;
    const gainR = 100e3 * (1 - drive) + 4.7e3, hollowGain = 100e3 * drive / gainR;
    const gainA = pole(1 / (2 * PI * gainR * 1e-6), sro), boostA = pole(615.6616, sro);
    const boostCouplingA = pole(1 / (2 * PI * 100e3 * 470e-9), sro), clipA = pole(1 / (2 * PI * 2.2e3 * 10e-9), sro);
    const sigs = [left, right];

    for (let ch = 0; ch < chCount; ch++) {
      const sig = sigs[ch], w = this.wire[ch], pre = this.pre[ch], dry = this.dry[ch];
      for (let i = 0; i < frames; i++) {
        const x = sig[i]; let pv;
        if (type === 0) { const v = softRail(x, RAIL, 8); w.hp720 = v + hp720A * (w.hp720 - v); pv = (clg - 1) * (v - w.hp720); }
        else if (type === 1) { const r = 100e3 * taper; w.hp60 = x + hp60A * (w.hp60 - x); w.hp1500 = x + hp1500A * (w.hp1500 - x); pv = x + r / 560 * (x - w.hp60) + r / 47 * (x - w.hp1500); }
        else if (type === 2) pv = 12 * x;
        else pv = x;
        pre[i] = pv; dry[i] = x;
      }
      this.os[ch][0].up(pre, frames, this.up[ch][0]);
      if (type === 0) this.os[ch][1].up(dry, frames, this.up[ch][1]); else this.os[ch][1].push(dry, frames);
      const internal = frames * OS, p = this.up[ch][0], d = this.up[ch][1], out = this.mixed[ch];
      for (let i = 0; i < internal; i++) {
        let u; if (type >= 3) u = p[i]; else { w.antialias = p[i] + aaA * (w.antialias - p[i]); u = w.antialias; }
        let y;
        if (type === 0) y = softRail(d[i] + diodesInFeedback(u, DIODE, 0.9), RAIL, 8);
        else if (type === 1) { const dv = (1 - gbwA) * (u - w.gbw); w.gbw = softRail(w.gbw + lm308Slew * Math.tanh(dv / lm308Slew), RAIL, 6); y = diodesToGround(w.gbw, DIODE); }
        else if (type === 2) {
          const railed = softRail(u, RAIL, 8), firstClip = diodesInFeedback(railed * (0.04 + 0.96 * taper) * 35, DIODE, 1);
          w.muffLp1 = firstClip + muffFbA * (w.muffLp1 - firstClip);
          w.couple1 = w.muffLp1 + coupleA * (w.couple1 - w.muffLp1);
          const secondClip = diodesInFeedback(35 * (w.muffLp1 - w.couple1), DIODE, 1);
          w.muffLp2 = secondClip + muffFbA * (w.muffLp2 - secondClip);
          w.couple2 = w.muffLp2 + coupleA * (w.couple2 - w.muffLp2);
          y = w.muffLp2 - w.couple2;
        } else {
          let bi; if (type === 4) bi = -69.6647 * u; else { w.boostLow = u + boostA * (w.boostLow - u); bi = -69.6647 * (u - w.boostLow); }
          const boost = softRail(bi, RAIL, 6); w.boostCoupling = boost + boostCouplingA * (w.boostCoupling - boost);
          const coupled = boost - w.boostCoupling; w.gainLow = coupled + gainA * (w.gainLow - coupled);
          const amp = softRail(coupled + hollowGain * (coupled - w.gainLow), RAIL, 6);
          w.antialias = amp + clipA * (w.antialias - amp);
          y = diodesToGround(w.antialias, DIODE);
        }
        out[i] = y;
      }
      this.os[ch][0].down(out, frames, this.wet[ch]);
      const wet = this.wet[ch], dd = this.dryDelay[ch], dlen = dd.length; let dpos = this.dryPos[ch];
      for (let i = 0; i < frames; i++) {
        let v = wet[i]; w.dc = v + dcA * (w.dc - v); v -= w.dc;
        if (type === 2) { w.tone = v + stackLoA * (w.tone - v); w.tone2 = v + stackHiA * (w.tone2 - v); v = softRail(6 * ((1 - tone) * w.tone + tone * (v - w.tone2)), RAIL, 8); }
        else if (type === 3) { const y = stack[0] * v + w.stackZ1; w.stackZ1 = stack[1] * v - stack[3] * y + w.stackZ2; w.stackZ2 = stack[2] * v - stack[4] * y; v = y; }
        else { w.tone = v + toneA * (w.tone - v); v = w.tone; }
        v *= outputGain;
        const dv = dd[dpos]; dd[dpos] = sig[i]; dpos = (dpos + 1) % dlen;
        sig[i] = dv + mix * (v - dv);
      }
      this.dryPos[ch] = dpos;
    }
  }
}
