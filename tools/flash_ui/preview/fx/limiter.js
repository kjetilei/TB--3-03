// fx/limiter.js: the master peak protection of the ThreeB3 VAM effects (effects/src/master_protection.cpp, Apache-2.0): a look-ahead peak limiter that only rides the gain, stereo-linked, and is the identity below
// the ceiling (the output is the input, late by the look-ahead). |out| <= ceiling for every sample, always.
export class Limiter {
  constructor() { this.params = { ceiling: 0.977, releaseMs: 150, enabled: true }; this.rate = 48000; }

  prepare(rate) {
    this.rate = rate; this.lookahead = Math.max(1, Math.round(0.67e-3 * rate)); this.window = this.lookahead + 1;
    this.delayL = new Float32Array(this.window); this.delayR = new Float32Array(this.window); this.need = new Float32Array(this.window).fill(1); this.pulling = 0; this.position = 0; this.gain = 1;
  }

  get latency() { return this.lookahead; }
  setParams(p) { Object.assign(this.params, p); }

  process(left, right, frames = left.length) {
    const p = this.params; if (!p.enabled || frames <= 0) return;
    const ceiling = Math.min(Math.max(p.ceiling, 0.01), 1), pole = Math.exp(-1 / (Math.max(Math.min(Math.max(p.releaseMs, 1), 5000) * 1e-3, 1e-4) * this.rate)), need = this.need, W = this.window;
    for (let i = 0; i < frames; i++) {
      const l = left[i], r = right[i], magnitude = Math.max(Math.abs(l), Math.abs(r)), asked = magnitude > ceiling ? ceiling / magnitude : 1;
      this.pulling -= need[this.position] < 1 ? 1 : 0; need[this.position] = asked; this.pulling += need[this.position] < 1 ? 1 : 0;
      let target = 1; if (this.pulling > 0) for (let j = 0; j < W; j++) target = Math.min(target, need[j]);
      this.gain = target < this.gain ? target : target + pole * (this.gain - target);                                  // attack at once (the peak is down when it arrives), release over releaseMs
      this.delayL[this.position] = l; this.delayR[this.position] = r; this.position = this.position + 1 === W ? 0 : this.position + 1;
      const g = Math.fround(this.gain); left[i] = this.delayL[this.position] * g; right[i] = this.delayR[this.position] * g;
    }
  }
}
