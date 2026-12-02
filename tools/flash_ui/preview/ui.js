// ui.js: the audition panel and the play controls of the Patterns tab. It owns its own DOM (the page redraws the pattern cards, not this panel) and talks to the engine only through messages.
import { Engine } from './engine.js';
import { PEDAL_TYPES } from './fx/distortion.js';

const KEY = 'tb03-audition';
const DEFAULTS = { wave: 'saw', cutoff: 0.5, resonance: 0.6, envmod: 0.4, decay: 0.5, accent: 0.7, tune: 0, tempo: 130, volume: 0.8, askSave: false,
  distortion: { enabled: false, type: 1, drive: 0.5, tone: 0.5, level: 0.85, mix: 1.0 },
  fxMode: 'both',  // TB-03 slot 2: 'delay' | 'reverb' | 'both' (Delay + Reverb default)
  delay: { enabled: false, division: 2, feedback: 0.35, level: 0.5 }, reverb: { enabled: false, size: 0.35, level: 0.5 } };
const KNOBS = [['cutoff', 'Cutoff'], ['resonance', 'Resonance'], ['envmod', 'Env mod'], ['decay', 'Decay'], ['accent', 'Accent']];
const DIVISIONS = ['1/16', '1/8T', '1/8', '1/8.', '1/4', '1/4.', '1/4T', '1/2'];
const TB03_OD = [[0, '1: TS808 (OVD)'], [1, '2: RAT (DST)'], [2, '3: Big Muff (FUZ)']];
const TB03_FX = [['delay', '1: Delay'], ['reverb', '2: Reverb'], ['both', '3: Delay + Reverb']];

const stored = (() => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { return {}; } })();
let state = { ...DEFAULTS, ...stored, distortion: { ...DEFAULTS.distortion, ...stored.distortion }, delay: { ...DEFAULTS.delay, ...stored.delay }, reverb: { ...DEFAULTS.reverb, ...stored.reverb } };
const save = () => { localStorage.setItem(KEY, JSON.stringify(state)); notifyDirty(); };
const engine = new Engine(m => { if (m.type === 'position') { cursor(m.step); document.documentElement.dataset.tb03 = JSON.stringify({ step: m.step, rms: m.rms, peak: m.peak, rate: m.rate }); } });   // the dataset is what the tests read
let playing = null, playingChain = null, activeBarId = null, activeId = null, baseline = null, controls = {}, library = [], muted = false, transpose = 0;

export function getSoundSnapshot() {
  return {
    tempo: state.tempo, wave: state.wave, tune: state.tune,
    transpose,
    knobs: { cutoff: state.cutoff, resonance: state.resonance, envmod: state.envmod, decay: state.decay, accent: state.accent },
    fxMode: state.fxMode,
    distortion: { enabled: state.distortion.enabled, type: state.distortion.type, drive: state.distortion.drive },
    delay: { enabled: state.delay.enabled, division: state.delay.division, feedback: state.delay.feedback, level: state.delay.level },
    reverb: { enabled: state.reverb.enabled, size: state.reverb.size, level: state.reverb.level },
  };
}
const soundKey = s => JSON.stringify(s);
export const isDirty = () => !!(activeId && baseline && soundKey(getSoundSnapshot()) !== baseline);
export const shouldAskSave = () => !!state.askSave;
export function markClean() { baseline = soundKey(getSoundSnapshot()); notifyDirty(); }
function notifyDirty() { document.dispatchEvent(new CustomEvent('tb03-dirty', { detail: { dirty: isDirty(), id: activeId } })); }

const announce = () => document.dispatchEvent(new CustomEvent('tb03-preview', { detail: { playing } }));
function cursor(step) {                                                              // the moving step marker in the piano roll and compact sparkline of the pattern that plays
  let curId = playing, localStep = step;
  if (playingChain && playingChain.length && step >= 0) {
    let rem = Math.floor(step) % playingChain.reduce((a, b) => a + b.len, 0);
    for (const part of playingChain) {
      if (rem < part.len) { curId = part.id; localStep = rem; break; }
      rem -= part.len;
    }
    if (curId !== activeBarId) {
      activeBarId = curId;
      document.dispatchEvent(new CustomEvent('tb03-chain-bar', { detail: { id: curId } }));
    }
  }
  for (const r of document.querySelectorAll('[data-id] .cur')) {
    const own = r.closest('[data-id]').dataset.id === curId;
    if (own && localStep >= 0) {
      const x0 = Number(r.dataset.x0 ?? 26), sw = Number(r.dataset.sw ?? 15);
      r.setAttribute('x', x0 + Math.floor(localStep % Number(r.dataset.len)) * sw);
      r.setAttribute('visibility', 'visible');
    } else r.setAttribute('visibility', 'hidden');
  }
}

