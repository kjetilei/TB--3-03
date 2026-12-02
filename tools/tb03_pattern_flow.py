#!/usr/bin/env python3
"""tb03_pattern_flow.py: sending patterns to the unit, step by step. Standard library only; tb03_flash_gui.py calls tick() every 1.5 s and the page's buttons call the functions below.
The way in, as measured on the unit: backup mode (RUN/STOP at power-on) shows the pattern files as a drive; files copied into its BACKUP folder are taken by the unit when WRITE/NEXT is pressed after the drive is ejected (the display then shows d0ne).
Before anything is written the whole BACKUP folder is copied to flash_state/pattern_backups/; a slot that holds a pattern is only overwritten when the page was told so; every written file is read back; afterwards the page listens to the unit's MIDI output while you play the pattern."""
import hashlib, os, shutil, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tb03_flash as F, tb03_hw as hw, tb03_prm as P, tb03_pattern_lib as L

MIRROR = os.path.join(F.STATE, 'pattern_state'); BACKUPS = os.path.join(F.STATE, 'pattern_backups')
GROUPS = ('I', 'II', 'III', 'IV'); SECTIONS = ('A', 'B', 'C'); PRESS = ('press ACCENT (A)', 'press SLIDE (B)', 'press ACCENT and SLIDE together')
SOUNDS = {'acidvoice': {'tempo': 142, 'wave': 'saw', 'knobs': {'cutoff': 0.517, 'resonance': 0.963, 'envmod': 0.168, 'decay': 0.593, 'accent': 1.0}},       # the hardware take's own settings
          'magic': {'tempo': 120, 'wave': 'square', 'knobs': {'cutoff': 1.0, 'resonance': 0.5, 'envmod': 0.2, 'decay': 0.5, 'accent': 0.1}}}          # demo pattern 2
LIBRARY = {'acidvoice': ('AcidVoice', 'The 16-step phrase of the hardware take.', L.acidvoice),
           'magic': ('Magic', 'Original demo pattern.', L.magic)}
CHAINS = {}
for _k, _e in L.local_entries().items():
    LIBRARY[_k] = (_e.get('label', _k), _e.get('about', ''), (lambda k=_k: L.load(k)))
    if _e.get('sound'): SOUNDS[_k] = _e['sound']
    if _e.get('chain'): CHAINS[_k] = _e['chain']
LOCK = threading.Lock(); NOTE = print; _seen = None; _verifying = False


def fname(g, s, p): return f'TB03_PTN{g}_{(s - 1) * 8 + p:02d}.PRM'
def slot_code(g, s, p): return f'{GROUPS[g - 1]}-{SECTIONS[s - 1]}{p}'
def slot_name(it): return f'Group {GROUPS[it["g"] - 1]}, section {SECTIONS[it["s"] - 1]}, pattern {it["p"]}'
def prm_sha(raw): return hashlib.sha256(raw).hexdigest()[:16]
def meta_store(): return F.state('pattern_meta.json') or {}
def save_meta(m): F.state('pattern_meta.json', m)
def run(): return F.state('pattern_run.json') or {'phase': 'idle', 'queue': []}
def save(r): F.state('pattern_run.json', r)
def active(): return run()['phase'] in ('wait_backup', 'wait_write', 'wait_restart', 'verify')


def _lib_by_sha():
    out = {}
    for k, (name, _, fn) in LIBRARY.items():
        raw = P.dump(fn())
        out[prm_sha(raw)] = {'id': k, 'label': name, 'sound': SOUNDS.get(k)}
    return out


def unit_matches(raw):
    """slot codes (e.g. ['IV-B1']) on the last known TB-03 backup whose .PRM bytes match `raw` identically"""
    d = known_dir()
    if not d: return []
    want = prm_sha(raw); found = []
    for g in (1, 2, 3, 4):
        for s in (1, 2, 3):
            for p in range(1, 9):
                fp = os.path.join(d, fname(g, s, p))
                try:
                    if prm_sha(open(fp, 'rb').read()) == want: found.append(slot_code(g, s, p))
                except OSError: pass
    return found


def sound_tag(sound):
    if not sound: return ''
    parts = []
    if sound.get('wave'): parts.append(sound['wave'].capitalize())
    if sound.get('tempo'): parts.append(f'{int(round(sound["tempo"]))}')
    return ' · '.join(parts)


