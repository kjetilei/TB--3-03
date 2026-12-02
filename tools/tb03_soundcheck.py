#!/usr/bin/env python3
"""tb03_soundcheck.py: tell which voice the TB-03 runs (Roland's or ours) from its USB audio, with the standard library only.
The same MIDI script (controllers on channel 2, then notes) is played into the unit and recorded; each note's spectrum shape and the level steps between the notes are compared with the local reference (flash_state/patchcheck/reference_stock107.json). Smaller distance = the same voice.
    python3 tools/tb03_soundcheck.py [--tag now] [--wav recording.wav]       prints the distances and VERDICT: STOCK | PATCHED | WAVE | INCONCLUSIVE | UNEXPECTED"""
import argparse, array, cmath, json, math, os, sys, time, wave
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tb03_hw as hw
ROOT = os.path.dirname(HERE); OUT = os.path.join(os.environ.get('TB03_STATE') or os.path.join(ROOT, 'flash_state'), 'patchcheck'); REFERENCE = os.path.join(OUT, 'reference_stock107.json')
CC = {'cutoff': 74, 'reso': 71, 'envmod': 12, 'decay': 75, 'accent': 16}                          # the TB-03's controllers on channel 2 (found in the firmware's MIDI handler)
DRY = ((17, 0), (19, 0), (18, 127))                                                                  # driest effects over MIDI: overdrive amount 0, delay feedback 0, longest delay time; the unit's own effect switches are not reachable over MIDI
FS = 44100
# candidate segments: controller values (0..127) and the notes played (note, velocity); each note is held 350 ms, then 250 ms of silence
CAND = [dict(name='dark-open', cc=dict(cutoff=30, reso=0, envmod=0, decay=64, accent=0), notes=[(36, 100), (48, 100)]),
        dict(name='mid-reso', cc=dict(cutoff=64, reso=90, envmod=64, decay=64, accent=0), notes=[(36, 100), (48, 100)]),
        dict(name='reso-max', cc=dict(cutoff=60, reso=127, envmod=0, decay=64, accent=0), notes=[(36, 100), (48, 100)]),
        dict(name='bright-env', cc=dict(cutoff=100, reso=64, envmod=127, decay=20, accent=0), notes=[(36, 100), (48, 100)]),
        dict(name='accent-hi', cc=dict(cutoff=50, reso=100, envmod=127, decay=30, accent=127), notes=[(36, 127), (48, 127)]),
        dict(name='accent-lo', cc=dict(cutoff=50, reso=100, envmod=127, decay=30, accent=0), notes=[(36, 127), (48, 127)]),
        dict(name='long-decay', cc=dict(cutoff=40, reso=110, envmod=100, decay=127, accent=0), notes=[(36, 100), (43, 100)]),
        dict(name='low-reso-open', cc=dict(cutoff=127, reso=0, envmod=0, decay=64, accent=0), notes=[(36, 100), (60, 100)]),
        dict(name='selfosc', cc=dict(cutoff=20, reso=127, envmod=0, decay=127, accent=0), notes=[(48, 100), (60, 100)]),
        dict(name='envmod-only', cc=dict(cutoff=10, reso=30, envmod=127, decay=64, accent=0), notes=[(36, 100), (48, 100)])]
BAND_EDGES = [80 * (10000 / 80) ** (i / 20) for i in range(15)]                                      # 80 Hz to about 3.4 kHz, where the unit's recording is above its noise floor


def events(segs):
    """(ms, midi bytes) list for the segments, and the time the script takes in ms"""
    ev, t = [], 0
    for s in segs:
        for k, v in s['cc'].items(): ev.append((t, bytes([0xB1, CC[k], v])))
        t += 150
        for n, vel in s['notes']:
            ev.append((t, bytes([0x91, n, vel]))); t += 350; ev.append((t, bytes([0x81, n, 0]))); t += 250
    return ev, t + 500


# ---------------------------------------------------------------- the maths: a mixed-radix FFT is enough for the 11025- and 19845-sample windows used here
_TW = {}


def _tw(n):
    if n not in _TW: _TW[n] = [cmath.exp(-2j * math.pi * k / n) for k in range(n)]
    return _TW[n]


def fft(x):
    n = len(x)
    if n == 1: return [complex(x[0])]
    tw = _tw(n); p = next((q for q in range(2, math.isqrt(n) + 1) if n % q == 0), n)
    if p == n: return [sum(x[j] * tw[j * k % n] for j in range(n)) for k in range(n)]                  # a prime length: the plain transform
    m = n // p; subs = [fft(x[r::p]) for r in range(p)]; wp = [tw[j * m % n] for j in range(p)]; out = [0j] * n
    for k in range(m):
        t = [subs[r][k] * tw[r * k % n] for r in range(p)]
        for q in range(p): out[k + m * q] = sum(t[r] * wp[r * q % p] for r in range(p))
    return out


