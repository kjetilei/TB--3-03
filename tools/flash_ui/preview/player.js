// player.js: plays a compiled arrangement (seq.js) one frame at a time and says what the voice is told: gate, accent and note. The state rules (part entry, glide across a part boundary,
// the latched state a loop wrap carries) are those of the VAM Player (dsp/src/player.cpp, Apache-2.0).
import { GATE, SLIDE, ACCENT, PITCH, TRIGGER, PART } from './seq.js';

export class SeqPlayer {
  constructor() { this.arr = null; this.running = false; this.transpose = 0; this.out = { gate: 0, accent: 0, slide: 0, midi: 36 }; this.reset(); }

  reset() { this.pos = 0; this.ev = 0; this.part = 0; this.wrapEntry = false; this.wrapGate = false; this.wrapTail = false; this.out.gate = 0; this.out.slide = 0; this.out.accent = 0; }

  /** Take a new arrangement. The position keeps its share of the loop, so a tempo change does not restart the pattern. */
  setArrangement(arr) {
    const share = this.arr && this.arr.lengthFrames > 0 ? this.pos / this.arr.lengthFrames : 0;
    this.arr = arr; this.pos = share * arr.lengthFrames; this.ev = 0;
    while (this.ev < arr.events.length && arr.events[this.ev].frame < this.pos) this.apply(arr.events[this.ev++]);
  }

  start() { this.reset(); this.running = true; }
  stop() { this.running = false; this.out.gate = 0; this.out.slide = 0; }

  apply(e) {
    const o = this.out;
    switch (e.kind) {
      case GATE: o.gate = e.value; break;
      case SLIDE: o.slide = e.value; break;
      case ACCENT: o.accent = e.value; break;
      case PITCH: o.midi = e.value; break;
      case TRIGGER: break;
      case PART: this.enterPart(e.part, e.part === 0 && this.wrapEntry); break;
    }
  }

  enterPart(index, wrapped) {
    const parts = this.arr.parts, inc = parts[index], prev = wrapped ? parts.length - 1 : this.part;
    const priorTail = wrapped ? this.wrapTail : (index > 0 && index !== this.part && parts[prev].terminalOpenTail), oldGate = wrapped ? this.wrapGate : !!this.out.gate;
    const glide = priorTail && oldGate && inc.firstStepNote, o = this.out;
    this.part = index;
    if (inc.firstStepNote) { o.midi = inc.firstMidi; o.accent = inc.firstAccent ? 1 : 0; o.gate = 1; o.slide = glide ? 1 : 0; } else { o.gate = 0; o.slide = 0; }
    this.wrapEntry = false;
  }

  /** Advance one frame (96 kHz for the voice) and return the state to use for it. */
  next() {
    const arr = this.arr;
    if (!this.running || !arr) return this.out;
    const ev = arr.events;
    while (this.ev < ev.length && ev[this.ev].frame <= this.pos) this.apply(ev[this.ev++]);
    this.pos += 1;
    if (this.pos >= arr.lengthFrames) {                                                  // the loop wraps: the pass's last latched state goes into the next one
      this.pos -= arr.lengthFrames; this.ev = 0; const w = arr.wrapped, o = this.out;
      o.gate = w.gate ? 1 : 0; o.slide = w.slide ? 1 : 0; if (arr.hasNotes) { o.accent = w.accent ? 1 : 0; o.midi = w.midi; }
      this.part = arr.parts.length - 1; this.wrapEntry = true; this.wrapGate = w.gate; this.wrapTail = arr.parts[this.part].terminalOpenTail;
    }
    return this.out;
  }

  /** The step the loop is at, for a moving cursor in the page. */
  get stepPosition() { return this.arr ? this.pos / this.arr.framesPerStep : 0; }
}