def meta_for(code, raw):
    """remembered metadata for a unit slot (verified against current .PRM hash), falling back to exact library match"""
    sha = prm_sha(raw)
    saved = meta_store().get(code)
    if saved and saved.get('sha') == sha:
        return saved
    hit = _lib_by_sha().get(sha)
    return {'label': hit['label'], 'source_id': hit['id'], 'sound': hit['sound'], 'sha': sha} if hit else None


def known_dir():
    """what the unit held at its last backup, with the patterns sent since"""
    if os.path.isdir(MIRROR): return MIRROR
    d = os.path.join(F.STATE, 'from_unit'); b = sorted(x for x in os.listdir(d) if x.startswith('backup_') and os.path.isdir(os.path.join(d, x))) if os.path.isdir(d) else []
    return os.path.join(d, b[-1]) if b else None


def note_count(path):
    try: return sum(s.state == P.NOTE for s in P.read(path).steps)
    except (OSError, AssertionError): return None


def slots():
    """notes per slot [group][section][pattern] from the last known state of the unit, or None without one"""
    d = known_dir()
    return None if not d else [[[note_count(os.path.join(d, fname(g, s, p))) for p in range(1, 9)] for s in (1, 2, 3)] for g in (1, 2, 3, 4)]


def library():
    out = []; meta = meta_store()
    for i, (n, a, f) in LIBRARY.items():
        pat = f(); raw = P.dump(pat)
        saved = meta.get(f'lib:{i}') or {}
        snd = saved.get('sound') or SOUNDS.get(i)
        lbl = saved.get('label') or n
        out.append({'id': i, 'label': lbl, 'about': a, 'source': 'library', 'uploadable': True, 'on_unit': unit_matches(raw),
                    'fav': bool(saved.get('fav')), 'chain': CHAINS.get(i),
                    'steps': [[s.state, s.note, s.accent, s.slide] for s in pat.steps], 'end_step': pat.end_step, 'triplet': pat.triplet,
                    'sound': snd, 'soundTag': sound_tag(snd)})
    return out


def unit_patterns():
    """all 96 pattern slots from the last known TB-03 backup on disk, enriched with remembered name / waveform / tempo"""
    d = known_dir()
    if not d: return []
    out = []; meta_all = meta_store()
    for g in (1, 2, 3, 4):
        for s in (1, 2, 3):
            for p in range(1, 9):
                path = os.path.join(d, fname(g, s, p))
                try:
                    raw = open(path, 'rb').read()
                    pat = P.parse_pattern(raw.decode('ascii'))
                except (OSError, UnicodeDecodeError, AssertionError):
                    continue
                notes = sum(st.state == P.NOTE for st in pat.steps[:pat.end_step + 1])
                code = slot_code(g, s, p)
                meta = meta_for(code, raw) if notes else None
                saved = meta_all.get(code)
                fav = bool(saved and saved.get('sha') == prm_sha(raw) and saved.get('fav'))
                orig = meta.get('label') if meta else None
                snd = meta.get('sound') if meta else None
                stag = sound_tag(snd)
                label = f'{code} · {orig}' if orig else f'TB-03 {code}'
                base_about = f'Group {GROUPS[g - 1]}, section {SECTIONS[s - 1]}, pattern {p} ({notes} notes)' if notes else f'Group {GROUPS[g - 1]}, section {SECTIONS[s - 1]}, pattern {p} (empty)'
                about = f'{orig} ({stag}) — {base_about}' if orig and stag else f'{orig} — {base_about}' if orig else base_about
                out.append({
                    'id': f'unit_{g}_{s}_{p}', 'label': label, 'slotCode': code, 'origName': orig,
                    'group': GROUPS[g - 1], 'section': SECTIONS[s - 1], 'slot': p, 'fav': fav,
                    'about': about, 'source': 'unit', 'uploadable': False, 'notes': notes,
                    'steps': [[st.state, st.note, st.accent, st.slide] for st in pat.steps],
                    'end_step': pat.end_step, 'triplet': pat.triplet, 'sound': snd, 'soundTag': stag,
                })
    return out


