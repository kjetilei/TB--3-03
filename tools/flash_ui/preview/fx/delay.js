// fx/delay.js: the clean stereo delay of the ThreeB3 VAM effects (effects/src/delay.cpp, Apache-2.0), a return: its input is a send, its output the wet signal alone.
// Two lines, each read through a cubic fractional tap a beat division back; the read (repeat and feedback alike) runs through a one-pole low-pass and a 120 Hz high-pass, and a tanh limits what is written.
// Same arithmetic as the C++ (doubles for the filters, float32 line storage); tests/fx.test.js compares the two.
const DIVISIONS = [0.25, 1 / 3, 0.5, 0.75, 1.0, 1.5, 2 / 3, 2.0];                          // 1/16, 1/8T, 1/8, 1/8., 1/4, 1/4., 1/4T, 1/2 in beats
export const DELAY_DIVISIONS = ['1/16', '1/8T', '1/8', '1/8.', '1/4', '1/4.', '1/4T', '1/2'];
const FEEDBACK_TRIM = 1.02, WOW_HZ = 0.6, WOW_DEPTH = 0.002, MAX_DELAY_S = 2.1, SMOOTH_S = 0.02, SETTLED = 1e-6, TWO_PI = 2 * Math.PI;
const clamp01 = v => v < 0 ? 0 : v > 1 ? 1 : v;
const loopLowHz = tone => 800 * 12 ** clamp01(tone);

export class Delay {
  constructor() { this.params = { division: 2, tempo: 130, feedback: 0.35, tone: 0.5, wow: 0.1, level: 0.84, pingpong: true, enabled: false }; this.rate = 48000; }

  prepare(rate) {
    this.rate = rate; const needed = MAX_DELAY_S * rate * (1 + WOW_DEPTH) + 4; let len = 1; while (len < needed) len <<= 1;
    this.len = len; this.mask = len - 1; this.maxDelayS = Math.min(MAX_DELAY_S, (len - 4) / (rate * (1 + WOW_DEPTH)));
    this.line = [new Float32Array(len), new Float32Array(len)]; this.highA = Math.exp(-TWO_PI * 120 / rate); this.reset();
  }

  clearLines() { this.line[0].fill(0); this.line[1].fill(0); this.lp = [0, 0]; this.hp = [0, 0]; this.write = 0; }

  targetDelay() { const p = this.params, tempo = Math.min(Math.max(p.tempo, 20), 400), div = Math.min(Math.max(p.division | 0, 0), 7); return Math.min(DIVISIONS[div] * 60 / tempo, this.maxDelayS) * this.rate; }

  reset() {
    const p = this.params;
    this.feedback = this.feedbackT = clamp01(p.feedback) * FEEDBACK_TRIM; this.toneA = this.toneAT = Math.exp(-TWO_PI * loopLowHz(p.tone) / this.rate);
    this.wow = this.wowT = clamp01(p.wow); this.level = this.levelT = clamp01(p.level); this.wowPhase = 0; this.delayNow = this.targetDelay(); this.clearLines(); this.cleared = true;
  }

  setParams(p) { Object.assign(this.params, p); }

  /** In place on Float32Array left/right (the send in, the return out). */
  process(left, right, frames = left.length) {
    const p = this.params;
    if (!p.enabled) { if (!this.cleared) { this.clearLines(); this.cleared = true; } left.fill(0, 0, frames); right.fill(0, 0, frames); return; }
    this.cleared = false;
    const fbT = clamp01(p.feedback) * FEEDBACK_TRIM, toneAT = Math.exp(-TWO_PI * loopLowHz(clamp01(p.tone)) / this.rate), wowT = clamp01(p.wow), levelT = clamp01(p.level), pingpong = p.pingpong, delayT = this.targetDelay();
    const settled = this.feedback === fbT && this.toneA === toneAT && this.wow === wowT && this.level === levelT && this.delayNow === delayT;
    const ramp = 1 - Math.exp(-1 / (SMOOTH_S * this.rate)), wowStep = WOW_HZ / this.rate, mask = this.mask, L = this.line, highA = this.highA, read = [0, 0];
    for (let i = 0; i < frames; i++) {
      if (!settled) {
        this.feedback += (fbT - this.feedback) * ramp; if (Math.abs(fbT - this.feedback) < SETTLED) this.feedback = fbT;
        this.toneA += (toneAT - this.toneA) * ramp; if (Math.abs(toneAT - this.toneA) < SETTLED) this.toneA = toneAT;
        this.wow += (wowT - this.wow) * ramp; if (Math.abs(wowT - this.wow) < SETTLED) this.wow = wowT;
        this.level += (levelT - this.level) * ramp; if (Math.abs(levelT - this.level) < SETTLED) this.level = levelT;
      }
      this.delayNow += (delayT - this.delayNow) * ramp; if (Math.abs(delayT - this.delayNow) < SETTLED) this.delayNow = delayT;   // a division change glides: a pitch move through the tap
      this.wowPhase += wowStep; if (this.wowPhase >= 1) this.wowPhase -= 1;
      const tap = this.delayNow * (1 + WOW_DEPTH * this.wow * Math.sin(TWO_PI * this.wowPhase));
      let position = this.write - tap; while (position < 0) position += mask + 1;
      const i0 = Math.floor(position), fr = position - i0;
      for (let ch = 0; ch < 2; ch++) {
        const b = L[ch], y0 = b[(i0 - 1) & mask], y1 = b[i0 & mask], y2 = b[(i0 + 1) & mask], y3 = b[(i0 + 2) & mask];     // four-point cubic read
        const c1 = 0.5 * (y2 - y0), c2 = y0 - 2.5 * y1 + 2 * y2 - 0.5 * y3, c3 = 0.5 * (y3 - y0) + 1.5 * (y1 - y2);
        let y = ((c3 * fr + c2) * fr + c1) * fr + y1;
        y = y + this.toneA * (this.lp[ch] - y); this.lp[ch] = y;                                                           // the loop's low-pass
        const dc = y + highA * (this.hp[ch] - y); this.hp[ch] = dc; read[ch] = y - dc;                                     // then its 120 Hz high-pass
      }
      const inL = Number.isFinite(left[i]) ? left[i] : 0, inR = Number.isFinite(right[i]) ? right[i] : 0;
      const wl = pingpong ? 0.5 * (inL + inR) + this.feedback * read[1] : inL + this.feedback * read[0];                   // ping-pong: the input enters line one, each line feeds the other
      const wr = pingpong ? this.feedback * read[0] : inR + this.feedback * read[1];
      L[0][this.write] = Math.tanh(wl); L[1][this.write] = Math.tanh(wr); this.write = (this.write + 1) & mask;
      left[i] = read[0] * this.level; right[i] = read[1] * this.level;
    }
  }
}
