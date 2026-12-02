#!/usr/bin/env python3
"""tb03_prm.py: read and write the TB-03's backup files (TB03_PTN<group>_<nn>.PRM patterns, TB03_TRACK<n>.PRM tracks), byte for byte as the unit writes them.
The layout comes from the 103 files of the unit's own backup, not from any other source. Parsing is strict: a file that does not match exactly is refused.
    python3 tools/tb03_prm.py <backup folder>        parse every file, write it back to memory and compare the bytes (round-trip proof)"""
import os, re, sys
from dataclasses import dataclass, field

REST, NOTE, TIE = 0, 1, 2                                               # STATE values; the firmware's keyword table lists NOTE, GATE, REST, TIE, and rests and ties are always stored as note 48, no accent, no slide
STEP_RE = re.compile(r'STEP (\d+)\t= STATE=(\d+) NOTE=(\d+) ACCENT=([01]) SLIDE=([01])')
BAR_RE = re.compile(r'BAR (\d+)\t= PATTERN=(\d+) TRANSPOSE=(-?\d+)')


@dataclass
class Step: state: int = REST; note: int = 48; accent: int = 0; slide: int = 0


@dataclass
class Pattern:
    end_step: int = 15; triplet: int = 0; steps: list = field(default_factory=lambda: [Step() for _ in range(16)])


@dataclass
class Track:
    bars: int = 1; ds_bar: int = 0; entries: list = field(default_factory=lambda: [(0, 0)] * 256)       # (pattern, transpose) per bar, 256 of them


def parse_pattern(text):
    L = text.split('\n'); assert L[-1] == '' and len(L) == 19, 'a pattern file has 18 lines'
    e = re.fullmatch(r'END_STEP\t= (\d+)', L[0]); t = re.fullmatch(r'TRIPLET\t= ([01])', L[1]); assert e and t, 'header lines'
    steps = []
    for i, l in enumerate(L[2:18], 1):
        m = STEP_RE.fullmatch(l); assert m and int(m.group(1)) == i, f'step line {i}: {l!r}'; steps.append(Step(*map(int, m.groups()[1:])))
    p = Pattern(int(e.group(1)), int(t.group(1)), steps); assert dump_pattern(p) == text, 'not in the unit\'s layout'; return p


def dump_pattern(p):
    return f'END_STEP\t= {p.end_step}\nTRIPLET\t= {p.triplet}\n' + ''.join(f'STEP {i}\t= STATE={s.state} NOTE={s.note} ACCENT={s.accent} SLIDE={s.slide}\n' for i, s in enumerate(p.steps, 1))


def parse_track(text):
    L = text.split('\n'); assert L[-1] == '' and len(L) == 259, 'a track file has 258 lines'
    b = re.fullmatch(r'BARS\t= (\d+)', L[0]); d = re.fullmatch(r'DS_BAR\t= (\d+)', L[1]); assert b and d, 'header lines'
    ent = []
    for i, l in enumerate(L[2:258], 1):
        m = BAR_RE.fullmatch(l); assert m and int(m.group(1)) == i, f'bar line {i}: {l!r}'; ent.append((int(m.group(2)), int(m.group(3))))
    t = Track(int(b.group(1)), int(d.group(1)), ent); assert dump_track(t) == text, 'not in the unit\'s layout'; return t


def dump_track(t): return f'BARS\t= {t.bars}\nDS_BAR\t= {t.ds_bar}\n' + ''.join(f'BAR {i}\t= PATTERN={p} TRANSPOSE={x}\n' for i, (p, x) in enumerate(t.entries, 1))


def read(path):
    text = open(path, 'rb').read().decode('ascii'); return parse_track(text) if 'TRACK' in os.path.basename(path) else parse_pattern(text)


def dump(x): return (dump_track if isinstance(x, Track) else dump_pattern)(x).encode('ascii')


if __name__ == '__main__':
    d = sys.argv[1]; bad = 0; names = sorted(f for f in os.listdir(d) if f.endswith('.PRM'))
    for f in names:
        raw = open(os.path.join(d, f), 'rb').read()
        try: ok = dump(read(os.path.join(d, f))) == raw
        except AssertionError as e: ok = False; print(f, 'REFUSED:', e)
        bad += not ok
        if not ok: print(f, 'differs')
    print(f'{len(names)} files, {len(names) - bad} identical after parse and write, {bad} not')
    sys.exit(bool(bad))