def count(g, s, p):
    """notes in a slot on the unit as last known: 0 = empty, None = unknown"""
    sl = slots(); return sl[g - 1][s - 1][p - 1] if sl else None


def _empty_runs(taken):
    """contiguous runs of free slots within each (group, section), ordered Group IV -> I, Section A -> C"""
    runs = []
    for g in (4, 3, 2, 1):
        for s in (1, 2, 3):
            cur = []
            for p in range(1, 9):
                if (g, s, p) not in taken and count(g, s, p) in (0, None):
                    cur.append((g, s, p))
                else:
                    if cur: runs.append(cur); cur = []
            if cur: runs.append(cur)
    return runs


def place_unpinned(queue):
    """place all unpinned queue items contiguously into open slots when possible, else greedily into the largest open runs"""
    pinned = {(q['g'], q['s'], q['p']) for q in queue if q.get('pinned')}
    unpinned = [q for q in queue if not q.get('pinned')]
    if not unpinned: return
    runs = _empty_runs(pinned)
    need = len(unpinned)
    chosen = None
    for r in runs:
        if len(r) >= need:
            chosen = r[:need]; break
    if chosen is None:
        # Pack into the largest contiguous runs first (tie-broken by Group IV -> I order)
        chosen = []
        for r in sorted(runs, key=lambda x: -len(x)):
            chosen.extend(r)
            if len(chosen) >= need: break
        chosen = chosen[:need]
    if len(chosen) < need:
        raise SystemExit('there is no free slot left; free one on the unit or pick a slot to replace')
    for q, (g, s, p) in zip(unpinned, chosen):
        q.update(g=g, s=s, p=p, replace=False)


def save_pattern_meta(body):
    """save cheat-sheet metadata (name, waveform, tempo, knobs, FX) for a library or TB-03 backup pattern"""
    pid = body.get('id', ''); snd = body.get('sound')
    if not pid or not isinstance(snd, dict): raise SystemExit('missing pattern id or sound')
    meta = meta_store()
    if pid in LIBRARY:
        prev = meta.get(f'lib:{pid}') or {}
        lbl = (body.get('label') or '').strip() or prev.get('label') or LIBRARY[pid][0]
        meta[f'lib:{pid}'] = {**prev, 'label': lbl, 'source_id': pid, 'sound': snd}
    elif pid.startswith('unit_'):
        parts = pid.split('_')
        if len(parts) != 4: raise SystemExit('unknown pattern')
        g, s, p = map(int, parts[1:4])
        d = known_dir()
        if not d: raise SystemExit('no TB-03 backup on disk')
        raw = open(os.path.join(d, fname(g, s, p)), 'rb').read()
        code = slot_code(g, s, p)
        existing = meta_for(code, raw) or {}
        prev = meta.get(code) if (meta.get(code) or {}).get('sha') == prm_sha(raw) else {}
        lbl = (body.get('label') or '').strip() or existing.get('label') or ''
        entry = {**prev, 'sound': snd, 'sha': prm_sha(raw)}
        if lbl: entry['label'] = lbl
        if existing.get('source_id'): entry['source_id'] = existing['source_id']
        meta[code] = entry
    else:
        raise SystemExit('unknown pattern')
    save_meta(meta)


def toggle_fav(body):
    """toggle favorite flag on a library or TB-03 backup pattern"""
    pid = body.get('id', '')
    if not pid: raise SystemExit('missing pattern id')
    meta = meta_store()
    if pid in LIBRARY:
        key = f'lib:{pid}'; prev = meta.get(key) or {'label': LIBRARY[pid][0], 'source_id': pid}
        prev['fav'] = not bool(prev.get('fav')); meta[key] = prev
    elif pid.startswith('unit_'):
        parts = pid.split('_')
        if len(parts) != 4: raise SystemExit('unknown pattern')
        g, s, p = map(int, parts[1:4])
        d = known_dir()
        if not d: raise SystemExit('no TB-03 backup on disk')
        raw = open(os.path.join(d, fname(g, s, p)), 'rb').read(); sha = prm_sha(raw); code = slot_code(g, s, p)
        prev = meta.get(code) if (meta.get(code) or {}).get('sha') == sha else (meta_for(code, raw) or {'sha': sha})
        prev['sha'] = sha; prev['fav'] = not bool(prev.get('fav')); meta[code] = prev
    else:
        raise SystemExit('unknown pattern')
    save_meta(meta)


