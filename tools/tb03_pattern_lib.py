#!/usr/bin/env python3
"""tb03_pattern_lib.py: patterns you know, as TB-03 pattern files (the steps are in tb03_patterns.json, each step [state, note, accent, slide]). NOTE in the unit's files is the MIDI note number (measured: the unit sent and played the note numbers its pattern file holds, see flash_state/pattern_test/probe_a).
AcidVoice and Magic are the two built-in 16-step demo patterns..
    python3 tools/tb03_pattern_lib.py          print AcidVoice and Magic as steps"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tb03_prm as P


LOCAL_PATH = os.path.join(HERE, 'tb03_patterns_local.json')


def local_entries():
    return json.load(open(LOCAL_PATH)) if os.path.exists(LOCAL_PATH) else {}


def load(name):
    pub = json.load(open(os.path.join(HERE, 'tb03_patterns.json')))
    r = pub[name] if name in pub else local_entries()[name]
    return P.Pattern(r['end_step'], r['triplet'], [P.Step(*s) for s in r['steps']])


def acidvoice(): return load('acidvoice')
def magic(): return load('magic')


if __name__ == '__main__':
    for n, f in (('AcidVoice', acidvoice), ('Magic', magic)):
        p = f(); assert P.parse_pattern(P.dump_pattern(p)) == p; print(n, 'end_step', p.end_step, 'triplet', p.triplet)
        print('  ', ' '.join(('-' if s.state == P.REST else '~' if s.state == P.TIE else str(s.note)) + ('!' if s.accent else '') + ('>' if s.slide else '') for s in p.steps))