function sendAll() {
  engine.send({ type: 'knobs', knobs: { cutoff: state.cutoff, resonance: state.resonance, envmod: state.envmod, decay: state.decay, accent: state.accent } });
  engine.send({ type: 'wave', wave: state.wave }); engine.send({ type: 'tune', octaves: state.tune }); engine.send({ type: 'tempo', bpm: state.tempo }); engine.send({ type: 'transpose', semitones: transpose }); engine.send({ type: 'volume', value: muted ? 0 : state.volume * state.volume });
  engine.send({ type: 'fx', distortion: { ...state.distortion }, delay: { enabled: state.delay.enabled, division: state.delay.division, feedback: state.delay.feedback, level: state.delay.level, tempo: state.tempo }, reverb: { enabled: state.reverb.enabled, size: state.reverb.size, level: state.reverb.level } });
}

export function setTranspose(st) {
  transpose = Math.max(-12, Math.min(24, Math.round(Number(st) || 0)));
  engine.send({ type: 'transpose', semitones: transpose });
}
export const getTranspose = () => transpose;

export function setMuted(m) {
  muted = !!m;
  engine.send({ type: 'volume', value: muted ? 0 : state.volume * state.volume });
}

export function restart() {
  if (playing) engine.send({ type: 'play' });
}

export function applyRemoteCCs(ccs) {
  let changed = false;
  for (const [k, raw] of Object.entries(ccs || {})) {
    const cc = Number(k), v = Math.max(0, Math.min(1, Number(raw) / 127));
    if (cc === 74) { state.cutoff = v; changed = true; }
    else if (cc === 71) { state.resonance = v; changed = true; }
    else if (cc === 12) { state.envmod = v; changed = true; }
    else if (cc === 75) { state.decay = v; changed = true; }
    else if (cc === 16) { state.accent = v; changed = true; }
    else if (cc === 104) { state.tune = v - 0.5; changed = true; }
    else if (cc === 17) { state.distortion.drive = v; state.distortion.enabled = raw > 0; changed = true; }
    else if (cc === 18) {
      if (state.fxMode === 'reverb') state.reverb.size = v;
      else state.delay.division = Math.min(7, Math.round(v * 7));
      changed = true;
    } else if (cc === 19) {
      const on = raw > 0;
      if (state.fxMode === 'reverb') { state.reverb.level = v; state.reverb.enabled = on; }
      else if (state.fxMode === 'both') { state.delay.level = v; state.reverb.level = v; state.delay.enabled = on; state.reverb.enabled = on; }
      else { state.delay.level = v; state.delay.enabled = on; }
      changed = true;
    }
  }
  if (changed) { refresh(); save(); }
}

export function loadPatternSound(id) {
  const entry = library.find(l => l.id === id);
  activeId = id || null;
  if (entry && entry.sound) applySound(entry.sound);
  baseline = soundKey(getSoundSnapshot());
  notifyDirty();
}