def _sound_ccs(snd):
    """extract the 9 USB MIDI channel-2 CC (cc, val) pairs from a pattern sound snapshot"""
    kn = snd.get('knobs') or {}
    dist = snd.get('distortion') or {}
    dly = snd.get('delay') or {}
    rev = snd.get('reverb') or {}
    cc = lambda v: max(0, min(127, int(round(float(v) * 127))))
    fx_on = bool(dly.get('enabled') or rev.get('enabled'))
    fx_mode = snd.get('fxMode') or ('reverb' if rev.get('enabled') and not dly.get('enabled') else 'delay')
    dly_time = cc(rev.get('size', 0.35)) if fx_mode == 'reverb' else cc(float(dly.get('division', 2)) / 7.0)
    dly_depth = cc(rev.get('level', 0.5) if fx_mode == 'reverb' else dly.get('level', 0.5)) if fx_on else 0
    oct_off = float(snd.get('tune', 0.0)) + float(snd.get('transpose', 0.0)) / 12.0
    tune_cc = max(0, min(127, int(round(64.0 + oct_off * 63.5))))
    return [
        (74, cc(kn.get('cutoff', 0.5))),
        (71, cc(kn.get('resonance', 0.5))),
        (12, cc(kn.get('envmod', 0.5))),
        (75, cc(kn.get('decay', 0.5))),
        (16, cc(kn.get('accent', 0.5))),
        (104, tune_cc),
        (17, cc(dist.get('drive', 0.5)) if dist.get('enabled') else 0),
        (18, dly_time),
        (19, dly_depth),
    ]


class _MidiSync:
    """Persistent USB MIDI clock (24 PPQN) + bidirectional knob-CC mirror for tight A/B sync with a connected TB-03."""
    def __init__(self):
        self.lock = threading.Lock()
        self.mo = None
        self.mi = None
        self.running = False
        self.bpm = 130.0
        self.last_cc = {}
        self.thread = None

    def _ensure_out(self):
        if self.mo is None:
            self.mo = hw.MidiOut()
        return self.mo

    def _ensure_in(self):
        if self.mi is None:
            self.mi = hw.MidiIn()
        return self.mi

    def _close_out(self):
        if self.mo is not None:
            try: self.mo.close()
            except Exception: pass
            self.mo = None
            self.last_cc.clear()

    def _close_in(self):
        if self.mi is not None:
            try: self.mi.close()
            except Exception: pass
            self.mi = None

    def _send(self, msg):
        """send one MIDI packet; if the CoreMIDI handle went stale (USB power-cycle), transparently reopen and retry once"""
        try:
            self._ensure_out().send(msg)
        except OSError:
            self._close_out()
            self._ensure_out().send(msg)

    def poll_in(self):
        """drain incoming channel-2 CCs from physical TB-03 knobs without echoing them back"""
        with self.lock:
            try:
                mi = self._ensure_in()
                msgs = mi.poll()
            except OSError:
                self._close_in()
                return {}
            out = {}
            for msg in msgs:
                if len(msg) >= 3 and (msg[0] & 0xF0) == 0xB0:
                    num, val = msg[1], msg[2]
                    out[num] = val
                    self.last_cc[num] = val
            return out

    def _clock_loop(self):
        nxt = time.perf_counter()
        while True:
            with self.lock:
                if not self.running or self.mo is None: break
                bpm = max(20.0, min(300.0, self.bpm))
                try: self._send([0xF8])
                except Exception: self.running = False; self._close_out(); break
            nxt += 60.0 / (bpm * 24.0)
            dt = nxt - time.perf_counter()
            if dt > 0: time.sleep(dt)
            elif dt < -0.1: nxt = time.perf_counter()

    def handle(self, body):
        act = body.get('action', '')
        with self.lock:
            if act in ('stop', 'disconnect'):
                self.running = False
                if self.mo is not None:
                    try: self.mo.send([0xFC])
                    except Exception: self._close_out()
                    if act == 'disconnect': self._close_out()
                if act == 'disconnect': self._close_in()
                return
            if 'tempo' in body and body['tempo'] is not None:
                self.bpm = max(20.0, min(300.0, float(body['tempo'])))
            try:
                if body.get('sound'):
                    for num, val in _sound_ccs(body['sound']):
                        if act == 'start' or self.last_cc.get(num) != val:
                            self._send([0xB1, num, val])
                            self.last_cc[num] = val
                if act == 'start':
                    if self.running:
                        try: self._send([0xFC])
                        except Exception: pass
                    self._send([0xFA])
                    if not self.running:
                        self.running = True
                        self.thread = threading.Thread(target=self._clock_loop, daemon=True)
                        self.thread.start()
            except OSError as e:
                self._close_out(); self._close_in()
                raise SystemExit(f'TB-03 MIDI not connected ({e})')


