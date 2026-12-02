// node tests/release.test.js: verifies the smooth VCA release (VCA_SMOOTH: RC gate smoothing + softplus BJT turn-off + droop reset after close) has no step discontinuity at gate close and no cliff.
import assert from 'node:assert/strict';
import { createVoice, cvOf } from '../voice_tb03.js';
const RATE = 96000, gateOn = Math.round(0.5 * RATE), gateOff = Math.round(0.9 * RATE), N = Math.round(1.1 * RATE);     // half a second idle first: the voice's slow states settle as they have on the unit
const render = wave => {
  const v = createVoice(); v.setWave(wave); v.setKnobs({ cutoff: 0.24, resonance: 0, envmod: 0, decay: 0.5, accent: 0 }); const y = new Float32Array(N);
  for (let i = 0; i < N; i++) y[i] = v.tick(i >= gateOn && i < gateOff ? 1 : 0, 0, cvOf(36)); return y;
};
const maxStep = (y, a, b) => { let m = 0; for (let i = a + 1; i < b; i++) m = Math.max(m, Math.abs(y[i] - y[i - 1])); return m; };
const level = (y, i) => { let s = 0; for (let k = i - 72; k < i + 72; k++) s += y[k] * y[k]; return 10 * Math.log10(s / 144 + 1e-20); };          // 1.5 ms rms in dB
const maxFall = (y, a, b) => { let m = 0; for (let i = a; i < b; i += 24) m = Math.max(m, level(y, i) - level(y, i + 96)); return m; };
for (const wave of ['square', 'saw']) {
  const y = render(wave), win = [gateOff, gateOff + Math.round(0.010 * RATE)], before = maxStep(y, gateOff - Math.round(0.025 * RATE), gateOff);
  const s = maxStep(y, ...win) / before;
  console.log(`${wave}: largest step after the gate closes, against the 25 ms before: ${s.toFixed(2)}`);
  assert.ok(s < 1.1, `${wave}: expected no step after gate closes (got ${s.toFixed(2)})`);
  const end = [gateOff + Math.round(0.012 * RATE), gateOff + Math.round(0.040 * RATE)], d = maxFall(y, ...end);
  console.log(`${wave}: largest fall of the level in 1 ms after 12 ms: ${d.toFixed(1)} dB`);
  assert.ok(d < 26, `${wave}: the note should fade out without a cliff (got ${d.toFixed(1)} dB)`);
}
console.log('release test passed');
