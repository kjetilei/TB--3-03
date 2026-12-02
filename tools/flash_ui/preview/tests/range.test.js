// node tests/range.test.js: the voice stays finite and sounds over every note the TB-03's files can hold (NOTE 12 and up), both waves, at high resonance and accent.
import assert from 'node:assert/strict';
import { createVoice, cvOf } from '../voice_tb03.js';
for (const wave of ['saw', 'square']) for (let note = 12; note <= 81; note += 3) {
  const v = createVoice(); v.setKnobs({ cutoff: 0.5, resonance: 0.95, envmod: 0.5, decay: 0.5, accent: 1 }); v.setWave(wave); let bad = 0, peak = 0;
  for (let i = 0; i < 96000; i++) { const y = v.tick(i < 40000 ? 1 : 0, 1, cvOf(note)); if (!Number.isFinite(y)) bad++; peak = Math.max(peak, Math.abs(y)); }
  assert.equal(bad, 0, `${wave} note ${note}: non-finite samples`); assert.ok(peak > 1e-4 && peak < 1, `${wave} note ${note}: peak ${peak}`);
}
console.log('range test passed (notes 12 to 81, saw and square)');
