#!/usr/bin/env python3
"""tb03_hw.py: the computer's side of the unit, for the flash page. Standard library only (ctypes for the system's own MIDI and audio libraries); no packages to install.
What it offers, the same on macOS, Windows and Linux:
    usb_unit()   the TB-03 on USB (normal mode), or None
    mounts()     the drives that are mounted, {name: root}
    eject(root)  unmount a drive; True when it is gone
    write_file(path, data)   write, flush to the disk, read back; True when the bytes match
    MidiOut / MidiIn / Recorder   the unit's USB MIDI ports and its USB audio, found by name
Only macOS has been tried against a real unit; the Windows and Linux parts are written to the systems' documented interfaces and still have to be tried.
    python3 tools/tb03_hw.py            prints what this computer can see"""
import array, ctypes, ctypes.util, json, os, platform, re, struct, subprocess, sys, threading, time

USB = (0x0582, 0x01CD)                                                                              # the unit's USB vendor / product id
NAME = 'TB-03'
HIDDEN = ('.Spotlight-V100', '.fseventsd', '.Trashes', '.TemporaryItems', '.DS_Store', '.metadata_never_index')
MAC, WIN = sys.platform == 'darwin', sys.platform == 'win32'


def sh(*cmd, timeout=30):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError): return ''


# ---------------------------------------------------------------- USB and drives

_usb_seen = [0.0, None]


def usb_unit():
    """the TB-03 in the USB registry: {'product', 'bcdDevice', 'serial_tail'} or None (asked of the system at most every two seconds: on Windows it takes a PowerShell)"""
    if time.time() - _usb_seen[0] > 2: _usb_seen[:] = [time.time(), _usb_ask()]
    return _usb_seen[1]