export async function play(id) {
  const entry = library.find(l => l.id === id); if (!entry) return;
  if (playing === id || (playingChain && playingChain.some(p => p.id === id))) return stop();
  try { await engine.start(); } catch (e) { setStatus(e.message); return; }
  if (activeId !== id) { activeId = id; if (entry.sound) applySound(entry.sound); baseline = soundKey(getSoundSnapshot()); notifyDirty(); }
  const chainEntries = (entry.chain && entry.chain.length > 1) ? entry.chain.map(cid => library.find(l => l.id === cid)).filter(Boolean) : null;
  if (chainEntries && chainEntries.length > 1) {
    playingChain = chainEntries.map(e => ({ id: e.id, len: e.end_step + 1 }));
    activeBarId = chainEntries[0].id;
    const allSteps = chainEntries.flatMap(e => e.steps.slice(0, e.end_step + 1).map(s => ({ kind: s[0], midi: s[1], accent: s[2], slide: s[3] })));
    engine.send({ type: 'pattern', steps: allSteps, length: allSteps.length, triplet: !!entry.triplet, gateFraction: 0.5 });
    for (const e of chainEntries) for (const r of document.querySelectorAll(`[data-id="${e.id}"] .cur`)) r.dataset.len = String(e.end_step + 1);
  } else {
    playingChain = null; activeBarId = id;
    for (const r of document.querySelectorAll(`[data-id="${id}"] .cur`)) r.dataset.len = String(entry.end_step + 1);
    engine.send({ type: 'pattern', steps: entry.steps.map(s => ({ kind: s[0], midi: s[1], accent: s[2], slide: s[3] })), length: entry.end_step + 1, triplet: !!entry.triplet, gateFraction: 0.5 });
  }
  sendAll(); engine.send({ type: 'play' }); playing = id; announce(); setStatus('');
}

export function stop() { engine.send({ type: 'stop' }); playing = null; playingChain = null; activeBarId = null; announce(); cursor(-1); }
export const isPlaying = id => playing === id;
export function setLibrary(l) { library = l; }

function applySound(s) {                                                             // a pattern's own tempo, wave, knobs and FX
  if (s.tempo !== undefined) state.tempo = s.tempo;
  if (s.wave) state.wave = s.wave;
  if (s.tune !== undefined) state.tune = s.tune;
  if (s.fxMode) state.fxMode = s.fxMode;
  if (s.knobs) Object.assign(state, s.knobs);
  if (s.distortion) Object.assign(state.distortion, s.distortion);
  if (s.delay) Object.assign(state.delay, s.delay);
  if (s.reverb) Object.assign(state.reverb, s.reverb);
  if (!s.fxMode && (s.delay || s.reverb)) {
    state.fxMode = state.delay.enabled && state.reverb.enabled ? 'both' : state.reverb.enabled ? 'reverb' : 'delay';
  }
  localStorage.setItem(KEY, JSON.stringify(state));
  if (controls.cutoff) refresh();
}

function setStatus(text) { if (controls.status) controls.status.textContent = text; }

function syncFxMode() {
  const on = controls.fxOn ? controls.fxOn.get() : (state.delay.enabled || state.reverb.enabled);
  state.delay.enabled = on && (state.fxMode === 'delay' || state.fxMode === 'both');
  state.reverb.enabled = on && (state.fxMode === 'reverb' || state.fxMode === 'both');
  if (controls.fxDivBox) controls.fxDivBox.hidden = state.fxMode === 'reverb';
  if (controls.fxSizeBox) controls.fxSizeBox.hidden = state.fxMode !== 'reverb';
}

function refresh() {
  for (const [k] of KNOBS) controls[k].set(state[k]);
  controls.tempo.value = controls.tempoR.value = state.tempo;
  if (controls.volume) controls.volume.set(state.volume);
  controls.tune.set(state.tune);
  controls.wave.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.w === state.wave)));
  controls.distortion.set(!!state.distortion.enabled);
  controls.distType.value = Math.min(2, Math.max(0, state.distortion.type | 0));
  controls.distDrive.set(state.distortion.drive);
  const fxAny = !!(state.delay.enabled || state.reverb.enabled);
  controls.fxOn.set(fxAny);
  controls.fxMode.value = state.fxMode || 'delay';
  controls.division.value = state.delay.division;
  controls.fxSize.set(state.reverb.size);
  controls.fxDepth.set(state.fxMode === 'reverb' ? state.reverb.level : state.delay.level);
  syncFxMode();
  if (controls.askSave) controls.askSave.checked = !!state.askSave;
  sendAll();
}

const el = (tag, attrs = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) k === 'class' ? e.className = v : e.setAttribute(k, v); e.append(...kids); return e; };
const pct = v => Math.round(v * 100);
const range = (label, min, max, stepv, onInput, fmt = pct) => {                  // a labelled slider that shows its value; set() moves it without calling onInput
  const input = el('input', { type: 'range', min, max, step: stepv }), val = el('span', { class: 'val' });
  input.oninput = () => { val.textContent = fmt(Number(input.value)); onInput(Number(input.value)); };
  return { box: el('label', { class: 'knob' }, el('span', { class: 'klab' }, el('span', { class: 'lab' }, label), val), input), set: v => { input.value = v; val.textContent = fmt(Number(input.value)); } };
};

