"""the flash page's runtime without a unit: a fake drive, a fake MIDI port and a temporary state folder stand in for the hardware, and the real flow code runs against them.
Also checks that the runtime imports nothing but the standard library (the page's server is started with -S, which hides every installed package).
    python3 tests/test_fake_unit.py"""
import contextlib, glob, io, json, os, shutil, subprocess, sys, tempfile, threading, time, unittest, urllib.request, warnings
warnings.simplefilter('ignore', ResourceWarning)                                                      # the runtime reads small files with open().read(); CPython closes them at once
from types import SimpleNamespace as NS
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); TOOLS = os.path.join(ROOT, 'tools')
TMP = tempfile.mkdtemp(prefix='tb03test_'); os.environ['TB03_STATE'] = os.path.join(TMP, 'state'); sys.path.insert(0, TOOLS)
import tb03_hw as hw, tb03_flash as F, tb03_pattern_flow as PF, tb03_prm as P

REAL = [d for d in sorted(glob.glob(os.path.join(ROOT, 'flash_state', 'from_unit', 'backup_*'))) if os.path.isdir(d)]                # a real backup of a unit: the sample content of the fake backup drive
MOUNTS = {}; SNAP = {}


def drive(name, files):
    root = os.path.join(TMP, 'mnt', name); shutil.rmtree(root, ignore_errors=True)
    for rel, data in files.items():
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True); open(os.path.join(root, rel), 'wb').write(data)
    return root


def backup_drive():
    root = os.path.join(TMP, 'mnt', 'TB-03'); shutil.rmtree(root, ignore_errors=True); shutil.copytree(REAL[-1], os.path.join(root, 'BACKUP')); return root


def fake_eject(root):
    folder = os.path.join(root, 'BACKUP'); SNAP.clear()
    if os.path.isdir(folder): SNAP.update({f: open(os.path.join(folder, f), 'rb').read() for f in os.listdir(folder)})                  # what the unit would have seen when WRITE/NEXT is pressed
    for k in [k for k, v in MOUNTS.items() if v == root]: del MOUNTS[k]
    shutil.rmtree(root, ignore_errors=True); return not os.path.isdir(root)


class FakeIn:
    notes = []

    def __init__(self, part=None): self.sent = False
    def poll(self):
        if self.sent: return []
        self.sent = True; return [bytes([0x90, n, 100]) for n in FakeIn.notes]
    def close(self): pass


def setUpModule():
    hw.mounts = lambda: dict(MOUNTS); hw.eject = fake_eject; hw.audio_inputs = lambda: []; hw.disk_info = lambda root: {}; F.disk_info = hw.disk_info; PF.NOTE = lambda *_: None


