#!/usr/bin/env python3
"""tb03_flash.py: the TB-03 firmware flash, in steps that each check the one before. Standard library only. Nothing here flashes unless `flash` is run with --yes and every earlier step has left its marker.
    python3 tools/tb03_flash.py inventory                     read-only: the unit on USB / MIDI / audio, the files we hold and their hashes
    python3 tools/tb03_flash.py baseline [--tag before]       the unit's sound at fixed settings (MIDI notes + USB audio), saved for the before / after comparison
    python3 tools/tb03_flash.py backup                        copy every original firmware and the staged file to flash_state/backup with a hash manifest
    python3 tools/tb03_flash.py stage --image stock107|patched [--out ...]   put the file to flash at flash_state/stage/BQ2_UPD.BIN and check it (container, size, hash); `patched` also needs a finished stock flash
    python3 tools/tb03_flash.py volume                        read-only: the new drive that appears when the unit is in its update mode; copies what Roland's Updater offers (BACKUP/, ROMINFO.TXT) to flash_state/from_unit
    python3 tools/tb03_flash.py flash --volume <drive> --yes  copy the staged file to the update drive, read it back, remove the system's hidden files, eject
    python3 tools/tb03_flash.py verify [--tag after]          wait for the unit, repeat the baseline, compare; a verified stock flash unlocks `stage patched`
The update mode's button combination is Roland's (their update instructions); this script never assumes it."""
import argparse, glob, hashlib, json, math, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
STATE = os.environ.get('TB03_STATE') or os.path.join(ROOT, 'flash_state'); ORIG = os.path.join(ROOT, 'originals')                # TB03_STATE: another state folder, for tests
KNOWN = {'104': '8eb6016b45dc3617d7144f37683ddc20a0d680bf27c5a5c306d7bd4f568e11a5', '105': '3770b9469b3af8f39b0ddbbedbbe6dd6801138876741fee2eeaf66b316f124ff',
         '106': 'f0dca0e0aa12f4afc86502a9728f1f1db9cb9846c05f8988d0d22968a7c4a26e', '107': '48ace596cf4023d8365fd4524a8468a09dcdbd8eae8cd1beb611777ff7d11b48'}    # Roland's BQ2_UPD.BIN per version (report section 2)
SIZE = 4194320                                                                                      # the file size
import tb03_hw as hw
USB, HIDDEN, DRY = hw.USB, hw.HIDDEN, ((17, 0), (19, 0), (18, 127), (104, 64))                       # DRY: channel-2 controllers for dry effects + centered Tune (CC 104 = 64)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def state(name, data=None):
    os.makedirs(STATE, exist_ok=True); p = os.path.join(STATE, name); os.makedirs(os.path.dirname(p), exist_ok=True)
    if data is None:
        if not os.path.exists(p): return None
        with open(p) as f: return json.load(f)
    with open(p + '.tmp', 'w') as f: json.dump(data, f, indent=1)
    os.replace(p + '.tmp', p); return data                                                                    # replaced in one step: a reader never sees a half-written file


usb_unit = hw.usb_unit                                                                              # the TB-03 in the USB registry: {'product', 'bcdDevice', 'serial_tail'} or None


def volumes(): return sorted(hw.mounts())


def root_of(name):
    """the mount point of the drive with this name, or None"""
    return hw.mounts().get(name)


ARCHIVE_FILES = ('session.json', 'inventory.json', 'backup_done.json', 'baseline_before.json', 'baseline_after.json', 'completion_note.json', 'flash_log.json', 'stage.json', 'update_volume.json', 'verdict_pre.json', 'verdict_post.json')
PATCHED = os.path.join(STATE, 'patched', 'BQ2_UPD_107_voice.BIN')
PATCHED_FX = os.path.join(STATE, 'patched', 'BQ2_UPD_107_voice_fx.BIN')


_FX_AVAIL_CACHE = {}


def orig107_ok():
    p = os.path.join(ORIG, 'BQ2_UPD_107.BIN')
    return os.path.exists(p) and os.path.getsize(p) == SIZE and sha(p) == KNOWN['107']


