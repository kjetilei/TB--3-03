#!/usr/bin/env python3
"""tb03_flash_gui.py: the TB-(3)03 firmware utility, a page in the browser. Standard library only: it serves one local page on 127.0.0.1 and does the work itself.
    python3 tools/tb03_flash_gui.py [--port 3030] [--image auto|stock107|patched]
It follows the unit by itself (USB, drives, sound) and waits only for what a person has to do: put the unit in its two start-up modes, say go before the write, press WRITE/NEXT and say when the flash is finished.
The steps and their checks are tools/tb03_flash.py's; the sound check is tools/tb03_soundcheck.py's; the unit, the drives, MIDI and audio come through tools/tb03_hw.py (macOS, Windows, Linux; only macOS has been tried on a real unit)."""
import argparse, contextlib, hashlib, io, json, os, secrets, subprocess, sys, threading, time, webbrowser, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace as NS
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tb03_flash as F
import tb03_pattern_flow as PF
import tb03_soundcheck as SC

def _load_or_create_token():
    p = os.path.join(F.STATE, 'gui_token.txt')
    try:
        t = open(p).read().strip()
        if len(t) >= 16: return t
    except OSError: pass
    os.makedirs(F.STATE, exist_ok=True); t = secrets.token_urlsafe(24)
    open(p, 'w').write(t); return t


TOKEN = _load_or_create_token(); LOCK = threading.Lock(); EVENTS = []; WORK = {}; IMAGE = 'auto'; MISSING = []
STATIC = os.path.join(HERE, 'flash_ui'); TYPES = {'.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.js': 'text/javascript'}


def note(msg): EVENTS.append(time.strftime('%H:%M:%S ') + msg); del EVENTS[:-30]


def want_fx_default():
    """Voice + Effects is the default whenever the audited image is available; explicit user choice in run_mode.json wins"""
    m = mode()
    if 'fx' in m: return bool(m['fx']) and F.fx_available()
    return F.fx_available()


def target():
    m = mode(); want_fx = want_fx_default() and not m.get('restore')
    kind, path = ('stock107', None) if m.get('restore') else F.target_image(with_fx=want_fx) if IMAGE == 'auto' else (IMAGE, (F.PATCHED_FX if want_fx and F.fx_available() else F.PATCHED) if IMAGE == 'patched' else None)
    is_fx = kind == 'patched' and path == F.PATCHED_FX
    label = 'Voice + FX Patched (1.07)' if is_fx else 'Voice Patched (1.07)' if kind == 'patched' else 'Stock Roland 1.07'
    return {'kind': kind, 'path': path, 'label': label, 'fx': is_fx}


def mode(): return F.state('run_mode.json') or {}                                                   # kept on disk: 'restore' = writing Roland's 1.07, 'force' = upgrade even though the unit already runs ours


def hist(): return (F.state('session.json') or {'history': []})['history']


IMAGE_OK = {}
BUILD_ERR = ''


def image_ok(t):
    """the file to write passes tb03_flash's check (patched: against Roland's 1.07 and the manifest; stock: Roland's hash); cached per file"""
    p = t['path'] or os.path.join(F.ORIG, 'BQ2_UPD_107.BIN')
    if not os.path.exists(p): return False
    k = (p, os.path.getmtime(p))
    if k not in IMAGE_OK: IMAGE_OK[k] = F.sha(p) == F.KNOWN['107'] if t['kind'] != 'patched' else not F.check_patched(p, p + '.manifest.json')[0]
    return IMAGE_OK[k]