export function mountHeaderExtras(volRoot, gearRoot) {
  if (volRoot && !volRoot.dataset.mounted) {
    volRoot.dataset.mounted = '1';
    const inp = el('input', { type: 'range', min: 0, max: 1, step: 0.01, 'aria-label': 'Output volume' });
    const val = el('span', { class: 'vol-val' });
    inp.oninput = () => { state.volume = Number(inp.value); val.textContent = pct(state.volume) + '%'; localStorage.setItem(KEY, JSON.stringify(state)); sendAll(); };
    controls.volume = { set: v => { inp.value = v; val.textContent = pct(Number(inp.value)) + '%'; } };
    volRoot.append(el('span', { class: 'vol-lab' }, 'Vol'), inp, val);
    controls.volume.set(state.volume);
  }
  if (gearRoot && !gearRoot.dataset.mounted) {
    gearRoot.dataset.mounted = '1';
    const askSave = el('input', { type: 'checkbox' });
    askSave.checked = !!state.askSave;
    askSave.onchange = () => { state.askSave = askSave.checked; localStorage.setItem(KEY, JSON.stringify(state)); };
    controls.askSave = askSave;
    const pop = el('div', { class: 'gear-pop', hidden: '' },
      el('label', { class: 'gear-opt' }, askSave, el('span', {}, 'Ask to save sound changes when switching patterns')));
    const btn = el('button', { type: 'button', class: 'gearbtn', title: 'Player settings', 'aria-label': 'Player settings' }, '⚙');
    btn.onclick = ev => { ev.stopPropagation(); pop.hidden = !pop.hidden; };
    document.addEventListener('click', ev => { if (!gearRoot.contains(ev.target)) pop.hidden = true; });
    gearRoot.append(btn, pop);
  }
}

const WAVE_SVG = {
  saw: '<svg viewBox="0 0 26 14" width="24" height="13" aria-hidden="true"><path d="M2 11L13 3v8l11-8v8" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  square: '<svg viewBox="0 0 26 14" width="24" height="13" aria-hidden="true"><path d="M2 11V3h7v8h7V3h8v8" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
};

