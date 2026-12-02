// worklet.js: the audio thread of the preview. It owns the clock: the sequencer (seq.js, player.js) tells the voice (voice_tb03.js, 96 kHz) what to play, the voice goes through the decimator to the
// context rate, and the effects (fx/) and the limiter shape the sum. Everything else (knobs, pattern, tempo, effects settings) arrives as messages; nothing here knows about the page.
import { part, compileArrangement } from './seq.js';
import { SeqPlayer } from './player.js';
import { createVoice, cvOf } from './voice_tb03.js';
import { Decimate2 } from './resample.js';
import { Distortion } from './fx/distortion.js';
import { Delay } from './fx/delay.js';
import { Reverb } from './fx/reverb.js';
import { Limiter } from './fx/limiter.js';

const VOICE_GAIN = 7;                       // puts the voice at the level the patched unit's USB output has (AcidVoice, rms about 0.05)
const A100_TO_J6 = 18.023;                  // A100 -> J6 volts (OUT_SCALE 0.0344 / VR8 vol 0.62) so PedalDrive hits its 4.5 V rail and 0.6 V diodes at ThreeB3 levels
const J6_TO_BUS = VOICE_GAIN / A100_TO_J6;
const OD_TRIM = [0.72, 0.63, 0.36, 0.85, 0.63];  // measured RMS level compensation per pedal type so toggling/switching OD stays within ~1 dB of dry
const REPORT_FRAMES = 2400;                 // a position report every 50 ms at 48 kHz

class PreviewProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.voice = createVoice(); this.player = new SeqPlayer(); this.dec = new Decimate2(); this.distortion = new Distortion(); this.delay = new Delay(); this.reverb = new Reverb(); this.limiter = new Limiter();
    this.ratio = sampleRate === 96000 ? 1 : 2;
    for (const fx of [this.distortion, this.delay, this.reverb, this.limiter]) fx.prepare(sampleRate);
    this.spec = null; this.tempo = 130; this.transpose = 0; this.tune = 0; this.volume = 1; this.sinceReport = 0; this.size = 0; this.sumSq = 0; this.peak = 0;
    this.buf = { dry: new Float32Array(0), dl: new Float32Array(0), dr: new Float32Array(0), rl: new Float32Array(0), rr: new Float32Array(0) };
    this.voice.setKnobs({}); this.port.onmessage = e => this.onMessage(e.data);
  }

  recompile() {
    if (!this.spec) return;
    const { steps, length, triplet, gateFraction } = this.spec;
    this.player.setArrangement(compileArrangement([part(steps, { length, triplet, gateFraction })], this.tempo, 96000));
    this.delay.setParams({ tempo: this.tempo });
  }

  onMessage(m) {
    switch (m.type) {
      case 'pattern': this.spec = m; this.recompile(); break;
      case 'tempo': this.tempo = m.bpm; this.recompile(); break;
      case 'play': if (!this.spec) break; this.player.start(); break;
      case 'stop': this.player.stop(); break;
      case 'knobs': this.voice.setKnobs(m.knobs); break;
      case 'wave': this.voice.setWave(m.wave); break;
      case 'tune': this.tune = m.octaves; break;
      case 'transpose': this.transpose = m.semitones; break;
      case 'volume': this.volume = m.value; break;
      case 'fx': if (m.distortion) this.distortion.setParams(m.distortion); if (m.delay) this.delay.setParams(m.delay); if (m.reverb) this.reverb.setParams(m.reverb); if (m.limiter) this.limiter.setParams(m.limiter); break;
    }
  }

  ensure(n) {
    if (this.size >= n) return;
    this.size = n; for (const k of Object.keys(this.buf)) this.buf[k] = new Float32Array(n);
  }

  process(inputs, outputs) {
    const out = outputs[0], L = out[0], R = out[1] || out[0], n = L.length; this.ensure(n);
    const { dry, dl, dr, rl, rr } = this.buf, voice = this.voice, player = this.player, dec = this.dec;
    for (let i = 0; i < n; i++) {
      let y = null;
      for (let k = 0; k < this.ratio; k++) {
        const o = player.next(), v = voice.tick(o.gate, o.accent, cvOf(o.midi + this.transpose, this.tune));
        y = this.ratio === 1 ? v : dec.push(v);
      }
      dry[i] = y * A100_TO_J6;
    }
    this.distortion.processMono(dry, n);
    const odGain = this.distortion.p.enabled ? (OD_TRIM[this.distortion.p.type] ?? 1) : 1;
    const gain = J6_TO_BUS * odGain * this.volume;
    for (let i = 0; i < n; i++) { const s = dry[i] * gain; dry[i] = s; dl[i] = s; dr[i] = s; rl[i] = s; rr[i] = s; }
    const sl = dl.subarray(0, n), sr = dr.subarray(0, n), tl = rl.subarray(0, n), tr = rr.subarray(0, n);
    this.delay.process(sl, sr, n); this.reverb.process(tl, tr, n);
    for (let i = 0; i < n; i++) { L[i] = dry[i] + sl[i] + tl[i]; R[i] = dry[i] + sr[i] + tr[i]; }
    this.limiter.process(L, R, n);
    if (R !== L && out.length > 2) for (let c = 2; c < out.length; c++) out[c].set(L);
    for (let i = 0; i < n; i++) { const x = L[i]; this.sumSq += x * x; if (x > this.peak) this.peak = x; else if (-x > this.peak) this.peak = -x; }
    this.sinceReport += n;
    if (this.sinceReport >= REPORT_FRAMES) { this.port.postMessage({ type: 'position', step: player.running && player.arr ? player.pos / player.arr.parts[0].framesPerStep : -1, rms: Math.sqrt(this.sumSq / this.sinceReport), peak: this.peak, rate: sampleRate });
      this.sinceReport = 0; this.sumSq = 0; this.peak = 0; }
    return true;
  }
}
registerProcessor('tb03-preview', PreviewProcessor);