def do_build_firmware():
    global BUILD_ERR
    BUILD_ERR = ''
    if not F.orig107_ok():
        BUILD_ERR = 'Roland TB-03 v1.07 firmware (BQ2_UPD_107.BIN) is missing or has an unexpected checksum.'
        return
    os.makedirs(os.path.dirname(F.PATCHED), exist_ok=True)
    pack = os.path.join(HERE, 'tb03_pack.py')
    orig = os.path.join(F.ORIG, 'BQ2_UPD_107.BIN')
    od_hex = os.path.join(F.ROOT, 'dspvoice', 'hw', 'tb03_od_stage1.hex')
    jobs = [
        ([sys.executable, pack, '--orig', orig, '-o', F.PATCHED], 'Voice only'),
        ([sys.executable, pack, '--orig', orig, '--fx-od', od_hex, '--fx-stage2', '-o', F.PATCHED_FX], 'Voice + Effects'),
    ]
    for cmd, lbl in jobs:
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            BUILD_ERR = f'Failed building {lbl}: {(r.stderr or r.stdout).strip()[-240:]}'
            note(BUILD_ERR)
            return
    IMAGE_OK.clear(); F._FX_AVAIL_CACHE.clear()
    note('built and verified TB-(3)03 firmware images (Voice only & Voice + Effects)')


def sound_check(tag):
    """the unit's sound against the references; the verdict word, 'ERROR' when the check failed, or None when this computer cannot run it"""
    if not SC.capable(): return None
    # After USB reconnect, macOS CoreMIDI/CoreAudio can take 2-5s to register the TB-03 ports; wait cleanly before probing.
    deadline = time.time() + 8.0
    while time.time() < deadline:
        try:
            ports = F.hw.midi_ports(); ins = F.hw.audio_inputs()
            if any(F.hw.NAME in n for n in ports['out']) and any(F.hw.NAME in n for n in ins):
                time.sleep(0.4); break
        except Exception:
            pass
        time.sleep(0.5)
    try: v, msg = SC.check(tag)
    except Exception as e: note(f'Could not hear the TB-03 over USB audio ({e})'[:160]); return 'ERROR'
    human = {
        'PATCHED': 'Audio verified: matches TB-(3)03 sound engine.',
        'STOCK': 'Audio verified: matches Roland stock 1.07 sound engine.',
        'PLAYING': 'TB-03 sequencer is playing — press RUN/STOP to pause, then check again.',
        'WAVE': 'Switch the waveform selector to square, then check again.',
        'INCONCLUSIVE': 'Audio check was inconclusive — unplug any Mix In audio, pause playback, and click Check again (or skip if it sounds right).',
        'UNEXPECTED': 'Audio check did not match closely — unplug any Mix In audio, pause playback, and click Check again (or skip if it sounds right).',
    }.get(v, f'Audio check: {v}')
    note(human); return v


def work(name, text, fn):
    """one background task at a time; its text is the page's headline while it runs"""
    if WORK: return
    WORK.update({'name': name, 'text': text})
    def run():
        try: fn()
        except SystemExit as e: note(f'{name}: {e}')
        except BaseException as e: note(f'{name} failed: {e!r}')
        finally: WORK.clear()
    threading.Thread(target=run, daemon=True).start()


def do_precheck():
    v = sound_check('pre'); F.state('verdict_pre.json', {'verdict': v, 'time': time.ctime()})
    if v in ('WAVE', 'PLAYING'): return                                                             # waits for user (pause sequencer or switch wave); page offers Check again
    if v == 'PATCHED' and target()['kind'] == 'patched' and not mode().get('force'): F.advance('already_patched'); return
    if v == 'PATCHED': note('precheck: unit already runs TB-(3)03 — continuing with upgrade')
    F.advance('prechecked')


def do_stage():
    t = target(); F.cmd_stage(NS(image=t['kind'], out=t['path'])); note('firmware image checked: ' + t['label'])


def do_verify():
    v = sound_check('post'); F.state('verdict_post.json', {'verdict': v, 'time': time.ctime()}); want = 'PATCHED' if target()['kind'] == 'patched' else 'STOCK'
    if v == want or v is None: F.advance('verified')
    if v == want and target()['kind'] == 'stock107': F.state('stock_flash_ok.json', {'ok': True, 'time': time.ctime(), 'by': 'sound check after the flash'})


