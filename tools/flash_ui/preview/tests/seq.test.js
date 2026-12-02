// node tests/seq.test.js: the sequencer against the assertions of the VAM's sequencer_tests.cpp (dsp/tests/sequencer_tests.cpp), plus the player's gate and pitch over a pass.
import assert from 'node:assert/strict';
import { REST, NOTE, TIE, GATE, SLIDE, ACCENT, PITCH, TRIGGER, PART, step, part, compileArrangement, compilePattern } from '../seq.js';
import { SeqPlayer } from '../player.js';

const note = (midi, accent = 0, slide = 0) => step(NOTE, midi, accent, slide), tie = () => step(TIE, 0), rest = () => step(REST, 0);
const pad = (steps, n = 32) => steps.concat(Array.from({ length: n - steps.length }, rest));
const find = (c, kind, frame, value) => c.events.some(e => e.kind === kind && e.frame === frame && e.value === value);
const throws = (fn) => assert.throws(fn, RangeError);

// the gate closes at half the receiving step, the slide only at its end; inside a part and across a part boundary
for (const boundary of [false, true]) {
  const a = boundary ? part(pad([note(48, 0, 1)]), { length: 1 }) : part(pad([note(48, 0, 1), note(60, 1)]), { length: 3 });
  const chain = boundary ? [a, part(pad([note(60, 1)]), { length: 2 })] : [a];
  const c = compileArrangement(chain, 120, 48000);
  assert.ok(find(c, GATE, 9000, 0), 'gate closes at half a step'); assert.ok(!find(c, SLIDE, 9000, 0), 'slide stays on');
  assert.ok(find(c, SLIDE, 12000, 0), 'slide closes at the end of the receiving step');
}

// four straight or three triplet steps are each one quarter note
{
  const chain = [part(pad(Array.from({ length: 4 }, () => note(48))), { length: 4 }), part(pad(Array.from({ length: 3 }, () => note(48))), { length: 3, triplet: true })];
  const c = compileArrangement(chain, 120, 48000);
  assert.equal(c.parts[1].startFrame, 24000); assert.equal(c.lengthFrames, 48000);
  const t = compilePattern(pad([note(48), note(48), note(48)]), 120, 48000, {}, { length: 3, triplet: true });
  assert.equal(t.lengthFrames, 24000); assert.ok(find(t, PITCH, 8000, 48), 'triplet pitch on the second step'); assert.ok(find(t, GATE, 4000, 0), 'triplet gate close');
}

// ordered parts share one exact clock
{
  const chain = [part(pad([note(48, 1, 1), tie(), tie()]), { length: 3 }), part(pad([note(55, 0, 1), tie()]), { length: 2 })];
  const c = compileArrangement(chain, 137, 44100);
  assert.equal(c.parts.length, 2); assert.equal(c.totalSteps, 5);
  assert.ok(c.parts[0].terminalOpenTail && c.parts[1].terminalOpenTail, 'terminal slide chains stay open at boundaries');
  assert.equal(c.parts[1].startFrame, 3 * c.framesPerStep); assert.equal(c.lengthFrames, 5 * c.framesPerStep);
  throws(() => compileArrangement([part(pad([tie()]), { length: 1 })], 120, 48000));                      // leading tie
  throws(() => compileArrangement([part(pad([note(48), rest(), tie()]), { length: 3 })], 120, 48000));   // tie after a rest
  throws(() => compileArrangement([part(Array.from({ length: 33 }, () => note(48)), { length: 33 })], 120, 48000));
  throws(() => compileArrangement(chain, NaN, 48000)); throws(() => compileArrangement(chain, Infinity, 48000));
  throws(() => compileArrangement(Array.from({ length: 257 }, () => part(pad([note(48)]), { length: 1 })), 120, 48000));
  const max = compileArrangement(Array.from({ length: 256 }, () => part(pad([note(48)]), { length: 32 })), 120, 48000);
  assert.equal(max.totalSteps, 8192); assert.equal(max.parts.length, 256);
  throws(() => compileArrangement([part(pad([note(12)]), { length: 1 })], 120, 48000, { minMidi: 13, maxMidi: 76 }));   // the VAM's window is a choice of its caller, not of the sequencer
  compileArrangement([part(pad([note(12)]), { length: 1 })], 120, 48000);                                           // the TB-03's own files use NOTE 12
}

// the control fixture of the VAM tests (note + tie + tie with a slide into the next note, an accent, a rest) in the production event form
{
  const c = compilePattern(pad([note(48, 1, 1), tie(), tie(), note(60), rest()]), 120, 48000, {}, { length: 5 });
  assert.equal(c.lengthFrames, 30000);
  const want = [[0, PART, 0], [18000, SLIDE, 1], [18000, ACCENT, 0], [18000, PITCH, 60], [21000, GATE, 0], [24000, SLIDE, 0]];
  assert.deepEqual(c.events.map(e => [e.frame, e.kind, e.value]), want);
  const p = new SeqPlayer(); p.setArrangement(c); p.start(); const gate = [], midi = [];
  for (let i = 0; i < 30000; i++) { const o = p.next(); gate.push(o.gate); midi.push(o.midi); }
  assert.ok(gate.slice(0, 21000).every(g => g === 1) && gate.slice(21000, 30000).every(g => g === 0), 'gate high for 3.5 steps, then low');
  assert.equal(midi[0], 48); assert.equal(midi[17999], 48); assert.equal(midi[18000], 60);
  // after the wrap the next pass starts with the part entry again
  const o = p.next(); assert.equal(o.gate, 1); assert.equal(o.midi, 48); assert.equal(o.accent, 1);
}

// a slide that runs out of a part keeps the gate open into the next part's first note (glide)
{
  const chain = [part(pad([rest(), note(48, 0, 1)]), { length: 2 }), part(pad([note(55)]), { length: 1 })];
  const c = compileArrangement(chain, 120, 48000); assert.ok(c.parts[0].terminalOpenTail);
  const p = new SeqPlayer(); p.setArrangement(c); p.start(); let before, after;
  for (let i = 0; i <= 12000; i++) { const o = p.next(); if (i === 11999) before = { ...o }; if (i === 12000) after = { ...o }; }
  assert.deepEqual([before.gate, before.slide], [1, 0], 'the note that starts the slide chain is not slid');
  assert.deepEqual([after.gate, after.slide, after.midi], [1, 1, 55], 'gate stays open and the next part glides in');
}

console.log('seq tests passed');