function rotaryKnob(label, min, max, step, defVal, onInput, fmt = v => String(Math.round(v * 100))) {
  const N = 11, NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 64 64'); svg.setAttribute('class', 'rk-svg'); svg.setAttribute('aria-hidden', 'true');
  const ticks = [];
  for (let i = 0; i < N; i++) {
    const a = (-135 + (270 * i) / (N - 1)) * Math.PI / 180;
    const ln = document.createElementNS(NS, 'line');
    ln.setAttribute('x1', (32 + 25.5 * Math.sin(a)).toFixed(1)); ln.setAttribute('y1', (32 - 25.5 * Math.cos(a)).toFixed(1));
    ln.setAttribute('x2', (32 + 29.5 * Math.sin(a)).toFixed(1)); ln.setAttribute('y2', (32 - 29.5 * Math.cos(a)).toFixed(1));
    ln.setAttribute('class', 'rk-tick');
    svg.appendChild(ln); ticks.push(ln);
  }
  const outer = document.createElementNS(NS, 'circle'); outer.setAttribute('cx', '32'); outer.setAttribute('cy', '32'); outer.setAttribute('r', '21.5'); outer.setAttribute('class', 'rk-ring');
  const cap = document.createElementNS(NS, 'circle'); cap.setAttribute('cx', '32'); cap.setAttribute('cy', '32'); cap.setAttribute('r', '18.5'); cap.setAttribute('class', 'rk-cap');
  const ptrG = document.createElementNS(NS, 'g'); ptrG.setAttribute('class', 'rk-ptr-g');
  const ptr = document.createElementNS(NS, 'line'); ptr.setAttribute('x1', '32'); ptr.setAttribute('y1', '32'); ptr.setAttribute('x2', '32'); ptr.setAttribute('y2', '16.5'); ptr.setAttribute('class', 'rk-ptr');
  ptrG.appendChild(ptr); svg.append(outer, cap, ptrG);

  const valEl = el('span', { class: 'rk-val' });
  const labEl = el('span', { class: 'rk-lab' }, label);
  const dial = el('div', { class: 'rk-dial', role: 'slider', tabindex: '0', 'aria-label': label, 'aria-valuemin': min, 'aria-valuemax': max, title: `${label} — drag vertically, scroll, or double-click to reset` }, svg);
  let cur = defVal;
  const clamp = v => Math.max(min, Math.min(max, Math.round(v / step) * step));
  const draw = v => {
    cur = clamp(v);
    const norm = (cur - min) / (max - min);
    const deg = -135 + 270 * norm;
    ptrG.setAttribute('transform', `rotate(${deg.toFixed(1)} 32 32)`);
    const lit = Math.round(norm * (N - 1));
    for (let i = 0; i < N; i++) ticks[i].classList.toggle('on', min < 0 ? (norm >= 0.5 ? (i >= 5 && i <= lit) : (i <= 5 && i >= lit)) : (i <= lit && norm > 0.005));
    valEl.textContent = fmt(cur);
    dial.setAttribute('aria-valuenow', cur.toFixed(2));
  };
  const emit = v => { const nv = clamp(v); if (nv !== cur) { draw(nv); onInput(nv); } };
  let startY = 0, startV = 0;
  dial.addEventListener('pointerdown', ev => {
    ev.preventDefault(); dial.setPointerCapture(ev.pointerId); dial.focus();
    startY = ev.clientY; startV = cur;
    const onMove = me => {
      const sens = me.shiftKey ? 450 : 140;
      emit(startV + ((startY - me.clientY) / sens) * (max - min));
    };
    const onUp = () => { dial.removeEventListener('pointermove', onMove); dial.removeEventListener('pointerup', onUp); dial.removeEventListener('pointercancel', onUp); };
    dial.addEventListener('pointermove', onMove); dial.addEventListener('pointerup', onUp); dial.addEventListener('pointercancel', onUp);
  });
  dial.addEventListener('wheel', ev => { ev.preventDefault(); emit(cur + (ev.deltaY < 0 ? 1 : -1) * step * (ev.shiftKey ? 1 : 3)); }, { passive: false });
  dial.addEventListener('dblclick', () => emit(defVal));
  dial.addEventListener('keydown', ev => {
    if (ev.key === 'ArrowUp' || ev.key === 'ArrowRight') { ev.preventDefault(); emit(cur + step * 2); }
    else if (ev.key === 'ArrowDown' || ev.key === 'ArrowLeft') { ev.preventDefault(); emit(cur - step * 2); }
    else if (ev.key === 'Home') { ev.preventDefault(); emit(min); }
    else if (ev.key === 'End') { ev.preventDefault(); emit(max); }
  });
  draw(defVal);
  return { box: el('div', { class: 'rknob' }, dial, valEl, labEl), set: draw };
}