def monitor():
    """what the page does by itself; nothing is written to the unit here. A drive is acted on once its file list has been the same for two looks"""
    seen = None
    while True:
        time.sleep(1.5)
        try:
            with LOCK:
                PF.tick()
                if PF.active(): continue
                h = hist()
                if 'inventory_ok' not in h:
                    if (F.usb_unit() or (mode().get('restore') and F.orig107_ok())) and not WORK: work('preflight', 'Checking the unit...', preflight)
                    continue
                if 'already_patched' in h or WORK: continue
                if 'prechecked' not in h:
                    vp = (F.state('verdict_pre.json') or {}).get('verdict')
                    if not SC.capable(): F.advance('prechecked')                                                            # no reference or no MIDI / audio here: skipped
                    elif mode().get('restore') and not F.usb_unit() and F.scan_volumes(): F.advance('prechecked')           # recovery straight into S1 update mode
                    elif F.usb_unit() and vp is None: work('precheck', 'Listening to the unit...', do_precheck)
                    elif vp not in (None, 'WAVE', 'PLAYING'): F.advance('prechecked')                                       # never wedge on a stale non-blocking verdict
                    elif not F.usb_unit() and F.scan_volumes(): F.advance('prechecked')                                      # the unit is already in a drive mode
                    continue
                if 'update_mode_seen' not in h and 'ejected' not in h:
                    vs = F.scan_volumes(); sig = [(v['name'], v['mode'], len(v['files'])) for v in vs]
                    if sig and sig == seen:
                        if 'unit_backup_done' not in h and len(vs) == 1 and vs[0]['mode'] == 'backup' and vs[0]['files']:
                            root = vs[0]['root']
                            work('backup', 'Copying your patterns from the unit...', lambda r=root: note(f'backup saved and checked: {len(F.copy_backup(r)[1])} files'))
                        elif len(vs) == 1 and vs[0]['mode'] == 'update' and ('unit_backup_done' in h or mode().get('restore')):
                            if 'unit_backup_done' not in h: F.advance('unit_backup_done')                                   # allow emergency S1 restore without backup mode
                            F.mark_update(vs[0]); note('update drive found')
                    seen = sig
                if 'update_mode_seen' in h and 'staged' not in h: work('stage', 'Checking the firmware image...', do_stage); continue
                if 'completed' in h and 'restarted' not in h and F.usb_unit(): F.advance('restarted'); note('the unit is back on USB')
                if 'restarted' in h and 'verified' not in h and not F.state('verdict_post.json'): work('verify', 'Listening to the unit...', do_verify)
        except BaseException as e: note('monitor: ' + repr(e))


def preflight():
    bad = [] if F.orig107_ok() else ['107']
    if bad and bad != MISSING: note('Roland 1.07 firmware (BQ2_UPD_107.BIN) missing or wrong')
    MISSING[:] = bad
    if bad: return
    for n in ('verdict_pre.json', 'verdict_post.json'):
        p = os.path.join(F.STATE, n)
        if os.path.exists(p): os.remove(p)
    F.state('inventory.json', {'time': time.ctime(), 'usb': F.usb_unit(), 'volumes': F.volumes(), 'files_ok': True}); F.advance('inventory_ok')
    with contextlib.redirect_stdout(io.StringIO()): F.cmd_backup(NS())
    note('unit and firmware files checked')


