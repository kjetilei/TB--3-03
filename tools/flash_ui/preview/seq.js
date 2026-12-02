// seq.js: the TB-303 pattern sequencer as a pure function. A pattern becomes timed events (gate, slide, accent, pitch, trigger) in frames.
// Sequencer rules following the TB-303 / ThreeB3 sequencer behavior; tests/seq.test.js verifies step, tie, slide, and accent semantics.
// Not ported: shuffle (the VAM does not model it either) and the knob-automation "performance" path.
export const REST = 0, NOTE = 1, TIE = 2;
export const GATE = 0, SLIDE = 1, ACCENT = 2, PITCH = 3, TRIGGER = 4, PART = 5;                    // the order of equal-time events
export const MAX_PARTS = 256, MAX_STEPS = 8192, MAX_PART_STEPS = 32;

export const step = (kind = REST, midi = 48, accent = 0, slide = 0) => ({ kind, midi, accent: accent ? 1 : 0, slide: slide ? 1 : 0 });

/** A pattern part: up to 32 steps. `triplet` makes a step a third of a beat instead of a quarter. `gateFraction` is the share of the last step the gate stays open (a convention, 0.5). */
export const part = (steps, { length = steps.length, triplet = false, gateFraction = 0.5 } = {}) => ({ steps, length, triplet: !!triplet, gateFraction });

function collectNotes(p, n) {                                                              // a note is a Note step plus the Ties after it; a Rest ends it; ties do not use a pitch
  const notes = []; let cur = null;
  for (let i = 0; i < n; i++) {
    const s = p.steps[i];
    if (s.kind === NOTE) { if (cur) notes.push(cur); cur = { start: i, end: i, midi: s.midi, accent: !!s.accent, slide: !!s.slide }; }
    else if (s.kind === TIE) { if (cur) cur.end = i; }
    else if (cur) { notes.push(cur); cur = null; }
  }
  if (cur) notes.push(cur);
  return notes;
}

/**
 * Compile an ordered list of parts (a chain) at a tempo and sample rate.
 * Returns { events: [{frame, kind, part, value}], parts, framesPerStep, lengthFrames, totalSteps, hasNotes, wrapped: {gate, slide, accent, midi} }.
 * Throws on a malformed chain (leading tie, tie after a rest, empty or oversized part, bad tempo).
 */
export function compileArrangement(chain, tempoBpm, rate, { minMidi = 0, maxMidi = 127 } = {}) {
  if (!chain.length || chain.length > MAX_PARTS) throw new RangeError('a chain holds 1 to 256 parts');
  if (!(tempoBpm > 0) || !isFinite(tempoBpm) || !(rate > 0) || !isFinite(rate)) throw new RangeError('tempo and rate must be positive');
  const framesPerStep = 15 * rate / tempoBpm, events = [], parts = []; let totalSteps = 0, ticks = 0, hasNotes = false;
  chain.forEach((p, pidx) => {
    const n = p.length;
    if (!(n >= 1 && n <= MAX_PART_STEPS) || n > p.steps.length || totalSteps + n > MAX_STEPS) throw new RangeError('a part holds 1 to 32 steps');
    if (!(p.gateFraction >= 0 && p.gateFraction <= 1)) throw new RangeError('gate fraction must be 0..1');
    for (let s = 0; s < n; s++) {
      const st = p.steps[s];
      if (st.kind === TIE && (s === 0 || p.steps[s - 1].kind === REST)) throw new RangeError('a tie needs a note before it');
      if (st.kind === NOTE) { hasNotes = true; if (st.midi < minMidi || st.midi > maxMidi) throw new RangeError(`note ${st.midi} is outside ${minMidi}..${maxMidi}`); }
    }
    const fps = (p.triplet ? 20 : 15) * rate / tempoBpm, start = (ticks / 3) * framesPerStep;           // 12 ticks per quarter note: a straight step is 3, a triplet step 4
    ticks += n * (p.triplet ? 4 : 3);
    const end = (ticks / 3) * framesPerStep, first = p.steps[0].kind === NOTE;
    const info = { startFrame: start, endFrame: end, framesPerStep: fps, steps: n, firstStepNote: first, terminalOpenTail: false, firstMidi: p.steps[0].midi, firstAccent: !!p.steps[0].accent };
    parts.push(info); events.push({ frame: start, kind: PART, part: pidx, value: 0 });
    const emit = (frame, kind, value) => { if (frame < end) events.push({ frame, kind, part: pidx, value }); };
    const notes = collectNotes(p, n);
    for (let j = 0; j < notes.length; j++) {
      const firstIdx = j;
      while (j + 1 < notes.length && notes[j].slide && notes[j].end + 1 === notes[j + 1].start) j++;   // a slide joins a note to the very next one, never across a rest
      const last = j, noteStart = start + notes[firstIdx].start * fps;
      if (notes[firstIdx].start !== 0) emit(noteStart, GATE, 1);
      for (let k = firstIdx; k <= last; k++) {
        const at = start + notes[k].start * fps;
        if (k === firstIdx && notes[k].start === 0) continue;                              // the part entry carries the first step
        const incoming = k > firstIdx;
        emit(at, SLIDE, incoming ? 1 : 0); emit(at, PITCH, notes[k].midi); emit(at, ACCENT, notes[k].accent ? 1 : 0);
        if (!incoming) emit(at, TRIGGER, 1);
      }
      const terminalOpen = last + 1 === notes.length && notes[last].end + 1 === n && notes[last].slide;
      if (terminalOpen) info.terminalOpenTail = true;
      else {
        emit(Math.max(start + (notes[last].end + p.gateFraction) * fps, noteStart + 1), GATE, 0);   // the gate closes inside the last step ...
        emit(start + (notes[last].end + 1) * fps, SLIDE, 0);                                         // ... the slide only at the end of the receiving step
      }
    }
    totalSteps += n;
  });
  const lengthFrames = (ticks / 3) * framesPerStep;
  events.sort((a, b) => a.frame - b.frame || a.part - b.part || a.kind - b.kind);                    // stable in V8: ties keep their emission order
  // the state a loop wrap carries: the latched state at the end of the first pass
  let gate = false, slide = false, accent = false, midi = 36;
  for (const e of events) {
    if (e.frame >= lengthFrames) break;
    if (e.kind === GATE) gate = !!e.value; else if (e.kind === SLIDE) slide = !!e.value; else if (e.kind === ACCENT) accent = !!e.value; else if (e.kind === PITCH) midi = e.value;
    else if (e.kind === PART) {
      const inc = parts[e.part], glide = e.part !== 0 && parts[e.part - 1].terminalOpenTail && gate && inc.firstStepNote;
      if (inc.firstStepNote) { gate = true; slide = glide; midi = inc.firstMidi; accent = inc.firstAccent; } else { gate = false; slide = false; }
    }
  }
  return { events, parts, framesPerStep, lengthFrames, totalSteps, hasNotes, tempoBpm, rate, wrapped: { gate, slide, accent, midi } };
}

/** A single pattern as a one-part chain. */
export const compilePattern = (steps, tempoBpm, rate, opts = {}, partOpts = {}) => compileArrangement([part(steps, partOpts)], tempoBpm, rate, opts);