@unittest.skipUnless(REAL, 'needs a real backup in flash_state/from_unit')
class Patterns(unittest.TestCase):
    def setUp(self): shutil.rmtree(F.STATE, ignore_errors=True); MOUNTS.clear(); PF.reset({}); shutil.copytree(REAL[-1], PF.MIRROR)                    # the page has seen the unit's patterns by then

    def upload(self):
        PF.add({'id': 'acidvoice', 'force': True}); item = PF.run()['queue'][0]; MOUNTS['TB-03'] = backup_drive(); PF.send({}); PF.tick(); PF.tick()          # the drive must look the same twice before anything is written
        return item

    def test_upload_writes_reads_back_ejects(self):
        item = self.upload(); r = PF.run(); self.assertEqual(r['phase'], 'wait_write', r.get('error')); self.assertEqual(MOUNTS, {})
        self.assertEqual(SNAP[PF.fname(item['g'], item['s'], item['p'])], P.dump(PF.LIBRARY['acidvoice'][2]())); self.assertEqual(len(SNAP), 103)                         # the pattern is on the drive when it is ejected, and the other files are untouched
        self.assertEqual(len(os.listdir(r['backup'])), 103); self.assertTrue(os.path.isdir(PF.BACKUPS))

    def test_a_filled_slot_is_not_overwritten_unasked(self):
        PF.add({'id': 'acidvoice', 'force': True}); r = PF.run(); q = r['queue'][0]; g, s, p = next((g, s, p) for g in (1, 2, 3, 4) for s in (1, 2, 3) for p in range(1, 9) if PF.note_count(os.path.join(REAL[-1], PF.fname(g, s, p))))
        q.update(g=g, s=s, p=p, replace=False); PF.save(r)                                                                                          # a slot that holds a pattern, without consent to replace it
        MOUNTS['TB-03'] = backup_drive(); PF.send({}); PF.tick(); PF.tick(); r = PF.run(); self.assertEqual(r['phase'], 'failed'); self.assertIn('holds a pattern', r['error']); self.assertEqual(len(MOUNTS), 1)

    def test_verify_hears_the_notes(self):
        item = self.upload(); PF.confirm({}); self.assertEqual(PF.run()['phase'], 'wait_restart')
        hw.audio_inputs = lambda: ['TB-03']; hw.MidiIn = FakeIn; FakeIn.notes = PF.expected_notes(item); PF.tick(); self.assertEqual(PF.run()['phase'], 'verify')
        PF.tick(); end = time.time() + 5
        while time.time() < end and PF.run()['phase'] != 'done': time.sleep(0.05)
        self.assertEqual(PF.run()['phase'], 'done'); self.assertTrue(PF.run()['verified']); hw.audio_inputs = lambda: []

    def test_without_midi_the_page_asks_you_to_listen(self):
        self.upload(); PF.confirm({}); hw.audio_inputs = lambda: ['TB-03']
        def no_port(part=None): raise OSError('no MIDI input port named TB-03')
        hw.MidiIn = no_port; PF.tick(); PF.tick(); end = time.time() + 5
        while time.time() < end and not PF.run().get('nolisten'): time.sleep(0.05)
        self.assertTrue(PF.view()['nolisten']); self.assertEqual(PF.run()['phase'], 'verify'); PF.skip({}); self.assertEqual(PF.run()['phase'], 'done'); hw.audio_inputs = lambda: []


class Firmware(unittest.TestCase):
    def test_flash_writes_checks_and_ejects(self):
        shutil.rmtree(F.STATE, ignore_errors=True); MOUNTS.clear(); F.state('inventory.json', {'volumes': []}); F.advance('inventory_ok')
        with contextlib.redirect_stdout(io.StringIO()):
            F.cmd_backup(NS())
            if REAL:
                MOUNTS['TB-03'] = backup_drive(); (v,) = F.scan_volumes(); self.assertEqual(v['mode'], 'backup'); F.copy_backup(v['root']); fake_eject(v['root'])
            else: F.advance('unit_backup_done')
            root = drive('TB-03', {'ROMINFO.TXT': b'fake rom info', '.Spotlight-V100/x': b'index', '._junk': b'x'}); MOUNTS['TB-03'] = root
            (v,) = F.scan_volumes(); self.assertEqual(v['mode'], 'update'); F.mark_update(v); F.cmd_stage(NS(image='stock107', out=None))
            with self.assertRaises(SystemExit): F.cmd_flash(NS(volume=os.path.join(TMP, 'mnt', 'other'), yes=True))                        # not the drive the page classified
            with self.assertRaises(SystemExit): F.cmd_flash(NS(volume=root, yes=False))
            F.cmd_flash(NS(volume=root, yes=True))
        self.assertEqual(MOUNTS, {}); self.assertIn('ejected', F.state('session.json')['history']); self.assertTrue(F.state('flash_log.json')['readback_ok'])
        self.assertFalse(os.path.exists(os.path.join(root, '.Spotlight-V100')) or os.path.exists(os.path.join(root, '._junk')))


class StdlibOnly(unittest.TestCase):
    def test_server_runs_without_installed_packages(self):
        port = 3900 + os.getpid() % 90; env = dict(os.environ, TB03_STATE=os.path.join(TMP, 'state_boot'))
        p = subprocess.Popen([sys.executable, '-S', os.path.join(TOOLS, 'tb03_flash_gui.py'), '--no-open', '--port', str(port)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            end = time.time() + 15; body = None
            while time.time() < end and body is None:
                try: body = json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/api/status', timeout=3))
                except OSError: time.sleep(0.3)
            self.assertIsNotNone(body, 'the server did not answer'); self.assertIn('patterns', body); self.assertGreaterEqual(len(body['patterns']['library']), 2)
        finally:
            p.terminate(); out = p.communicate(timeout=5)[0].decode()
        self.assertNotIn('Traceback', out)


if __name__ == '__main__':
    try: unittest.main(verbosity=2)
    finally: shutil.rmtree(TMP, ignore_errors=True)