def headline(h, usb, vols, w, t):
    v = (F.state('verdict_pre.json') or {}).get('verdict'); vp = (F.state('verdict_post.json') or {}).get('verdict'); bk = next((x for x in vols if x['mode'] == 'backup'), None); up = next((x for x in vols if x['mode'] == 'update'), None)
    if not F.orig107_ok() and 'inventory_ok' not in h: return 'Place Roland’s official TB-03 v1.07 firmware (BQ2_UPD_107.BIN) in originals/ to prepare flashing.', 'action'
    if w: return w['text'], 'busy'
    if 'already_patched' in h: return 'This unit is already a TB-(3)03. Nothing to do.', 'done'
    if 'verified' in h: return ('Congratulations! Your TB-03 has now been upgraded to TB-(3)03.' if t['kind'] == 'patched' else 'Your unit is a Roland TB-03 again, running firmware 1.07.'), 'done'
    if 'restarted' in h: return ('Press RUN/STOP on the TB-03 to pause playback, then check again.' if vp == 'PLAYING' else 'The sound check could not hear the unit. Check that it is switched on and that this app may use the microphone, then check again.' if vp == 'ERROR' else 'Audio check was inconclusive — unplug any Mix In audio, pause playback, and click Check again (or skip if it sounds right).'), 'action' if vp not in ('ERROR',) else 'problem'
    if 'completed' in h: return 'Switch the unit off, wait a moment, then switch it on normally.', 'action'
    if 'ejected' in h: return 'Press WRITE/NEXT on the unit once. The display shows S2, counts up to 100 and shows OK. Do not touch the power.', 'caution'
    if 'staged' in h: return 'Ready to write ' + t['label'] + '.', 'action'
    if 'update_mode_seen' in h: return 'Checking the firmware image...', 'busy'
    if 'unit_backup_done' in h: return ('Update drive found.' if up else 'Switch the unit off, then on again while holding WRITE/NEXT. The display shows S1.'), 'action'
    if 'prechecked' in h: return ('Copying your patterns from the unit...' if bk else 'Switch the unit off, then on again while holding RUN/STOP.'), 'action'
    if 'local_backup_done' in h and v == 'PLAYING': return 'Press RUN/STOP on the TB-03 to pause playback, then check again.', 'action'
    if 'local_backup_done' in h and v == 'WAVE': return 'Set the waveform switch to square, then check again.', 'action'
    if 'local_backup_done' in h: return ('Copying your patterns from the unit...' if bk else 'Preparing sound check — keep the unit switched on...'), 'busy'
    return ('Checking the unit...' if usb else 'Connect the TB-03 by USB and switch it on.'), 'action'


def status():
    h = hist(); usb = F.usb_unit(); vols = [{k: v[k] for k in ('name', 'mode', 'files')} for v in F.scan_volumes()] if 'inventory_ok' in h else []; t = target(); w = dict(WORK)
    text, kind = headline(h, usb, vols, w, t); d = os.path.join(F.STATE, 'from_unit'); js = sorted(f for f in os.listdir(d) if f.endswith('.json')) if os.path.isdir(d) else []
    fx_avail = F.fx_available(); fx_locked = bool('ejected' in h and 'verified' not in h)
    # Once a flash has been written ('ejected' in h), report what was ACTUALLY written from stage.json, not the next run's selector!
    st = F.state('stage.json') or {}
    if 'ejected' in h and st.get('sha256'):
        t_info = {'kind': st.get('kind', t['kind']), 'label': 'Voice + FX Patched (1.07)' if st.get('fx') else 'Voice Patched (1.07)' if st.get('kind') == 'patched' else 'Stock Roland 1.07', 'fx': bool(st.get('fx')), 'sha256': st['sha256'][:16], 'ok': True}
    else:
        t_info = {'kind': t['kind'], 'label': t['label'], 'fx': bool(t.get('fx')), 'sha256': F.sha(t['path'])[:16] if t['path'] else F.KNOWN['107'][:16], 'ok': image_ok(t)}
    has_orig = F.orig107_ok()
    has_voice = bool(has_orig and os.path.exists(F.PATCHED) and os.path.exists(F.PATCHED + '.manifest.json'))
    fw_prep = {'orig_dir': os.path.relpath(F.ORIG, F.ROOT), 'orig_path': F.ORIG, 'has_orig': has_orig, 'has_voice': has_voice, 'has_fx': fx_avail,
               'ready': bool(has_orig and has_voice and fx_avail), 'building': bool(w.get('name') == 'build_fw'), 'error': BUILD_ERR}
    return {'history': h, 'usb': usb, 'volumes': vols, 'target': t_info,
            'fw_variant': {'fx': want_fx_default(), 'fx_available': fx_avail, 'locked': fx_locked},
            'fw_prep': fw_prep,
            'headline': text, 'tone': kind,
            'backup_files': len(json.load(open(os.path.join(d, js[-1])))) if js else 0, 'backup_expected': F.BACKUP_COUNT, 'restore': bool(mode().get('restore')), 'events': EVENTS[-30:], 'verdict_pre': (F.state('verdict_pre.json') or {}).get('verdict'), 'verdict_post': (F.state('verdict_post.json') or {}).get('verdict'), 'patterns': PF.view()}