_MIDI_SYNC = _MidiSync()


def midi_sync(body):
    """start/stop 24-PPQN MIDI clock and/or mirror live knob CCs to the connected TB-03"""
    _MIDI_SYNC.handle(body)


def midi_poll():
    """return latest incoming CCs turned on the physical TB-03"""
    return _MIDI_SYNC.poll_in()


def send_midi(body):
    """send current pattern's synth & effect knob positions to a connected TB-03 over USB MIDI (channel 2)"""
    msgs = _sound_ccs(body.get('sound') or {})
    try:
        mo = hw.MidiOut()
    except OSError as e:
        raise SystemExit(f'TB-03 MIDI not connected ({e})')
    try:
        for num, val in msgs:
            mo.send([0xB1, num, val])
    finally:
        mo.close()
    NOTE(f'midi: sent {len(msgs)} knob CCs to TB-03')


def reset_if_finished():
    r = run()
    if r['phase'] in ('done', 'failed'): r = {'phase': 'idle', 'queue': []}
    if r['phase'] != 'idle': raise SystemExit('an upload is running')
    return r


def add(body):
    """add a library pattern if not already queued or already on the unit, placing unpinned items contiguously"""
    r = reset_if_finished()
    pid = body['id']
    if pid not in LIBRARY: raise SystemExit('unknown pattern')
    raw = P.dump(LIBRARY[pid][2]()); sha = prm_sha(raw)
    if any(prm_sha(P.dump(LIBRARY[q['id']][2]())) == sha for q in r['queue'] if q['id'] in LIBRARY):
        raise SystemExit(f'{LIBRARY[pid][0]} is already on the upload list')
    if not body.get('force'):
        existing = unit_matches(raw)
        if existing:
            raise SystemExit(f'{LIBRARY[pid][0]} is already on the unit at {", ".join(existing)}')
    r['queue'].append({'id': pid, 'g': 4, 's': 1, 'p': 1, 'replace': False, 'pinned': False})
    place_unpinned(r['queue'])
    save(r)


def move(body):
    """a queued pattern to another slot; a slot that holds a pattern is taken as consent to replace it, one that another queued pattern uses is refused"""
    r = reset_if_finished(); i, g, s, p = (int(body[k]) for k in ('index', 'g', 's', 'p'))
    if not (0 <= i < len(r['queue']) and g in (1, 2, 3, 4) and s in (1, 2, 3) and p in range(1, 9)): raise SystemExit('unknown slot')
    if any((q['g'], q['s'], q['p']) == (g, s, p) for j, q in enumerate(r['queue']) if j != i): raise SystemExit('another pattern on the upload list goes to that slot')
    r['queue'][i].update(g=g, s=s, p=p, replace=bool(count(g, s, p)), pinned=True); save(r)


def remove(body):
    r = run(); r['queue'] = [q for i, q in enumerate(r['queue']) if i != int(body['index'])]; save(r)


TRACK_GROUPS = {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4}


def dump_track(patterns):
    """format a 258-line Roland TB03_TRACKn.PRM file chaining 0-based pattern indices (0..23 within that track's group)"""
    lines = [f'BARS\t= {len(patterns)}', 'DS_BAR\t= 0']
    for i in range(1, 257):
        pat = patterns[i - 1] if i <= len(patterns) else 0
        lines.append(f'BAR {i}\t= PATTERN={pat} TRANSPOSE=0')
    return ('\n'.join(lines) + '\n').encode('ascii')