def fx_available():
    """True when Roland's 1.07 base, the Voice + Effects image, and its manifest exist and pass check_patched (cached by mtime+size)"""
    if not (orig107_ok() and os.path.exists(PATCHED_FX) and os.path.exists(PATCHED_FX + '.manifest.json')):
        return False
    st = os.stat(PATCHED_FX); mst = os.stat(PATCHED_FX + '.manifest.json')
    key = (st.st_mtime_ns, st.st_size, mst.st_mtime_ns, mst.st_size)
    if key not in _FX_AVAIL_CACHE:
        _FX_AVAIL_CACHE.clear()
        _FX_AVAIL_CACHE[key] = not check_patched(PATCHED_FX, PATCHED_FX + '.manifest.json')[0]
    return _FX_AVAIL_CACHE[key]


def new_run():
    """move the state of a finished run to flash_state/archive/<time> so the next run starts clean; recordings, references and the stock-flash approval stay where they are"""
    dst = os.path.join(STATE, 'archive', time.strftime('%Y%m%d_%H%M%S')); moved = []
    for n in ARCHIVE_FILES + ('from_unit', 'stage', 'backup'):
        p = os.path.join(STATE, n)
        if os.path.exists(p): os.makedirs(dst, exist_ok=True); shutil.move(p, os.path.join(dst, n)); moved.append(n)
    return dst, moved


def target_image(with_fx=False):
    """what the page flashes: the audited patched image when it and its manifest exist, else Roland's own 1.07 file"""
    if with_fx and fx_available(): return 'patched', PATCHED_FX
    if orig107_ok() and os.path.exists(PATCHED) and os.path.exists(PATCHED + '.manifest.json'): return 'patched', PATCHED
    return 'stock107', None



def cmd_inventory(a):
    print('USB unit :', usb_unit() or 'not found')
    try: ports = hw.midi_ports(); print('MIDI     :', [n for n in ports['out'] if hw.NAME in n] or 'no TB-03 port'); print('audio    :', [n for n in hw.audio_inputs() if hw.NAME in n] or 'no TB-03 device')
    except Exception as e: print('MIDI / audio: not available on this computer:', repr(e))
    ok = orig107_ok()
    for v, want in KNOWN.items():
        p = os.path.join(ORIG, f'BQ2_UPD_{v}.BIN')
        if not os.path.exists(p) and v != '107': continue
        have = sha(p) if os.path.exists(p) else None
        good = have == want and os.path.getsize(p) == SIZE
        if v == '107': ok = good
        print(f'firmware {v[0]}.{v[1:]}: {"OK  " if good else "FAIL"} {p}')
    state('inventory.json', {'time': time.ctime(), 'usb': usb_unit(), 'volumes': volumes(), 'files_ok': ok}); advance('inventory_ok')
    print('\nNext: tell me the firmware version the unit shows (version display per the Owner\'s Manual); `backup`, then `baseline --tag before`.' if ok else '\nFix the files first.')