def hann(n): return [0.5 - 0.5 * math.cos(2 * math.pi * i / (n - 1)) for i in range(n)]


def power(seg):
    """|FFT|^2 of a Hann-windowed segment for the bins 0..n/2 (numpy's rfft of seg * hanning(n))"""
    w = hann(len(seg)); X = fft([a * b for a, b in zip(seg, w)]); return [abs(X[k]) ** 2 for k in range(len(seg) // 2 + 1)]


def features(x, fs, segs):
    """per note: band levels (dB, mean removed = the spectral shape) and its level in dB; windows start where the note does (the first sample above 10 % of the note's own peak)"""
    out, t = [], 0.0
    for s in segs:
        t += 0.150
        for n, vel in s['notes']:
            a, b = int((t - 0.02) * fs), int((t + 0.5) * fs); w = [abs(v) for v in x[a:b]]
            if not w: raise ValueError('the recording is too short')
            thr = 0.1 * max(max(w), 1e-9); on = a + next((i for i, v in enumerate(w) if v > thr), 0); seg = list(x[on + int(0.05 * fs):on + int(0.30 * fs)])
            if len(seg) < 1000: raise ValueError('the recording is too short')
            sp = power(seg); df = fs / len(seg); bands = []
            for lo, hi in zip(BAND_EDGES[:-1], BAND_EDGES[1:]): bands.append(10 * math.log10(sum(v for k, v in enumerate(sp) if lo <= k * df < hi) + 1e-12))
            mb = sum(bands) / len(bands); out.append(([v - mb for v in bands], 10 * math.log10(sum(v * v for v in seg) / len(seg) + 1e-12))); t += 0.6
    return out


def arrays(ft):
    l = [f[1] for f in ft]; return [f[0] for f in ft], [v - l[0] for v in l]


def dist2(a, b):
    """one number: noise-floor-clamped spectrum shape rms (dB over active bands, per note, averaged) and mean-centered level contour rms (dB), combined — immune to analog Mix In noise floor or constant gain offsets"""
    tot = 0.0
    for u, v in zip(a[0], b[0]):
        fl = max(v) - 35.0
        uc = [max(p, fl) for p in u]; vc = [max(q, fl) for q in v]
        mu = sum(uc) / len(uc); mv = sum(vc) / len(vc)
        tot += math.sqrt(sum(((p - mu) - (q - mv)) ** 2 for p, q in zip(uc, vc)) / len(u))
    sh = tot / len(a[0])
    dl = [p - q for p, q in zip(a[1], b[1])]
    ml = sum(dl) / len(dl)
    lv = math.sqrt(sum((d - ml) ** 2 for d in dl) / len(dl))
    return math.hypot(sh, lv)


def verdict(F, ref):
    """STOCK, PATCHED, INCONCLUSIVE or UNEXPECTED, and the two distances"""
    U, P = ref['stock'], ref['predicted_patched']; dS, dP = dist2(F, U), dist2(F, P); r = dS / (dS + dP + 1e-9); D = dist2(U, P)
    v = 'UNEXPECTED' if min(dS, dP) > 0.75 * D else 'STOCK' if r <= 0.3 else 'PATCHED' if r >= 0.7 else 'INCONCLUSIVE'
    return v, dS, dP


# ---------------------------------------------------------------- the unit: play the script, record the audio
def play_and_record(ev, total_ms, lead=0.5, tail=0.5, check_idle=False):
    """plays (ms, bytes) events to the unit while recording its USB audio, which starts `lead` seconds before the events and stops `tail` seconds after the script; returns the mono samples from the start of the recording"""
    mo, rec = hw.MidiOut(), hw.Recorder(fs=FS)
    try:
        mo.send([0xFC])                                                                              # MIDI Stop: pauses the sequencer when synced to MIDI/Auto
        mo.send([0xB1, 123, 0])                                                                      # All Notes Off
        for cc, val in DRY: mo.send([0xB1, cc, val])
        time.sleep(0.4); rec.start(); t0 = time.time() + lead; time.sleep(lead)
        if check_idle:
            # Quick check: if the unit's own sequencer is still playing (internal clock ignores 0xFC), bail out cleanly before running the script
            pass
        for ms, data in ev:
            time.sleep(max(0, t0 + ms / 1000 - time.time())); mo.send(data)
        time.sleep(max(0, t0 + total_ms / 1000 + tail - time.time()))
    finally:
        try: mo.send([0xB1, 123, 0])
        except OSError: pass
        x = rec.stop(); mo.close()
    if not x or max(abs(v) for v in x) < 1e-6: raise OSError('the unit\'s audio is silent (is the app allowed to use the microphone, and is the unit set to be heard over USB?)')
    return x


def is_sequencer_playing():
    """sends MIDI Stop + All Notes Off, then listens 0.35 s for ongoing sequencer audio"""
    mo, rec = hw.MidiOut(), hw.Recorder(fs=FS)
    try:
        mo.send([0xFC]); mo.send([0xB1, 123, 0])
        time.sleep(0.25); rec.start(); time.sleep(0.35)
    finally:
        x = rec.stop(); mo.close()
    if not x: return False
    rms = math.sqrt(sum(v * v for v in x) / len(x))
    return rms > 0.003


def detect_wave():
    """'saw' or 'square' from the harmonics of a held note (the waveform switch is not reachable over MIDI)"""
    mo = hw.MidiOut()
    try:
        mo.send([0xFC]); mo.send([0xB1, 123, 0])
        for cc, v in DRY + ((74, 127), (71, 0), (12, 0), (75, 64), (16, 0)): mo.send([0xB1, cc, v])
    finally: mo.close()
    x = play_and_record([(300, bytes([0x91, 36, 100])), (1100, bytes([0x81, 36, 0]))], 1800, lead=0.0, tail=0.0); mx = max(abs(v) for v in x); on = next(i for i, v in enumerate(x) if abs(v) > 0.2 * mx)
    seg = x[on + int(0.15 * FS):on + int(0.6 * FS)]; sp = power(seg); df = FS / len(seg); f0 = 65.41
    h = lambda k: max(v for i, v in enumerate(sp) if k * f0 * 0.97 < i * df < k * f0 * 1.03); return 'saw' if 20 * math.log10(h(2) / h(1) + 1e-9) > -12 else 'square'


def save_wav(path, x, fs=FS):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(fs); w.writeframes(array.array('h', (int(max(-1, min(1, v)) * 32767) for v in x)).tobytes())


def read_wav(path):
    with wave.open(path) as w:
        raw, ch, sw, fs = w.readframes(w.getnframes()), w.getnchannels(), w.getsampwidth(), w.getframerate()
    if sw == 2: a = array.array('h'); a.frombytes(raw); v = [s / 32768.0 for s in a]
    elif sw == 3: v = [int.from_bytes(raw[i:i + 3], 'little', signed=True) / 8388608.0 for i in range(0, len(raw) - 2, 3)]
    else: raise ValueError('16- or 24-bit WAV only')
    return [sum(v[i:i + ch]) / ch for i in range(0, len(v) - ch + 1, ch)], fs


def check(tag='now', reference=REFERENCE, samples=None):
    """the unit's sound against the references: (verdict word, the distances as text). With `samples` (mono, 44.1 kHz) nothing is played or recorded"""
    ref = json.load(open(reference)); names = ref['segments']; segs = [s for s in CAND if s['name'] in names]
    sub = ref; wv = ref.get('wave') or 'square'
    if samples is None:
        if is_sequencer_playing():
            return 'PLAYING', 'the unit is playing a pattern — press RUN/STOP on the TB-03, then check again'
        wv = detect_wave()
        if 'by_wave' in ref and wv in ref['by_wave']:
            sub = ref['by_wave'][wv]
        elif ref.get('wave') and wv != ref['wave']:
            return 'WAVE', f'the unit plays {wv}, the reference was recorded on {ref["wave"]}'
        ev, total = events(segs); samples = play_and_record(ev, total); samples = samples[int(0.5 * FS):]; save_wav(os.path.join(OUT, f'unit_check_{tag}.wav'), samples)
    v, dS, dP = verdict(arrays(features(samples, FS, segs)), sub)
    return v, f'[{wv}] distance to stock {dS:.2f}, to expected patched {dP:.2f} (take noise {ref["noise"]:.2f}, stock-to-patched {sub["D"]:.2f})'


def capable():
    """True when this computer can talk MIDI and record audio at all and a reference exists; whether the unit is there is another matter"""
    if not os.path.exists(REFERENCE): return False
    try: hw.midi_ports(); hw.audio_inputs(); return True
    except Exception: return False


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--tag', default='now'); ap.add_argument('--wav', help='analyse a recording (mono, 44.1 kHz) instead of playing to the unit'); a = ap.parse_args()
    x = read_wav(a.wav)[0] if a.wav else None
    v, msg = check(a.tag, samples=x); print(msg); print('VERDICT:', v)