def send(body):
    r = run()
    if r['phase'] not in ('idle', 'done', 'failed') or not r['queue']: raise SystemExit('nothing to upload')
    tr = int(body['track']) if body.get('track') else None
    if tr is not None:
        if tr not in TRACK_GROUPS: raise SystemExit('unknown track')
        gs = {it['g'] for it in r['queue']}
        if gs != {TRACK_GROUPS[tr]}: raise SystemExit(f'Track {tr} only plays Group {GROUPS[TRACK_GROUPS[tr] - 1]} patterns')
    r.update(phase='wait_backup', error=None, i=0, written=[], track=tr); save(r); NOTE('patterns: waiting for the unit in backup mode' + (f' (plus Track {tr})' if tr else ''))


def confirm(body):
    r = run()
    if r['phase'] != 'wait_write': raise SystemExit('nothing to confirm')
    r['phase'] = 'wait_restart'; save(r); NOTE('patterns: WRITE/NEXT done (your confirmation)')


def skip(body):
    r = run()
    if r['phase'] != 'verify': raise SystemExit('nothing to skip')
    r.update(phase='done', verified=False); save(r)


def reset(body): save({'phase': 'idle', 'queue': []})


def fail(r, msg): r.update(phase='failed', error=msg); save(r); NOTE('patterns: ' + msg)


def backup_drive():
    """the drive of the unit in backup mode, once its file list has been the same on two looks"""
    global _seen
    for v, root in hw.mounts().items():
        if is_backup(root):
            sig = (v, tuple(sorted(os.listdir(os.path.join(root, 'BACKUP')))))
            if sig == _seen: return root
            _seen = sig; return None
    _seen = None


def is_backup(root):
    folder = os.path.join(root, 'BACKUP')
    try: return os.path.isdir(folder) and any(f.startswith('TB03_') for f in os.listdir(folder))
    except OSError: return False


def normal_mode():
    """the unit shows up as an audio device again (it does not in its drive modes)"""
    try: return hw.match(hw.audio_inputs()) is not None
    except Exception: return False


def write_all(r, drive):
    src = os.path.join(drive, 'BACKUP'); dst = os.path.join(BACKUPS, time.strftime('backup_%Y%m%d_%H%M%S')); os.makedirs(BACKUPS, exist_ok=True)
    while os.path.exists(dst): dst += 'b'
    shutil.copytree(src, dst)
    bad, n = F.check_backup(dst, src)
    if bad: return fail(r, 'the copy of your patterns did not check out: ' + '; '.join(bad[:3]))
    shutil.rmtree(MIRROR, ignore_errors=True); shutil.copytree(dst, MIRROR); NOTE(f'patterns: your {n} files are saved in {dst}'); done = []
    for it in r['queue']:
        cur = os.path.join(src, fname(it['g'], it['s'], it['p']))                                       # a file that already holds exactly this pattern (an earlier try) is no conflict
        if note_count(cur) != 0 and not it['replace'] and open(cur, 'rb').read() != P.dump(LIBRARY[it['id']][2]()): return fail(r, slot_name(it) + ' holds a pattern; nothing was written')
    try:
        meta = meta_store()
        for it in r['queue']:
            name = fname(it['g'], it['s'], it['p']); raw = P.dump(LIBRARY[it['id']][2]()); done.append(name)
            if not hw.write_file(os.path.join(src, name), raw): raise OSError('read-back differs: ' + name)
            open(os.path.join(MIRROR, name), 'wb').write(raw)
            meta[slot_code(it['g'], it['s'], it['p'])] = {'label': LIBRARY[it['id']][0], 'source_id': it['id'], 'sound': SOUNDS.get(it['id']), 'sha': prm_sha(raw)}
        if r.get('track') in TRACK_GROUPS:
            tname = f'TB03_TRACK{r["track"]}.PRM'
            traw = dump_track([(it['s'] - 1) * 8 + (it['p'] - 1) for it in r['queue']])
            done.append(tname)
            if not hw.write_file(os.path.join(src, tname), traw): raise OSError('read-back differs: ' + tname)
            open(os.path.join(MIRROR, tname), 'wb').write(traw)
        save_meta(meta)
    except OSError as e:
        for name in done: shutil.copyfile(os.path.join(dst, name), os.path.join(src, name)); shutil.copyfile(os.path.join(dst, name), os.path.join(MIRROR, name))
        return fail(r, f'writing failed ({e}); the original files were put back')
    if not hw.eject(drive): return fail(r, 'the drive could not be ejected; eject it, then switch the unit off and on in backup mode again')
    r.update(phase='wait_write', backup=dst, written=done); save(r); NOTE(f'patterns: {len(done)} files written and read back; drive ejected')