def cmd_baseline(a):
    import tb03_soundcheck as SC
    fs = SC.FS; out = {}
    for name, note, vel in (('note36', 36, 100), ('note48', 48, 110), ('note60', 60, 100)):
        x = SC.play_and_record([(0, bytes([0x91, note, vel])), (500, bytes([0x81, note, 0]))], 2600, lead=0.4, tail=0.0); w = x[int(0.5 * fs):int(0.9 * fs)]; X = SC.fft(w)
        rms = lambda s: math.sqrt(sum(v * v for v in s) / len(s))
        out[name] = {'rms_note': rms(w), 'rms_tail': rms(x[int(1.3 * fs):]), 'peak': max(abs(v) for v in x), 'f0_hz': max(range(len(w) // 2 + 1), key=lambda k: abs(X[k])) * fs / len(w)}
        print(name, {k: round(v, 4) for k, v in out[name].items()})
    state(f'baseline_{a.tag}.json', out); print('saved flash_state/baseline_%s.json' % a.tag)


def cmd_backup(a):
    d = os.path.join(STATE, 'backup'); os.makedirs(d, exist_ok=True); man = {}
    for v in KNOWN:
        src = os.path.join(ORIG, f'BQ2_UPD_{v}.BIN')
        if not os.path.exists(src) and v != '107': continue
        dst = os.path.join(d, os.path.basename(src)); shutil.copy2(src, dst)
        man[os.path.basename(src)] = sha(dst); assert man[os.path.basename(src)] == KNOWN[v], src
    state('backup/manifest.json', man); state('backup_done.json', {'time': time.ctime(), 'files': man}); advance('local_backup_done')
    print('copied and hash-checked:', *man, sep='\n  '); print('\nStill by hand: the unit\'s patterns / settings (no way for me to read them), see the checklist in the notes I gave you.')


ALLOWED_VA = (0x6014C000, 0x60150000)                                                                # the only decoded-Appli addresses a patch may change: the effects / voice DSP program area


def check_patched(path, manifest_path):
    """the problems found in a patched BQ2_UPD.BIN, using only the stock 1.07 file and the manifest tb03_pack.py wrote (no emulator): same size, boot area / Updater / sub-CPU partitions / trailer byte-identical, header sizes and sums consistent, the decoded Appli differs from stock in exactly the manifest's byte ranges and only inside the allowed area"""
    import tb03_container as C
    bad = []; d = open(path, 'rb').read(); base = open(os.path.join(ORIG, 'BQ2_UPD_107.BIN'), 'rb').read(); man = json.load(open(manifest_path)); h = lambda b: hashlib.sha256(bytes(b)).hexdigest()
    if h(base) != KNOWN['107'] or man['base_sha256'] != KNOWN['107']: bad.append('the base is not Roland\'s 1.07 file')
    if h(d) != man['patched_sha256']: bad.append('the file does not match the manifest hash')
    if len(d) != SIZE: bad.append(f'size {len(d)}')
    pa, pb = C.parse(base), C.parse(d)
    if [p['name'] for p in pb] != ['BQ2:Updater', 'BQ2:SUB-CPU', 'BQ2:Appli']: return bad + ['partition list differs'], {}
    ap_a = next(p for p in pa if p['name'] == 'BQ2:Appli'); ap_b = next(p for p in pb if p['name'] == 'BQ2:Appli')
    for p in pb: 
        if sum(C.payload_of(d, p)) & 0xFFFFFFFF != p['checksum']: bad.append('byte-sum of ' + p['name'])
    if d[:ap_a['offset']] != base[:ap_a['offset']]: bad.append('boot area / Updater / sub-CPU region differs from stock')
    end = ap_a['offset'] + ap_a['hdr_size'] + max(ap_a['payload_size'], ap_b['payload_size'])
    if d[end:] != base[end:]: bad.append('bytes after the Appli payload differ from stock')
    if ap_b['decoded_size'] != ap_a['decoded_size']: bad.append('decoded size changed')
    ia, ib = C.decode_partition(base, ap_a)[0], C.decode_partition(d, ap_b)[0]
    if h(ia) != man['appli_base_sha256'] or h(ib) != man['appli_patched_sha256']: bad.append('decoded Appli hashes differ from the manifest')
    runs = []
    for i in (i for i in range(len(ia)) if ia[i] != ib[i]):
        if runs and i == runs[-1][1] + 1: runs[-1][1] = i
        else: runs.append([i, i])
    got = [(0x60000000 + s, e - s + 1, h(ib[s:e + 1])) for s, e in runs]; want = [(r['va'], r['len'], r['new_sha256']) for r in man['runs']]
    if got != want: bad.append(f'changed ranges differ from the manifest ({len(got)} against {len(want)})')
    allowed = ([ALLOWED_VA]
               + ([(0x60150090, 0x6015009c), (0x60150834, 0x60150840)] if man.get('fx_od_hex_sha256') else [])
               + ([(0x6014bb6c, 0x6014bbc4), (0x60150b7c, 0x60151f20)] if man.get('fx_stage2_sha256') else []))
    out = [(va, n) for va, n, _ in got if not any(lo <= va and va + n <= hi for lo, hi in allowed)]
    if out: bad.append(f'changes outside the allowed area: {[(hex(a), n) for a, n in out[:3]]}')
    return bad, {'changed_bytes': sum(n for _, n, _ in got), 'runs': len(got), 'span': (hex(got[0][0]), hex(got[-1][0] + got[-1][1])) if got else None}


def cmd_stage(a):
    import tb03_container as C
    if a.image == 'stock107': src = os.path.join(ORIG, 'BQ2_UPD_107.BIN')
    else:
        if not (state('stock_flash_ok.json') or {}).get('ok'): sys.exit('refused: the unchanged 1.07 must be flashed and verified first')
        src = a.out or sys.exit('patched needs --out (the file tb03_pack.py wrote; its .manifest.json must sit beside it)')
        bad, summ = check_patched(src, src + '.manifest.json')
        if bad: sys.exit('refused: the patched file failed its checks: ' + '; '.join(bad)); 
        print('patched file checks passed:', summ)
    d = open(src, 'rb').read(); assert len(d) == SIZE, f'size {len(d)}'
    parts = C.parse(d); assert [p['name'] for p in parts] == ['BQ2:Updater', 'BQ2:SUB-CPU', 'BQ2:Appli'], [p['name'] for p in parts]
    for p in parts:
        assert sum(C.payload_of(d, p)) & 0xFFFFFFFF == p['checksum'], 'byte-sum of ' + p['name']
    if a.image == 'stock107': assert hashlib.sha256(d).hexdigest() == KNOWN['107']
    dst = os.path.join(STATE, 'stage', 'BQ2_UPD.BIN'); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
    is_fx = a.image == 'patched' and os.path.abspath(src) == os.path.abspath(PATCHED_FX)
    lbl = 'TB-(3)03 firmware (Voice + Effects)' if is_fx else 'TB-(3)03 firmware (Voice only)' if a.image == 'patched' else 'Roland TB-03 firmware 1.07'
    state('stage.json', {'kind': a.image, 'sha256': sha(dst), 'label': lbl, 'fx': is_fx, 'time': time.ctime()}); advance('staged'); print('staged', dst, sha(dst)[:16], 'kind', a.image, 'fx', is_fx)


def advance(to, need=None):
    """the session state: each step names the state it needs; nothing skips a step"""
    s = state('session.json') or {'state': 'new', 'history': []}
    if need and need not in s['history']: sys.exit(f'refused: the step `{need}` has not been done in this session')
    if to not in s['history']: s['history'].append(to)
    s['state'] = to; state('session.json', s)


disk_info = hw.disk_info


def visible(rel): return not any(p.startswith(('.', '$')) or p == 'System Volume Information' for p in rel.split(os.sep))


def scan_volumes():
    """mounted TB-03 USB drives; the BACKUP folder tells backup mode from update mode (both show a drive called TB-03)"""
    out = []
    for v, root in sorted(hw.mounts().items()):
        if v != 'TB-03' and not v.startswith('TB-03'): continue                                     # never walk unrelated mounted drives (e.g. Time Machine HDD!)
        files = []
        try:
            for e in os.listdir(root):
                if not visible(e): continue
                p = os.path.join(root, e)
                if os.path.isdir(p) and e == 'BACKUP':
                    for f in os.listdir(p):
                        if visible(f): files.append(os.path.join(e, f))
                elif os.path.isfile(p):
                    files.append(e)
        except OSError:
            files = []
        out.append({'name': v, 'root': root, 'info': disk_info(root), 'files': files, 'mode': 'backup' if os.path.isdir(os.path.join(root, 'BACKUP')) else 'update'})
    return out


EXPECTED_BACKUP = {f'TB03_TRACK{i}.PRM' for i in range(1, 8)} | {f'TB03_PTN{b}_{p:02d}.PRM' for b in range(1, 5) for p in range(1, 25)}      # what this unit's backup mode listed: 7 tracks and 4 banks of 24 patterns
BACKUP_COUNT = len(EXPECTED_BACKUP)


def check_backup(folder, source=None):
    """the problems found in a saved backup folder (an empty list = fine): the exact file set; every file is the unit's text format (patterns: 16 STEP lines with note / accent / slide fields, END_STEP, TRIPLET; tracks: BARS, DS_BAR, 256 BAR lines); no empty or erased files; and, if the drive is still there, the same bytes as on it"""
    import re
    names = set(os.listdir(folder)); bad = []
    if names != EXPECTED_BACKUP: bad.append(f'file set differs: missing {sorted(EXPECTED_BACKUP - names)}, unexpected {sorted(names - EXPECTED_BACKUP)}')
    for n in sorted(names & EXPECTED_BACKUP):
        b = open(os.path.join(folder, n), 'rb').read()
        if not b or set(b) == {0xFF}: bad.append(f'{n}: empty or erased'); continue
        if source and open(os.path.join(source, n), 'rb').read() != b: bad.append(f'{n}: differs from the drive')
        try: t = b.decode('ascii')
        except UnicodeDecodeError: bad.append(f'{n}: not text'); continue
        if 'PTN' in n:
            steps = re.findall(r'^STEP (\d+)\t= STATE=\d NOTE=(\d+) ACCENT=[01] SLIDE=[01]$', t, re.M)
            if [int(s[0]) for s in steps] != list(range(1, 17)) or 'END_STEP' not in t or 'TRIPLET' not in t or any(int(s[1]) > 127 for s in steps): bad.append(f'{n}: not a valid pattern')
        elif not ('BARS' in t and 'DS_BAR' in t and [int(x) for x in re.findall(r'^BAR (\d+)\t', t, re.M)] == list(range(1, 257))): bad.append(f'{n}: not a valid track')
    return bad, len(names)


def copy_backup(root):
    dst = os.path.join(STATE, 'from_unit', time.strftime('backup_%Y%m%d_%H%M%S')); shutil.copytree(os.path.join(root, 'BACKUP'), dst); man = {}
    for dp, dn, fn in os.walk(dst):
        for f in fn:
            q = os.path.join(dp, f); rel = os.path.relpath(q, dst); man[rel] = sha(q); assert man[rel] == sha(os.path.join(root, 'BACKUP', rel)), 'copy differs: ' + rel
    bad, n_files = check_backup(dst, os.path.join(root, 'BACKUP'))
    if bad: raise AssertionError('backup check failed: ' + '; '.join(bad[:5]))
    state(os.path.join('from_unit', os.path.basename(dst) + '.json'), man); advance('unit_backup_done'); return dst, man


def mark_update(v):
    info = {}
    for rel in ('ROMINFO.TXT', 'BQ2_ROM.BIN'):
        p = os.path.join(v['root'], rel)
        if os.path.isfile(p):
            dst = os.path.join(STATE, 'from_unit', 'update_' + rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(p, dst); info[rel] = open(dst, errors='replace').read()[:300] if rel.endswith('.TXT') else f'{os.path.getsize(dst)} bytes'
    state('update_volume.json', {'volume': v['name'], 'info': v['info'], 'files': v['files'], 'rominfo': info}); advance('update_mode_seen', need='unit_backup_done')


def cmd_volume(a):
    """read-only unless the unit is in its backup mode, where the BACKUP folder is copied off and checked"""
    vs = scan_volumes(); print('new drives since `inventory`:', [v['name'] for v in vs] or 'none (is the unit in a USB mode?)')
    for v in vs:
        print('\n==', v['root'], v['info'])
        for f in v['files']: print('  ', f, os.path.getsize(os.path.join(v['root'], f)))
        if v['mode'] == 'backup':
            dst, man = copy_backup(v['root']); print('BACKUP MODE: copied and re-hashed', len(man), 'files ->', dst); print('Now power-cycle the unit, then enter its update mode and run `volume` again.')
        else: mark_update(v); print('no BACKUP folder: taken as the UPDATE mode drive (nothing written)')


def cmd_flash(a):
    if not a.yes: sys.exit('refused: --yes is required')
    stg = state('stage.json') or sys.exit('refused: nothing staged'); bk = state('backup_done.json') or sys.exit('refused: `backup` not done')
    uv = state('update_volume.json') or sys.exit('refused: `volume` has not seen the update-mode drive')
    if os.path.normpath(a.volume) != os.path.normpath(root_of(uv['volume']) or '') or not os.path.isdir(a.volume): sys.exit('refused: not the drive `volume` classified as the update drive')
    if os.path.isdir(os.path.join(a.volume, 'BACKUP')): sys.exit('refused: this drive has a BACKUP folder (backup mode)')
    src = os.path.join(STATE, 'stage', 'BQ2_UPD.BIN'); assert sha(src) == stg['sha256'], 'staged file changed'
    advance('flash_started', need='update_mode_seen')
    hw.quiet(a.volume); dst = os.path.join(a.volume, 'BQ2_UPD.BIN'); print('writing', stg['kind'], '->', dst)
    hw.write_file(dst, open(src, 'rb').read())                                                          # plain bytes, pushed to the disk: no extended attributes, no Finder metadata
    for h in HIDDEN:
        p = os.path.join(a.volume, h)
        if os.path.exists(p): shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    for f in glob.glob(os.path.join(a.volume, '._*')): os.remove(f)
    for f in glob.glob(os.path.join(a.volume, '.Trash-*')): shutil.rmtree(f, ignore_errors=True)       # the Linux file managers' trash folder
    back = sha(dst); ok = back == stg['sha256']; print('read-back', 'MATCH' if ok else 'MISMATCH', '; files on the drive:', os.listdir(a.volume))
    state('flash_log.json', {'kind': stg['kind'], 'time': time.ctime(), 'readback_ok': ok})
    if not ok: sys.exit('read-back differs: do NOT start the flash; run `volume` again after re-entering update mode')
    if not hw.eject(a.volume): sys.exit('eject failed: do NOT press the flash button')
    advance('ejected')
    print('\nThe file is on the unit and the drive is ejected. Starting the flash is a button press on the unit (Roland\'s procedure); do not remove power until it has finished. Then power-cycle and run `verify`.')


def cmd_verify(a):
    advance('verify_started', need='ejected'); t0 = time.time()
    while not usb_unit() and time.time() - t0 < 120: time.sleep(2)
    print('USB unit:', usb_unit() or 'NOT BACK'); time.sleep(3); cmd_baseline(argparse.Namespace(tag=a.tag))
    log = state('flash_log.json') or {}; b = state('baseline_before.json'); n = state(f'baseline_{a.tag}.json')
    if b:
        for k in b: print(k, 'rms ratio after/before', round(n[k]['rms_note'] / (b[k]['rms_note'] or 1), 3), 'f0', round(b[k]['f0_hz']), '->', round(n[k]['f0_hz']))
    if log.get('kind') == 'stock107' and log.get('readback_ok') and sys.stdin.isatty() and input('Does the unit display firmware 1.07 and play normally? [yes/no] ') == 'yes':
        state('stock_flash_ok.json', {'ok': True, 'time': time.ctime()}); print('stock 1.07 flash recorded: `stage patched` is now allowed.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest='cmd', required=True)
    for n_ in ('inventory', 'backup', 'volume'): s.add_parser(n_)
    b = s.add_parser('baseline'); b.add_argument('--tag', default='before')
    g = s.add_parser('stage'); g.add_argument('--image', choices=('stock107', 'patched'), required=True); g.add_argument('--out')
    f = s.add_parser('flash'); f.add_argument('--volume', required=True); f.add_argument('--yes', action='store_true')
    v = s.add_parser('verify'); v.add_argument('--tag', default='after')
    a = p.parse_args(); globals()['cmd_' + a.cmd](a)
