// resample.js: from the voice's 96 kHz to 48 kHz with a 63-tap windowed-sinc decimator (cutoff 21 kHz). A 96 kHz context needs no conversion.
const TAPS = 63, FC = 0.22;
const H = (() => { const h = new Float64Array(TAPS); let s = 0; for (let i = 0; i < TAPS; i++) { const t = i - (TAPS - 1) / 2; h[i] = (t === 0 ? 2 * FC : Math.sin(2 * Math.PI * FC * t) / (Math.PI * t)) * (0.54 - 0.46 * Math.cos(2 * Math.PI * i / (TAPS - 1))); s += h[i]; } return h.map(v => v / s); })();

export class Decimate2 {
  constructor() { this.buf = new Float64Array(TAPS * 2); this.pos = 0; this.phase = 0; }

  /** Push one 96 kHz sample; returns a 48 kHz sample on every second call and null on the others. */
  push(x) {
    const b = this.buf; b[this.pos] = b[this.pos + TAPS] = x; this.pos = this.pos + 1 === TAPS ? 0 : this.pos + 1;
    if ((this.phase ^= 1) === 1) return null;
    let y = 0; const start = this.pos; for (let i = 0; i < TAPS; i++) y += H[i] * b[start + TAPS - 1 - i];
    return y;
  }
}