def expected_notes(it):
    p = LIBRARY[it['id']][2](); return [s.note for s in p.steps[:p.end_step + 1] if s.state == P.NOTE]


def heard(want, timeout):
    """waits for the unit's USB MIDI output to carry these notes in a row: (True, notes heard) or (False, notes heard); OSError when there is no MIDI port"""
    mi = hw.MidiIn(); seq, end = [], time.time() + timeout
    try:
        while time.time() < end:
            seq += [m[1] for m in mi.poll() if (m[0] & 0xF0) == 0x90 and m[2] > 0]
            if any(seq[i:i + len(want)] == want for i in range(len(seq) - len(want) + 1)): return True, seq
            time.sleep(0.01)
    finally: mi.close()
    return False, seq


def listen(i, item):
    global _verifying
    try:
        ok, seq = heard(expected_notes(item), 60)
        with LOCK:
            r = run()
            if r['phase'] == 'verify' and r['i'] == i and ok:
                r['i'] = i + 1; NOTE(f'patterns: {LIBRARY[item["id"]][0]} heard on {slot_name(item)}')
                if r['i'] >= len(r['queue']): r.update(phase='done', verified=True)
                save(r)
    except OSError as e:
        with LOCK: r = run(); r['nolisten'] = True; save(r)
        NOTE('patterns: this computer cannot listen to the unit: ' + str(e))
    finally: _verifying = False


def tick():
    global _verifying
    r = run(); ph = r['phase']
    if ph == 'wait_backup':
        d = backup_drive()
        if d: write_all(r, d)
    elif ph == 'wait_restart' and not any(is_backup(root) for root in hw.mounts().values()) and normal_mode(): r.update(phase='verify', i=0, nolisten=False); save(r)
    elif ph == 'verify' and not _verifying and not r.get('nolisten') and r['i'] < len(r['queue']): _verifying = True; threading.Thread(target=listen, args=(r['i'], r['queue'][r['i']]), daemon=True).start()


def view():
    """what the page shows: the library, the slots, the queue and the headline"""
    r = run(); ph = r['phase']; q = r['queue']; cur = q[r['i']] if ph == 'verify' and r.get('i', 0) < len(q) else None
    h = {'idle': ('Pick patterns to put on the unit.' if not q else 'On the upload list: ' + ', '.join(LIBRARY[x['id']][0] for x in q) + '.', 'idle'),
         'wait_backup': ('Switch the unit off, then on again while holding RUN/STOP.', 'action'),
         'wait_write': ('Press WRITE/NEXT on the unit once. The LEDs flash, and the display shows d0ne when the patterns are stored. Do not touch the power until then.', 'danger'),
         'wait_restart': ('Switch the unit off, then on again normally.', 'action'),
         'verify': (cur and f'Select {slot_name(cur)} ({PRESS[cur["s"] - 1]}, then button {cur["p"]}) and press play.' + (' This computer cannot listen to the unit, so check it by ear.' if r.get('nolisten') else '') or '', 'action'),
         'done': ('Done. ' + (', '.join(LIBRARY[x['id']][0] + ' is in ' + slot_name(x) for x in q) if r.get('verified') else 'The patterns are stored on the unit.'), 'done'),
         'failed': (r.get('error') or 'Failed.', 'problem')}[ph]
    q = [{**x, 'notes': count(x['g'], x['s'], x['p'])} for x in q]
    return {'library': library(), 'unit_patterns': unit_patterns(), 'slots': slots(), 'queue': q, 'phase': ph, 'i': r.get('i', 0), 'nolisten': bool(r.get('nolisten')), 'headline': h[0], 'tone': h[1], 'verified': r.get('verified'), 'groups': GROUPS, 'sections': SECTIONS}