export function mount(root) {
  if (root.dataset.mounted) return; root.dataset.mounted = '1';
  const row = el('div', { class: 'rknobs' });
  const tune = rotaryKnob('Tune', -0.5, 0.5, 0.01, 0, v => { state.tune = v; save(); sendAll(); }, v => (v * 12).toFixed(1)); controls.tune = tune; row.append(tune.box);
  for (const [k, label] of KNOBS) { const r = rotaryKnob(label, 0, 1, 0.01, DEFAULTS[k], v => { state[k] = v; save(); sendAll(); }); controls[k] = r; row.append(r.box); }
  const wave = el('div', { class: 'seg waveseg', role: 'group', 'aria-label': 'Waveform' }, ...['saw', 'square'].map(w => {
    const b = el('button', { type: 'button', 'data-w': w, title: w === 'saw' ? 'Sawtooth' : 'Square', 'aria-label': w === 'saw' ? 'Sawtooth' : 'Square' });
    b.innerHTML = WAVE_SVG[w];
    b.onclick = () => { state.wave = w; save(); refresh(); }; return b;
  })); controls.wave = wave;
  const tempo = el('input', { type: 'number', min: 40, max: 300, step: 1, class: 'num', 'aria-label': 'Tempo in BPM' }), tempoR = el('input', { type: 'range', min: 40, max: 300, step: 1, 'aria-label': 'Tempo slider' });
  tempo.oninput = () => { state.tempo = Math.min(300, Math.max(40, Number(tempo.value) || 130)); tempoR.value = state.tempo; save(); sendAll(); };
  tempoR.oninput = () => { state.tempo = Number(tempoR.value); tempo.value = state.tempo; save(); sendAll(); }; controls.tempo = tempo; controls.tempoR = tempoR;

function fxLedToggle(title, onChange) {
  let on = false;
  const dot = el('span', { class: 'fxled' });
  const stat = el('span', { class: 'fxstat' }, 'Bypass');
  const btn = el('button', { type: 'button', class: 'fxbtn', 'aria-pressed': 'false' }, el('span', { class: 'fxbtn-l' }, dot, el('span', {}, title)), stat);
  const set = v => { on = !!v; btn.setAttribute('aria-pressed', String(on)); stat.textContent = on ? 'Active' : 'Bypass'; };
  btn.onclick = () => { set(!on); onChange(on); };
  return { el: btn, set, get: () => on };
}

  // TB-03 hardware-faithful effects: Overdrive (3 types + Drive) and Delay/Reverb (3 modes + Time/Size + Depth)
  const odOn = fxLedToggle('Overdrive', v => { state.distortion.enabled = v; save(); sendAll(); }); controls.distortion = odOn;
  const distType = el('select', { 'aria-label': 'Overdrive type' }, ...TB03_OD.map(([v, t]) => el('option', { value: v }, t)));
  distType.onchange = () => { state.distortion.type = Number(distType.value); state.distortion.tone = 0.5; state.distortion.level = 0.85; state.distortion.mix = 1.0; save(); sendAll(); };
  controls.distType = distType;
  const distDrive = range('Drive', 0, 1, 0.01, v => { state.distortion.drive = v; save(); sendAll(); });
  controls.distDrive = distDrive;

  const fxOn = fxLedToggle('Delay / Rev', () => { syncFxMode(); save(); sendAll(); }); controls.fxOn = fxOn;
  const fxMode = el('select', { 'aria-label': 'Delay or Reverb mode' }, ...TB03_FX.map(([v, t]) => el('option', { value: v }, t)));
  fxMode.onchange = () => { state.fxMode = fxMode.value; syncFxMode(); save(); refresh(); }; controls.fxMode = fxMode;
  const division = el('select', { 'aria-label': 'Delay time' }, ...DIVISIONS.map((d, i) => el('option', { value: i }, d)));
  division.onchange = () => { state.delay.division = Number(division.value); save(); sendAll(); }; controls.division = division;
  const fxDivBox = el('label', { class: 'knob' }, el('span', { class: 'klab' }, el('span', { class: 'lab' }, 'Time')), division); controls.fxDivBox = fxDivBox;
  const fxSize = range('Size', 0, 1, 0.01, v => { state.reverb.size = v; save(); sendAll(); }); controls.fxSize = fxSize; controls.fxSizeBox = fxSize.box;
  const fxDepth = range('Depth', 0, 1, 0.01, v => {
    state.delay.level = v; state.delay.feedback = Math.min(0.85, 0.15 + 0.65 * v);
    state.reverb.level = v; save(); sendAll();
  }); controls.fxDepth = fxDepth;

  controls.status = el('div', { class: 'status' });
  root.append(el('div', { class: 'cockpit-ctl' },
    el('div', { class: 'auditrow' },
      el('div', { class: 'ctl' }, el('span', { class: 'lab' }, 'Wave'), wave),
      el('div', { class: 'ctl ctl-tempo' }, el('span', { class: 'lab' }, 'Tempo (BPM)'), el('div', { class: 'tempo' }, tempo, tempoR))),
    row,
    el('div', { class: 'fxstrip' },
      el('div', { class: 'fxcard' },
        el('div', { class: 'fxhead' }, odOn.el, distType),
        distDrive.box),
      el('div', { class: 'fxcard' },
        el('div', { class: 'fxhead' }, fxOn.el, fxMode),
        el('div', { class: 'fxpair' }, fxDivBox, fxSize.box, fxDepth.box))),
    controls.status));
  refresh();
}
export const _engine = engine;                                                  // for the tests in the browser
