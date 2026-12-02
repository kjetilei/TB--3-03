"""Unit tests for tools/tb03_soundcheck.py (pure stdlib, no hardware or numpy required)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import tb03_soundcheck as SC


def _make_take(segs, freq_scale=1.0, noise_amp=0.0):
    """Synthesize a clean synthetic take matching SC.events(segs) note timing."""
    ev, total_ms = SC.events(segs)
    n = int(SC.FS * (total_ms / 1000.0 + 0.5))
    x = [0.0] * n
    note_ons = [(t_ms, msg[1]) for t_ms, msg in ev if msg[0] == 0x91]
    for idx, (t_ms, midi_note) in enumerate(note_ons):
        f0 = 440.0 * (2.0 ** ((midi_note - 69) / 12.0)) * freq_scale
        i0 = int((t_ms / 1000.0 + 0.05) * SC.FS)
        i1 = min(n, i0 + int(0.35 * SC.FS))
        for i in range(i0, i1):
            t = (i - i0) / SC.FS
            env = math.exp(-t * 4.5)
            s = env * (0.45 * math.sin(2 * math.pi * f0 * t)
                       + 0.25 * math.sin(2 * math.pi * 2 * f0 * t)
                       + 0.15 * math.sin(2 * math.pi * 3 * f0 * t))
            x[i] += s
    if noise_amp:
        for i in range(n):
            x[i] += noise_amp * math.sin(i * 12.9898)
    return x


def test_soundcheck_verdict_and_mixin_immunity():
    segs = SC.CAND[:2]
    stock_f = SC.arrays(SC.features(_make_take(segs, freq_scale=1.0), SC.FS, segs))
    patched_f = SC.arrays(SC.features(_make_take(segs, freq_scale=1.65), SC.FS, segs))
    ref = {'segments': [s['name'] for s in segs], 'stock': stock_f, 'predicted_patched': patched_f, 'noise': 0.5}

    v_stock, dS, dP = SC.verdict(stock_f, ref)
    assert v_stock == 'STOCK' and dS < 1e-6 and dP > 1.0

    v_patched, dS2, dP2 = SC.verdict(patched_f, ref)
    assert v_patched == 'PATCHED' and dP2 < 1e-6 and dS2 > 1.0

    # Adding a -65 dBFS analog Mix-In noise floor must still classify PATCHED cleanly
    noisy_patched = SC.arrays(SC.features(_make_take(segs, freq_scale=1.65, noise_amp=5.6e-4), SC.FS, segs))
    v_noisy, dS3, dP3 = SC.verdict(noisy_patched, ref)
    assert v_noisy == 'PATCHED' and dP3 < 0.5 and dS3 > dP3 * 2.0


if __name__ == '__main__':
    test_soundcheck_verdict_and_mixin_immunity()
    print('soundcheck unit tests passed')