def _usb_ask():
    if MAC:
        for b in sh('ioreg', '-r', '-c', 'IOUSBHostDevice', '-l', '-w0').split('+-o '):
            if f'"idVendor" = {USB[0]}' in b and f'"idProduct" = {USB[1]}' in b:
                g = lambda k: next((l.split('=', 1)[1].strip().strip('"') for l in b.splitlines() if f'"{k}"' in l), '?')
                return {'product': g('USB Product Name'), 'bcdDevice': g('bcdDevice'), 'serial_tail': g('USB Serial Number')[-6:]}
        return None
    if WIN:
        out = sh('powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_PnPEntity | Where-Object { $_.DeviceID -like 'USB\\VID_%04X&PID_%04X*' } | Select-Object Name,DeviceID,HardwareID | ConvertTo-Json" % USB, timeout=20)
        try: d = json.loads(out)
        except ValueError: return None
        d = d[0] if isinstance(d, list) and d else d
        if not isinstance(d, dict): return None
        rev = re.search(r'REV_(\w+)', ' '.join(d.get('HardwareID') or []) if isinstance(d.get('HardwareID'), list) else str(d.get('HardwareID')))
        return {'product': d.get('Name') or NAME, 'bcdDevice': rev.group(1) if rev else '?', 'serial_tail': str(d.get('DeviceID', ''))[-6:]}
    base = '/sys/bus/usb/devices'
    for dev in (os.listdir(base) if os.path.isdir(base) else []):
        rd = lambda k: open(os.path.join(base, dev, k)).read().strip() if os.path.exists(os.path.join(base, dev, k)) else '?'
        if rd('idVendor') == '%04x' % USB[0] and rd('idProduct') == '%04x' % USB[1]: return {'product': rd('product'), 'bcdDevice': rd('bcdDevice'), 'serial_tail': rd('serial')[-6:]}
    return None


def mounts():
    """the mounted drives as {name: root}"""
    if MAC: return {v: os.path.join('/Volumes', v) for v in os.listdir('/Volumes')}
    if WIN:
        k = ctypes.windll.kernel32; out = {}; mask = k.GetLogicalDrives(); label = ctypes.create_unicode_buffer(261); k.SetErrorMode(1)       # 1: no "insert a disk" dialogs for empty card readers
        for i in range(26):
            if mask >> i & 1:
                root = chr(65 + i) + ':\\'
                if k.GetVolumeInformationW(root, label, 261, None, None, None, None, 0): out[label.value or root[:2]] = root
        return out
    out = {}
    for l in open('/proc/mounts'):
        f = l.split()
        if len(f) > 1:
            mp = f[1].replace('\\040', ' ')
            if mp.startswith(('/media/', '/run/media/', '/mnt/')): out[os.path.basename(mp)] = mp
    return out


def disk_info(root):
    """what the system says about a drive (macOS only; empty elsewhere)"""
    if not MAC: return {}
    import plistlib
    try: d = plistlib.loads(subprocess.run(['diskutil', 'info', '-plist', root], capture_output=True).stdout)
    except Exception: return {}
    return {k: d.get(k) for k in ('VolumeName', 'FilesystemType', 'TotalSize', 'Internal', 'RemovableMediaOrExternalDevice', 'BusProtocol', 'DeviceNode', 'MediaName', 'WritableVolume')}


def quiet(root):
    """keep the system's indexer off a drive we are about to write to"""
    if MAC: sh('mdutil', '-i', 'off', root)


def eject(root):
    """unmount a drive and, where the system has one, power it down; True when it is gone"""
    if MAC: subprocess.run(['diskutil', 'eject', root], capture_output=True)
    elif WIN:
        sh('powershell', '-NoProfile', '-Command', "(New-Object -ComObject Shell.Application).Namespace(17).ParseName('%s').InvokeVerb('Eject')" % root[:2], timeout=30)
    else:
        dev = next((l.split()[0] for l in open('/proc/mounts') if len(l.split()) > 1 and l.split()[1].replace('\\040', ' ') == root), None)
        if dev and subprocess.run(['udisksctl', 'unmount', '-b', dev], capture_output=True).returncode: subprocess.run(['umount', root], capture_output=True)
        if dev: sh('udisksctl', 'power-off', '-b', re.sub(r'\d+$', '', dev))
    for _ in range(10):
        if not os.path.isdir(root): return True
        time.sleep(0.5)
    return not os.path.isdir(root)


def write_file(path, data):
    """write the bytes, push them to the disk, read them back; True when they match"""
    with open(path, 'wb') as f:
        f.write(data); f.flush()
        if MAC:
            import fcntl; fcntl.fcntl(f.fileno(), fcntl.F_FULLFSYNC)
        else: os.fsync(f.fileno())
    return open(path, 'rb').read() == data


# ---------------------------------------------------------------- MIDI and audio: shared pieces

def split_midi(buf):
    """whole channel messages from a raw MIDI byte stream (real-time bytes are dropped); returns (messages, leftover)"""
    out, cur = [], bytearray(); need = 0
    for b in buf:
        if b >= 0xF8: continue
        if b & 0x80: cur = bytearray([b]); need = 1 if (b & 0xF0) in (0xC0, 0xD0) else 2 if b < 0xF0 else 0; continue
        if cur and need:
            cur.append(b)
            if len(cur) == need + 1: out.append(bytes(cur)); cur = bytearray([cur[0]])
    return out, bytes(cur)


def match(names, part=NAME):
    return next((i for i, n in enumerate(names) if part.lower() in n.lower()), None)


class _Queue:
    def __init__(self): self.items = []; self.lock = threading.Lock()
    def put(self, m):
        with self.lock: self.items.append(m)
    def take(self):
        with self.lock: out, self.items = self.items, []
        return out


def _mono(frames, channels):
    """interleaved float samples to one channel, the mean of the channels"""
    if channels == 1: return frames
    return array.array('f', (sum(frames[i:i + channels]) / channels for i in range(0, len(frames) - channels + 1, channels)))


# ---------------------------------------------------------------- macOS: CoreMIDI, CoreAudio, AudioToolbox
if MAC:
    _fw = lambda n: ctypes.CDLL('/System/Library/Frameworks/%s.framework/%s' % (n, n))
    _cf, _cm, _ca, _at = _fw('CoreFoundation'), _fw('CoreMIDI'), _fw('CoreAudio'), _fw('AudioToolbox')
    _cf.CFStringCreateWithCString.restype = ctypes.c_void_p; _cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
    _cf.CFStringGetCString.restype = ctypes.c_ubyte; _cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
    _cf.CFRelease.argtypes = [ctypes.c_void_p]
    U32, VP = ctypes.c_uint32, ctypes.c_void_p
    for fn, res, args in (('MIDIClientCreate', ctypes.c_int32, [VP, VP, VP, ctypes.POINTER(U32)]), ('MIDIGetNumberOfDestinations', ctypes.c_ulong, []), ('MIDIGetNumberOfSources', ctypes.c_ulong, []),
                          ('MIDIGetDestination', U32, [ctypes.c_ulong]), ('MIDIGetSource', U32, [ctypes.c_ulong]), ('MIDIObjectGetStringProperty', ctypes.c_int32, [U32, VP, ctypes.POINTER(VP)]),
                          ('MIDIOutputPortCreate', ctypes.c_int32, [U32, VP, ctypes.POINTER(U32)]), ('MIDISend', ctypes.c_int32, [U32, U32, VP]), ('MIDIPacketListInit', VP, [VP]),
                          ('MIDIPacketListAdd', VP, [VP, ctypes.c_ulong, VP, ctypes.c_uint64, ctypes.c_ulong, ctypes.c_char_p]), ('MIDIInputPortCreate', ctypes.c_int32, [U32, VP, VP, VP, ctypes.POINTER(U32)]),
                          ('MIDIPortConnectSource', ctypes.c_int32, [U32, U32, VP]), ('MIDIPortDispose', ctypes.c_int32, [U32]), ('MIDIClientDispose', ctypes.c_int32, [U32])):
        f = getattr(_cm, fn); f.restype = res; f.argtypes = args
    _READ = ctypes.CFUNCTYPE(None, VP, VP, VP)

    def _cfs(s): return _cf.CFStringCreateWithCString(None, s.encode(), 0x08000100)

    def _pystr(ref):
        b = ctypes.create_string_buffer(512); return b.value.decode('utf-8', 'replace') if ref and _cf.CFStringGetCString(ref, b, 512, 0x08000100) else ''

    _client = []

    def _midi_client():
        if not _client:
            c = U32(); st = _cm.MIDIClientCreate(_cfs('tb03'), None, None, ctypes.byref(c))
            if st: raise OSError('CoreMIDI: no client (%d)' % st)
            _client.append(c.value)
        return _client[0]

    def _endpoints(sources):
        n, get = (_cm.MIDIGetNumberOfSources(), _cm.MIDIGetSource) if sources else (_cm.MIDIGetNumberOfDestinations(), _cm.MIDIGetDestination); prop = VP.in_dll(_cm, 'kMIDIPropertyDisplayName').value; out = []
        for i in range(n):
            e = get(i); r = VP()
            out.append((e, _pystr(r.value) if _cm.MIDIObjectGetStringProperty(e, prop, ctypes.byref(r)) == 0 else ''))
        return out

    def midi_ports(): return {'in': [n for _, n in _endpoints(True)], 'out': [n for _, n in _endpoints(False)]}

    class MidiOut:
        def __init__(self, part=NAME):
            eps = _endpoints(False); i = match([n for _, n in eps], part)
            if i is None: raise OSError('no MIDI output port named ' + part)
            self.dest = eps[i][0]; p = U32()
            if _cm.MIDIOutputPortCreate(_midi_client(), _cfs('tb03 out'), ctypes.byref(p)): raise OSError('CoreMIDI: no output port')
            self.port = p.value

        def send(self, data):
            data = bytes(data); buf = ctypes.create_string_buffer(len(data) + 64); pk = _cm.MIDIPacketListInit(ctypes.addressof(buf))
            _cm.MIDIPacketListAdd(ctypes.addressof(buf), len(buf), pk, 0, len(data), data)
            if _cm.MIDISend(self.port, self.dest, ctypes.addressof(buf)): raise OSError('CoreMIDI: send failed')

        def close(self): _cm.MIDIPortDispose(self.port)

    class MidiIn:
        def __init__(self, part=NAME):
            eps = _endpoints(True); i = match([n for _, n in eps], part)
            if i is None: raise OSError('no MIDI input port named ' + part)
            self.q = _Queue(); arm = platform.machine().startswith(('arm', 'aarch'))

            def read(lst, ref, conn):
                n = ctypes.c_uint32.from_address(lst).value; p = lst + 4
                for _ in range(n):
                    ln = ctypes.c_uint16.from_address(p + 8).value; self.q.put(ctypes.string_at(p + 10, ln)); p += 10 + ln
                    if arm: p = (p + 3) & ~3
            self.cb = _READ(read); port = U32()
            if _cm.MIDIInputPortCreate(_midi_client(), _cfs('tb03 in'), ctypes.cast(self.cb, VP), None, ctypes.byref(port)): raise OSError('CoreMIDI: no input port')
            self.port = port.value; _cm.MIDIPortConnectSource(self.port, eps[i][0], None); self.rest = b''

        def poll(self):
            """the channel messages that arrived since the last call"""
            raw = self.rest + b''.join(self.q.take()); out, self.rest = split_midi(raw); return out

        def close(self): _cm.MIDIPortDispose(self.port)

    class _Addr(ctypes.Structure): _fields_ = [('sel', U32), ('scope', U32), ('elem', U32)]
    fc = lambda s: int.from_bytes(s.encode(), 'big')
    for fn, args in (('AudioObjectGetPropertyDataSize', [U32, ctypes.POINTER(_Addr), U32, VP, ctypes.POINTER(U32)]), ('AudioObjectGetPropertyData', [U32, ctypes.POINTER(_Addr), U32, VP, ctypes.POINTER(U32), VP])):
        f = getattr(_ca, fn); f.restype = ctypes.c_int32; f.argtypes = args

    def _prop(obj, sel, scope='glob'):
        a = _Addr(fc(sel), fc(scope), 0); n = U32()
        if _ca.AudioObjectGetPropertyDataSize(obj, ctypes.byref(a), 0, None, ctypes.byref(n)): return None
        b = ctypes.create_string_buffer(n.value)
        return b.raw if _ca.AudioObjectGetPropertyData(obj, ctypes.byref(a), 0, None, ctypes.byref(n), b) == 0 else None

    def _inputs():
        """(device id, name, uid) of the audio devices that can record"""
        raw = _prop(1, 'dev#') or b''; out = []
        for i in range(len(raw) // 4):
            d = struct.unpack_from('<I', raw, 4 * i)[0]; s = _prop(d, 'stm#', 'inpt'); nm = _prop(d, 'lnam'); uid = _prop(d, 'uid ')
            if s and nm and uid: out.append((d, _pystr(struct.unpack('<Q', nm[:8])[0]), struct.unpack('<Q', uid[:8])[0]))
        return out

    def audio_inputs(): return [n for _, n, _ in _inputs()]

    class _ASBD(ctypes.Structure): _fields_ = [('rate', ctypes.c_double), ('fmt', U32), ('flags', U32), ('bpp', U32), ('fpp', U32), ('bpf', U32), ('ch', U32), ('bits', U32), ('res', U32)]
    class _Buf(ctypes.Structure): _fields_ = [('cap', U32), ('data', VP), ('size', U32), ('user', VP), ('pdc', U32), ('pd', VP), ('pdn', U32)]
    _AQCB = ctypes.CFUNCTYPE(None, VP, VP, ctypes.POINTER(_Buf), VP, U32, VP)
    for fn, args in (('AudioQueueNewInput', [ctypes.POINTER(_ASBD), VP, VP, VP, VP, U32, ctypes.POINTER(VP)]), ('AudioQueueSetProperty', [VP, U32, VP, U32]), ('AudioQueueAllocateBuffer', [VP, U32, ctypes.POINTER(ctypes.POINTER(_Buf))]),
                     ('AudioQueueEnqueueBuffer', [VP, ctypes.POINTER(_Buf), U32, VP]), ('AudioQueueStart', [VP, VP]), ('AudioQueueStop', [VP, ctypes.c_ubyte]), ('AudioQueueDispose', [VP, ctypes.c_ubyte])):
        f = getattr(_at, fn); f.restype = ctypes.c_int32; f.argtypes = args

    class Recorder:
        """records the unit's USB audio (float, mean of its channels) from start() to stop()"""
        def __init__(self, part=NAME, fs=44100, channels=2):
            devs = _inputs(); i = match([n for _, n, _ in devs], part)
            if i is None: raise OSError('no audio input named ' + part)
            self.fs, self.ch, self.chunks, self.aq = fs, channels, [], VP()
            fmt = _ASBD(float(fs), fc('lpcm'), 9, 4 * channels, 1, 4 * channels, channels, 32, 0)

            def cb(user, aq, buf, ts, n, pd):
                self.chunks.append(ctypes.string_at(buf.contents.data, n * self.ch * 4) if n else b''); _at.AudioQueueEnqueueBuffer(aq, buf, 0, None)
            self.cb = _AQCB(cb)
            if _at.AudioQueueNewInput(ctypes.byref(fmt), ctypes.cast(self.cb, VP), None, None, None, 0, ctypes.byref(self.aq)): raise OSError('CoreAudio: cannot open the input')
            uid = VP(devs[i][2])
            if _at.AudioQueueSetProperty(self.aq, fc('aqcd'), ctypes.byref(uid), 8): raise OSError('CoreAudio: cannot select ' + devs[i][1])
            for _ in range(4):
                b = ctypes.POINTER(_Buf)(); _at.AudioQueueAllocateBuffer(self.aq, fs * 4 * channels // 20, ctypes.byref(b)); _at.AudioQueueEnqueueBuffer(self.aq, b, 0, None)

        def start(self):
            if _at.AudioQueueStart(self.aq, None): raise OSError('CoreAudio: cannot start recording (is this app allowed to use the microphone?)')

        def stop(self):
            _at.AudioQueueStop(self.aq, 1); _at.AudioQueueDispose(self.aq, 1); a = array.array('f'); a.frombytes(b''.join(self.chunks)); return _mono(a, self.ch)

# ---------------------------------------------------------------- Linux: raw MIDI device files, ALSA through libasound
elif not WIN:
    def _cards():
        """(card number, text) of the ALSA sound cards"""
        try: t = open('/proc/asound/cards').read()
        except OSError: return []
        return [(int(m.group(1)), m.group(0)) for m in re.finditer(r'^\s*(\d+) \[.*?(?=^\s*\d+ \[|\Z)', t, re.M | re.S)]

    def _card(part): return next((n for n, t in _cards() if part.lower() in t.lower()), None)

    def midi_ports():
        names = [t.splitlines()[0].split(']:', 1)[-1].strip() for n, t in _cards() if os.path.exists('/dev/snd/midiC%dD0' % n)]; return {'in': names, 'out': names}

    def audio_inputs(): return [t.splitlines()[0].split(']:', 1)[-1].strip() for n, t in _cards()]

    class MidiOut:
        def __init__(self, part=NAME):
            n = _card(part)
            if n is None or not os.path.exists('/dev/snd/midiC%dD0' % n): raise OSError('no MIDI output port named ' + part)
            self.fd = os.open('/dev/snd/midiC%dD0' % n, os.O_WRONLY)

        def send(self, data): os.write(self.fd, bytes(data))
        def close(self): os.close(self.fd)

    class MidiIn:
        def __init__(self, part=NAME):
            n = _card(part)
            if n is None or not os.path.exists('/dev/snd/midiC%dD0' % n): raise OSError('no MIDI input port named ' + part)
            self.fd = os.open('/dev/snd/midiC%dD0' % n, os.O_RDONLY | os.O_NONBLOCK); self.rest = b''

        def poll(self):
            try: raw = os.read(self.fd, 4096)
            except BlockingIOError: raw = b''
            out, self.rest = split_midi(self.rest + raw); return out

        def close(self): os.close(self.fd)

    class Recorder:
        def __init__(self, part=NAME, fs=44100, channels=2):
            n = _card(part); lib = ctypes.util.find_library('asound')
            if n is None or not lib: raise OSError('no audio input named %s (or no libasound)' % part)
            self.fs, self.ch, self.lib, self.pcm, self.chunks, self.run = fs, channels, ctypes.CDLL(lib), ctypes.c_void_p(), [], False; self.lib.snd_pcm_readi.restype = ctypes.c_long
            if self.lib.snd_pcm_open(ctypes.byref(self.pcm), ('plughw:%d,0' % n).encode(), 1, 0) < 0: raise OSError('ALSA: cannot open plughw:%d,0' % n)
            if self.lib.snd_pcm_set_params(self.pcm, 14, 3, channels, fs, 1, 500000) < 0: raise OSError('ALSA: cannot set 32-bit float capture')    # float LE, interleaved read/write

        def start(self):
            self.lib.snd_pcm_prepare(self.pcm); self.run = True
            def loop():
                buf = (ctypes.c_float * (4096 * self.ch))()
                while self.run:
                    n = self.lib.snd_pcm_readi(self.pcm, buf, 4096)
                    if n < 0: self.lib.snd_pcm_recover(self.pcm, int(n), 1); continue
                    self.chunks.append(bytes(buf)[:n * self.ch * 4])
            self.th = threading.Thread(target=loop, daemon=True); self.th.start()

        def stop(self):
            self.run = False; self.th.join(2); self.lib.snd_pcm_close(self.pcm); a = array.array('f'); a.frombytes(b''.join(self.chunks)); return _mono(a, self.ch)

# ---------------------------------------------------------------- Windows: winmm
else:
    from ctypes import wintypes as _w
    _mm = ctypes.windll.winmm

    class _Caps(ctypes.Structure): _fields_ = [('mid', _w.WORD), ('pid', _w.WORD), ('ver', _w.UINT), ('name', ctypes.c_wchar * 32), ('rest', ctypes.c_ubyte * 16)]

    def _names(count, caps):
        out = []
        for i in range(count()):
            c = _Caps(); caps(i, ctypes.byref(c), ctypes.sizeof(c)); out.append(c.name)
        return out

    def midi_ports(): return {'in': _names(_mm.midiInGetNumDevs, _mm.midiInGetDevCapsW), 'out': _names(_mm.midiOutGetNumDevs, _mm.midiOutGetDevCapsW)}
    def audio_inputs(): return _names(_mm.waveInGetNumDevs, _mm.waveInGetDevCapsW)

    class MidiOut:
        def __init__(self, part=NAME):
            i = match(midi_ports()['out'], part)
            if i is None: raise OSError('no MIDI output port named ' + part)
            self.h = ctypes.c_void_p()
            if _mm.midiOutOpen(ctypes.byref(self.h), i, 0, 0, 0): raise OSError('winmm: cannot open the MIDI output')

        def send(self, data):
            d = bytes(data) + b'\0\0'; _mm.midiOutShortMsg(self.h, d[0] | d[1] << 8 | d[2] << 16)

        def close(self): _mm.midiOutClose(self.h)

    _MIDIPROC = ctypes.WINFUNCTYPE(None, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t)

    class MidiIn:
        def __init__(self, part=NAME):
            i = match(midi_ports()['in'], part)
            if i is None: raise OSError('no MIDI input port named ' + part)
            self.q = _Queue(); self.h = ctypes.c_void_p()

            def cb(h, msg, inst, p1, p2):
                st = p1 & 255
                if msg == 0x3C3 and 0x80 <= st < 0xF0: self.q.put(bytes([st, p1 >> 8 & 255, p1 >> 16 & 255][:2 if (st & 0xF0) in (0xC0, 0xD0) else 3]))      # MIM_DATA, channel messages
            self.cb = _MIDIPROC(cb)
            if _mm.midiInOpen(ctypes.byref(self.h), i, ctypes.cast(self.cb, ctypes.c_void_p), 0, 0x30000): raise OSError('winmm: cannot open the MIDI input')    # CALLBACK_FUNCTION
            _mm.midiInStart(self.h)

        def poll(self): return self.q.take()

        def close(self): _mm.midiInStop(self.h); _mm.midiInClose(self.h)

    class _WFX(ctypes.Structure): _fields_ = [('tag', _w.WORD), ('ch', _w.WORD), ('rate', _w.DWORD), ('avg', _w.DWORD), ('align', _w.WORD), ('bits', _w.WORD), ('cb', _w.WORD)]
    class _HDR(ctypes.Structure): _fields_ = [('data', ctypes.c_void_p), ('len', _w.DWORD), ('rec', _w.DWORD), ('user', ctypes.c_size_t), ('flags', _w.DWORD), ('loops', _w.DWORD), ('next', ctypes.c_void_p), ('res', ctypes.c_size_t)]

    class Recorder:
        def __init__(self, part=NAME, fs=44100, channels=2):
            i = match(audio_inputs(), part)
            if i is None: raise OSError('no audio input named ' + part)
            self.fs, self.ch, self.chunks, self.run, self.h = fs, channels, [], False, ctypes.c_void_p()
            fmt = _WFX(1, channels, fs, fs * channels * 2, channels * 2, 16, 0)
            if _mm.waveInOpen(ctypes.byref(self.h), i, ctypes.byref(fmt), 0, 0, 0): raise OSError('winmm: cannot open the audio input')
            self.bufs = [(ctypes.create_string_buffer(fs // 5 * channels * 2), _HDR()) for _ in range(6)]
            for b, h in self.bufs:
                h.data = ctypes.addressof(b); h.len = len(b); _mm.waveInPrepareHeader(self.h, ctypes.byref(h), ctypes.sizeof(h)); _mm.waveInAddBuffer(self.h, ctypes.byref(h), ctypes.sizeof(h))

        def start(self):
            _mm.waveInStart(self.h); self.run = True

            def loop():
                while self.run:
                    for b, h in self.bufs:
                        if h.flags & 1:                                                                    # WHDR_DONE
                            self.chunks.append(ctypes.string_at(h.data, h.rec)); h.rec = 0; h.flags &= ~1; _mm.waveInAddBuffer(self.h, ctypes.byref(h), ctypes.sizeof(h))
                    time.sleep(0.01)
            self.th = threading.Thread(target=loop, daemon=True); self.th.start()

        def stop(self):
            self.run = False; self.th.join(2); _mm.waveInStop(self.h); _mm.waveInReset(self.h); _mm.waveInClose(self.h)
            a = array.array('h'); a.frombytes(b''.join(self.chunks)); return _mono(array.array('f', (v / 32768.0 for v in a)), self.ch)


if __name__ == '__main__':
    print('system   :', platform.platform(), '| Python', platform.python_version())
    print('USB unit :', usb_unit() or 'not found (normal mode only)')
    print('drives   :', mounts())
    try: print('MIDI     :', midi_ports())
    except Exception as e: print('MIDI     : not available:', repr(e))
    try: print('audio in :', audio_inputs())
    except Exception as e: print('audio in : not available:', repr(e))