def act(name, body):
    h = hist()
    if name == 'flash':
        uv = F.state('update_volume.json') or sys.exit('the update drive has not been seen yet'); F.cmd_flash(NS(volume=F.root_of(uv['volume']) or sys.exit('the update drive is not there any more'), yes=True))
    elif name == 'completed': F.advance('completed', need='ejected'); F.state('completion_note.json', {'time': time.ctime(), 'by': 'user: WRITE/NEXT steadily lit, flashing finished (own observation in the page)'}); note('flash finished (your confirmation)')
    elif name == 'restarted': F.advance('restarted', need='completed')
    elif name == 'recheck':
        for n in ('verdict_pre.json', 'verdict_post.json'):
            p = os.path.join(F.STATE, n)
            if os.path.exists(p): os.remove(p)
        s = F.state('session.json'); s['history'] = [x for x in s['history'] if x not in (('verified',) if 'restarted' in h else ('prechecked',))]; F.state('session.json', s)
    elif name == 'skip_verify':
        F.advance('verified', need='restarted'); note('verification skipped by user confirmation')
    elif name == 'build_firmware':
        if not F.orig107_ok(): sys.exit('Roland BQ2_UPD_107.BIN not found in originals/')
        work('build_fw', 'Building verified TB-(3)03 firmware images...', do_build_firmware)
    elif name == 'set_fw_variant':
        if 'ejected' in h and 'verified' not in h: sys.exit('cannot change firmware variant while a flash is in progress')
        want_fx = bool(body.get('fx'))
        if want_fx and not F.fx_available(): sys.exit('Voice + Effects firmware image is not built and audited yet')
        m = mode(); m['fx'] = want_fx; F.state('run_mode.json', m)
        # If currently at Step 04 (staged, before writing), immediately re-stage the newly selected image!
        if 'staged' in h and 'ejected' not in h:
            do_stage()
    elif name in ('new_run', 'restore'):
        if name == 'new_run' and 'verified' not in h and 'already_patched' not in h and h: sys.exit('the run is not finished')
        if name == 'restore' and not F.orig107_ok(): sys.exit('Roland 1.07 firmware (originals/BQ2_UPD_107.BIN) is required to restore')
        dst, moved = F.new_run()
        want_fx = False if name == 'restore' else (bool(body['fx']) if 'fx' in body else F.fx_available())
        F.state('run_mode.json', {'restore': name == 'restore', 'force': name == 'new_run', 'fx': want_fx}); note('new run: the old state is in ' + dst)
    elif name in ('pattern_add', 'pattern_move', 'pattern_remove', 'pattern_send', 'pattern_confirm', 'pattern_skip', 'pattern_reset', 'pattern_save_meta', 'pattern_toggle_fav', 'pattern_send_midi'): getattr(PF, name[8:])(body)
    else: sys.exit('unknown action')


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def ok(self, code, body, ctype='application/json'):
        b = body if isinstance(body, bytes) else body.encode(); self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)

    def local(self): return self.headers.get('Host', '') in (f'127.0.0.1:{PORT}', f'localhost:{PORT}')

    def do_GET(self):
        if not self.local(): return self.ok(403, 'no')
        path = self.path.split('?')[0]
        if path == '/': return self.ok(200, open(os.path.join(STATIC, 'index.html'), encoding='utf-8').read().replace('__TOKEN__', TOKEN), 'text/html; charset=utf-8')
        if path == '/api/midi_in':
            try: return self.ok(200, json.dumps({'ccs': PF.midi_poll()}))
            except Exception: return self.ok(200, json.dumps({'ccs': {}}))
        if path == '/api/status':
            try:
                with LOCK: body = json.dumps(status())
            except Exception as e: return self.ok(500, json.dumps({'error': repr(e)}))                 # the page shows the error instead of "not reachable"
            return self.ok(200, body)
        if path.startswith('/static/'):
            f = os.path.realpath(os.path.join(STATIC, path[8:])); ext = os.path.splitext(f)[1]
            if f.startswith(os.path.realpath(STATIC) + os.sep) and os.path.isfile(f) and ext in TYPES: return self.ok(200, open(f, 'rb').read(), TYPES[ext])
        if path == '/favicon.ico': return self.ok(204, b'', 'image/x-icon')
        self.ok(404, 'no')

    def do_POST(self):
        if not self.local() or self.headers.get('X-Token') != TOKEN: return self.ok(403, 'no')
        name = self.path.rsplit('/', 1)[-1]
        if name == 'upload_orig':
            try:
                cl = int(self.headers.get('Content-Length', 0))
                if cl <= 0 or cl > 16 * 1024 * 1024: return self.ok(200, json.dumps({'ok': False, 'log': 'File size must be under 16 MB.'}))
                raw = self.rfile.read(cl); data = raw
                if raw[:4] == b'PK\x03\x04':
                    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                        bins = [n for n in zf.namelist() if n.lower().endswith('.bin') and not n.startswith('__MACOSX/')]
                        if not bins: return self.ok(200, json.dumps({'ok': False, 'log': 'No .BIN firmware file found inside that .zip archive.'}))
                        data = zf.read(bins[0])
                h = hashlib.sha256(data).hexdigest()
                if len(data) != F.SIZE or h != F.KNOWN['107']:
                    old = next((v for v, want in F.KNOWN.items() if want == h), None)
                    msg = f'That is Roland TB-03 v{old[0]}.{old[1:]} — TB-(3)03 requires v1.07.' if old else 'That file does not match Roland’s official TB-03 v1.07 firmware (4.0 MB BQ2_UPD.BIN).'
                    return self.ok(200, json.dumps({'ok': False, 'log': msg}))
                os.makedirs(F.ORIG, exist_ok=True)
                dst = os.path.join(F.ORIG, 'BQ2_UPD_107.BIN')
                with open(dst + '.tmp', 'wb') as f: f.write(data)
                os.replace(dst + '.tmp', dst)
                with LOCK:
                    note('verified Roland TB-03 v1.07 base firmware — building TB-(3)03 images...')
                    work('build_fw', 'Building verified TB-(3)03 firmware images...', do_build_firmware)
                return self.ok(200, json.dumps({'ok': True, 'log': 'Verified Roland v1.07! Building TB-(3)03 firmware images...'}))
            except Exception as e:
                return self.ok(200, json.dumps({'ok': False, 'log': f'Could not read file: {e}'}))
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
        if name == 'pattern_midi_sync':
            try: PF.midi_sync(body); return self.ok(200, json.dumps({'ok': True, 'log': ''}))
            except SystemExit as e: return self.ok(200, json.dumps({'ok': False, 'log': str(e)}))
            except Exception as e: return self.ok(200, json.dumps({'ok': False, 'log': repr(e)}))
        buf = io.StringIO(); okk = True
        with LOCK, contextlib.redirect_stdout(buf):
            try: act(name, body)
            except SystemExit as e: okk = False; print('REFUSED:', e)
            except Exception as e: okk = False; print('ERROR:', repr(e))
        out = buf.getvalue()
        for l in out.splitlines(): note(l[:160])
        self.ok(200, json.dumps({'ok': okk, 'log': out}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=3030); ap.add_argument('--no-open', action='store_true'); ap.add_argument('--image', default='auto', choices=('auto', 'stock107', 'patched')); a = ap.parse_args(); PORT = a.port; IMAGE = a.image; PF.LOCK = LOCK; PF.NOTE = note
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H); threading.Thread(target=monitor, daemon=True).start(); print(f'TB-(3)03 firmware utility: http://127.0.0.1:{PORT}/  (Ctrl-C to stop)')
    if not a.no_open: threading.Timer(0.5, lambda: webbrowser.open(f'http://127.0.0.1:{PORT}/')).start()
    srv.serve_forever()
