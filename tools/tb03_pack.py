#!/usr/bin/env python3
"""tb03_pack.py: put the patched Appli back into a BQ2_UPD.BIN (offline, nothing is sent anywhere) and check the result against everything known about the container.
    python3 tools/tb03_pack.py [--orig originals/BQ2_UPD_107.BIN] [--voice dspvoice/hw/tb03_voice.hex] [-o /tmp/BQ2_UPD_107_voice.BIN]
Container (tools/tb03_container.py): 4 partitions at 0x0000 / 0x10000 / 0x40000 / 0x80000, 0x40-byte header (payload size, 32-bit byte sum of the stored payload, decoded size), LZSS payload (Okumura, tools/tb03_lzss.c).
Checks: (1) the encoder against Roland's own payload of the unmodified Appli (byte for byte if it is the same encoder); (2) decode(new payload) == patched image; (3) header fields; (4) fit in the partition's space;
(5) every other byte of the file is unchanged; (6) which bytes of the decoded Appli the patch changes."""
import argparse, hashlib, os, shutil, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
import tb03_container as C

B = 0x60000000
VOICE_SET = 0x6014E184


def _entries(img, set_va):
    out = []
    for i in range(64):
        a, n, p = struct.unpack_from('<3I', img, set_va - B + 12 * i)
        if not n and not p: break
        out.append((i, a, n, p))
    return out


def patch_voice(img, words):
    """replace the chip-1 voice entry (set 0x6014E184, address 0x22) with `words` (halfwords)"""
    img = bytearray(img)
    ent = _entries(bytes(img), VOICE_SET)
    idx, a, n, p = next(e for e in ent if e[1] == 0x22)
    assert words[0] == 0, 'the entry starts with the pad halfword of its first source word'
    nb = 2 * (len(words) - 1)
    assert nb <= n, f'new voice entry {nb:#x} bytes does not fit the old {n:#x}'
    pad = list(words) + [0] * (len(words) % 2)
    for k in range(0, len(pad), 2):
        struct.pack_into('<2H', img, p - B + 2 * k, pad[k + 1], pad[k])
    struct.pack_into('<I', img, VOICE_SET - B + 12 * idx + 4, nb)
    for j, a2, n2, p2 in ent:
        if a2 == a + n:
            struct.pack_into('<I', img, VOICE_SET - B + 12 * j, a + nb)
    return bytes(img)

ap = argparse.ArgumentParser()
ap.add_argument('--orig', default=os.path.join(ROOT, 'originals/BQ2_UPD_107.BIN')); ap.add_argument('--voice', default=os.path.join(ROOT, 'dspvoice/hw/tb03_voice.hex'))
ap.add_argument('--fx-od', default=None, help='optional chip-0 slot-1 (0x1e00) overdrive .hex to pack alongside the voice')
ap.add_argument('--fx-stage2', action='store_true', help='pack Stage-2 ThreeB3 Delay / Reverb / Delay+Reverb into chip-0 slot 2 (0x23e4 -> 0x2a00)')
ap.add_argument('-o', default='/tmp/BQ2_UPD_107_voice.BIN')
a = ap.parse_args()
LZ = os.path.join(tempfile.gettempdir(), 'tb03-lzss')
_HAS_CC = False
if shutil.which('cc'):
    try:
        subprocess.run(['cc', '-O2', os.path.join(HERE, 'tb03_lzss.c'), '-o', LZ], check=True, capture_output=True)
        _HAS_CC = True
    except Exception:
        _HAS_CC = False


def _lzss_encode_py(data: bytes) -> bytes:
    """Pure-Python Okumura LZSS encoder (byte-for-byte identical to tb03_lzss.c; used automatically when no C compiler is available)."""
    N, F, THRESHOLD = 4096, 18, 2
    NIL = N
    buf = bytearray(N + F - 1)
    lson = [NIL] * (N + 1)
    rson = [NIL] * (N + 257)
    dad = [NIL] * (N + 1)
    size = len(data)
    if size == 0: return b''
    mpos = mlen = 0

    def insert_node(r):
        nonlocal mpos, mlen
        cmp = 1; p = N + 1 + buf[r]
        rson[r] = lson[r] = NIL; mlen = 0
        while True:
            if cmp >= 0:
                rp = rson[p]
                if rp != NIL: p = rp
                else: rson[p] = r; dad[r] = p; return
            else:
                lp = lson[p]
                if lp != NIL: p = lp
                else: lson[p] = r; dad[r] = p; return
            i = 1
            while i < F:
                cmp = buf[r + i] - buf[p + i]
                if cmp: break
                i += 1
            if i > mlen:
                mpos = p; mlen = i
                if i >= F: break
        dp = dad[p]; lp = lson[p]; rp = rson[p]
        dad[r] = dp; lson[r] = lp; rson[r] = rp
        dad[lp] = r; dad[rp] = r
        if rson[dp] == p: rson[dp] = r
        else: lson[dp] = r
        dad[p] = NIL

    def delete_node(p):
        dp = dad[p]
        if dp == NIL: return
        if rson[p] == NIL: q = lson[p]
        elif lson[p] == NIL: q = rson[p]
        else:
            q = lson[p]
            if rson[q] != NIL:
                while rson[q] != NIL: q = rson[q]
                dq = dad[q]; lq = lson[q]
                rson[dq] = lq; dad[lq] = dq
                lp = lson[p]; lson[q] = lp; dad[lp] = q
            rp = rson[p]; rson[q] = rp; dad[rp] = q
        dad[q] = dp
        if rson[dp] == p: rson[dp] = q
        else: lson[dp] = q
        dad[p] = NIL

    out = bytearray(); cb = bytearray(17)
    cb[0] = 0; cbp = mask = 1; s = 0; r = N - F
    ln = min(F, size)
    buf[r:r + ln] = data[:ln]; ip = ln
    for i in range(1, F + 1): insert_node(r - i)
    insert_node(r)
    while ln > 0:
        if mlen > ln: mlen = ln
        if mlen <= THRESHOLD:
            mlen = 1; cb[0] |= mask; cb[cbp] = buf[r]; cbp += 1
        else:
            cb[cbp] = mpos & 0xFF; cb[cbp + 1] = ((mpos >> 4) & 0xF0) | (mlen - (THRESHOLD + 1)); cbp += 2
        mask = (mask << 1) & 0xFF
        if mask == 0:
            out += cb[:cbp]; cb[0] = 0; cbp = mask = 1
        last = mlen; i = 0
        while i < last and ip < size:
            c = data[ip]; ip += 1; delete_node(s); buf[s] = c
            if s < F - 1: buf[s + N] = c
            s = (s + 1) & 4095; r = (r + 1) & 4095; insert_node(r); i += 1
        while i < last:
            delete_node(s); s = (s + 1) & 4095; r = (r + 1) & 4095
            ln -= 1
            if ln: insert_node(r)
            i += 1
    if cbp > 1: out += cb[:cbp]
    return bytes(out)


def lz(data):
    if _HAS_CC:
        with tempfile.TemporaryDirectory() as d:
            open(f'{d}/i', 'wb').write(data); subprocess.run([LZ, f'{d}/i', f'{d}/o'], check=True)
            return open(f'{d}/o', 'rb').read()
    return _lzss_encode_py(data)


orig = open(a.orig, 'rb').read()
parts = C.parse(orig)
ok = True
def check(name, cond, detail=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name + (': ' + detail if detail else ''))

appli = next(h for h in parts if h['name'] == 'BQ2:Appli')
img0, how = C.decode_partition(orig, appli)
print('partitions:', [(h['name'], hex(h['offset']), h['payload_size'], h['decoded_size'], hex(h['checksum'])) for h in parts])
stored = C.payload_of(orig, appli)
mine0 = lz(img0)
check('encoder reproduces Roland\'s payload of the unmodified Appli', mine0 == stored, f'ours {len(mine0)} bytes, Roland {len(stored)}' + ('' if mine0 == stored else f'; first difference at byte {next((i for i in range(min(len(mine0), len(stored))) if mine0[i] != stored[i]), None)}'))
check('decode(our payload) == unmodified Appli', C.lzss_decode(mine0, len(img0))[0] == img0)

words = [int(x, 16) for x in open(a.voice).read().split()]
patched_ba = bytearray(patch_voice(img0, words))
if a.fx_od:
    # Place chip-0 slot-1 (0x1e00) overdrive inside the leftover old-voice ROM room (after our voice, <= 0x6014e172),
    # point both 0x1e00 descriptors (@0x150090 base set, @0x150834 slot-1 DMA) at it, and bypass stock p_00e2 with a 4-hw JMP to p_0c44 (0x0622).
    # All 131 ARM runtime patch sites in p_00e2 start at byte 0x0130 (>= 0x4e after p_00e2 start), so the 8-byte JMP at 0x00e2 is never overwritten.
    od_words = [int(x, 16) for x in open(a.fx_od).read().split()]
    assert len(od_words) % 2 == 0, 'fx-od entry must be an even number of halfwords (4-byte aligned)'
    od_bytes = bytearray()
    for i in range(0, len(od_words), 2):
        od_bytes += struct.pack('<2H', od_words[i + 1], od_words[i])      # ESC2 ROM packing: (lo=w[i+1], hi=w[i]) per 32-bit word
    od_off = (0x14c528 + 2 * len(words) + 3) & ~3
    od_end = od_off + len(od_bytes)
    assert od_end <= 0x14e172, f'fx-od ({len(od_bytes)} B) does not fit in leftover voice ROM ({0x14e172 - od_off} B free)'
    assert len(od_bytes) <= 0x5e4, f'fx-od ({len(od_bytes)} B) exceeds chip-0 slot-1 room 0x1e00..0x23e4 (0x5e4 B)'
    patched_ba[od_off:od_end] = od_bytes
    for desc in (0x150090, 0x150834):
        dst, old_len, old_src = struct.unpack_from('<3I', patched_ba, desc)
        assert dst == 0x1e00 and old_len == 0x36, f'unexpected 0x1e00 descriptor at {desc:#x}: {(hex(dst), hex(old_len), hex(old_src))}'
        struct.pack_into('<3I', patched_ba, desc, 0x1e00, len(od_bytes), 0x60000000 + od_off)
    # Bypass p_00e2 (chip-0 0x00e2 = ROM 0x14e330, 2 mod 4 -> dummy 0x0000, keep 0a02 ff71 start marker intact for the loader's ff71/ff70 toggle, then JMP 0x0622 + NOP)
    assert struct.unpack_from('<2H', patched_ba, 0x14e330) == (0x0a02, 0x0000), 'unexpected p_00e2 start bytes'
    jmp_words = [0x0000, 0x0a02, 0xff71, 0x0b03, 0x0080, 0x0622, 0x0001, 0x0001]
    for i in range(0, len(jmp_words), 2):
        struct.pack_into('<2H', patched_ba, 0x14e330 + 2 * i, jmp_words[i + 1], jmp_words[i])
    print(f'fx-od placed at {0x60000000 + od_off:#010x} ({len(od_bytes)} B), descriptors 0x150090 & 0x150834 updated, p_00e2 -> JMP 0x0622')

stage2_hashes = {}
if a.fx_stage2:
    # Stage-2 ThreeB3 Delay (Type 1, dt=0), Reverb (Type 2, dt=1), Delay+Reverb (Type 3, dt=2) in chip-0 slot 2!
    # Each slot-2 program is a SINGLE contiguous Entry-0 DMA at 0x23e4 (Entry 1 0x7ff2 untouched!),
    # jumping cleanly over every ARM runtime imm_init site so zero bytes of our code are ever overwritten.
    def pack_hw(words_list):
        assert len(words_list) % 2 == 0
        out_b = bytearray()
        for i in range(0, len(words_list), 2):
            out_b += struct.pack('<2H', words_list[i + 1], words_list[i])
        return bytes(out_b)
    def load_hw(rel):
        p = os.path.join(ROOT, rel)
        stage2_hashes[os.path.basename(rel)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        return [int(x, 16) for x in open(p).read().split()]

    hw_delay      = load_hw('dspvoice/hw/tb03_fx_delay.hex')
    img_delrev_hw = load_hw('dspvoice/hw/tb03_fx_delrev_dt0.hex')
    img_rev_hw    = load_hw('dspvoice/hw/tb03_fx_reverb_dt2.hex')

    b_delrev_img = pack_hw(img_delrev_hw)
    assert len(b_delrev_img) <= 0x54e, f'delrev image {len(b_delrev_img)} > 0x54e'
    patched_ba[0x15190c : 0x15190c + len(b_delrev_img)] = b_delrev_img

    # Build contiguous 0x23e4 image for Type 2 (Delay, dt=1):
    #   sites[1] writes 24-bit floats up through 0x242f..0x2431, so jump cleanly past 0x2432 to 0x2434 (word 0x121a)!
    img_delay_hw = [0x0a02, 0xff71, 0x0b03, 0x0080, 0x121a, 0x0001]  # JMP 0x121a (byte 0x2434)
    img_delay_hw += [0x0001] * ((0x2434 - 0x23e4) // 2 - len(img_delay_hw))
    img_delay_hw += hw_delay
    if len(img_delay_hw) % 2: img_delay_hw.append(0x0001)
    b_delay_img = pack_hw(img_delay_hw)

    b_rev_img = pack_hw(img_rev_hw)
    assert len(b_rev_img) <= 0x54e, f'reverb image {len(b_rev_img)} > 0x54e'

    # Place Type 2 (Delay) and Type 3 (Reverb) inside skipped p_00e2 ROM (0x14e340..0x14ee90 = 2,896 B free!)
    off_delay = 0x14e340
    off_rev = (off_delay + len(b_delay_img) + 3) & ~3
    assert off_rev + len(b_rev_img) <= 0x14ee90, f'p_00e2 ROM overflow: {hex(off_rev + len(b_rev_img))}'
    patched_ba[off_delay : off_delay + len(b_delay_img)] = b_delay_img
    patched_ba[off_rev   : off_rev   + len(b_rev_img)]   = b_rev_img

    # Update Entry 0 (0x23e4 DMA) on all 3 slot-2 descriptors (leave Entry 1 0x7ff2 untouched!)
    struct.pack_into('<3I', patched_ba, 0x151e78, 0x23e4, len(b_delrev_img), 0x6015190c)            # dt=0: Type 1 d.rEv (TIME+DEPTH!)
    struct.pack_into('<3I', patched_ba, 0x150b7c, 0x23e4, len(b_delay_img),  0x60000000 + off_delay)# dt=1: Type 2 dLy (zero-imm!)
    struct.pack_into('<3I', patched_ba, 0x150b94, 0x0018, 0x0120,            0x6015148c)            # dt=1 shares EDM table
    struct.pack_into('<3I', patched_ba, 0x151448, 0x23e4, len(b_rev_img),    0x60000000 + off_rev)  # dt=2: Type 3 rEv

    def pack_edm(entries, max_bytes):
        out_b = bytearray()
        for cell, is_wr, addr, span in entries:
            w0 = (0x80000000 if is_wr else 0) | (addr & 0x7fffff)
            w1 = ((cell & 0x3f) << 16) | (0 if is_wr else (span & 0xffff))
            out_b += struct.pack('<2I', w0, w1)
        out_b += struct.pack('<2I', 0x807fffff, 0)
        assert len(out_b) <= max_bytes, f'EDM table {len(out_b)} > {max_bytes}'
        out_b += b'\x00' * (max_bytes - len(out_b))
        return bytes(out_b)

    # Type 1 (d.rEv, dt=0) 10-entry EDM table @ 0x151ebc (88 B = 0x58):
    #   Stereo 112.5 ms ping-pong (10,800 <= 10,873 max stock span) + 3 Householder FDN reverb lines!
    edm_delrev = [
        (0x14, True,  0x320000, 0), (0x15, False, 0x320000 + 10800, 10803),
        (0x16, True,  0x328000, 0), (0x17, False, 0x328000 + 10800, 10803),
        (0x1a, True,  0x332000, 0), (0x1b, False, 0x332000 + 3120,  3123),
        (0x1c, True,  0x334000, 0), (0x1d, False, 0x334000 + 4064,  4067),
        (0x1e, True,  0x336000, 0), (0x1f, False, 0x336000 + 4900,  4903),
    ]
    patched_ba[0x151ebc : 0x151ebc + 0x58] = pack_edm(edm_delrev, 0x58)

    # Shared Type 2 (dLy) & Type 3 (rEv) EDM table @ 0x15148c (288 B = 0x120):
    edm_rev = [
        (0x14, True,  0x320000, 0), (0x15, False, 0x320000 + 10800, 10803),
        (0x16, True,  0x328000, 0), (0x17, False, 0x328000 + 10800, 10803),
        (0x1a, True,  0x330000, 0), (0x1b, False, 0x330000 + 309,   312),
        (0x1c, True,  0x330400, 0), (0x1d, False, 0x330400 + 233,   236),
        (0x1e, True,  0x330800, 0), (0x1f, False, 0x330800 + 825,   828),
        (0x20, True,  0x331000, 0), (0x21, False, 0x331000 + 603,   606),
        (0x2a, True,  0x332000, 0), (0x2d, False, 0x332000 + 3120,  3123),
        (0x2e, True,  0x334000, 0), (0x31, False, 0x334000 + 4064,  4067),
        (0x32, True,  0x336000, 0), (0x35, False, 0x336000 + 4900,  4903),
        (0x36, True,  0x338000, 0), (0x39, False, 0x338000 + 6088,  6091),
    ]
    patched_ba[0x15148c : 0x15148c + 0x120] = pack_edm(edm_rev, 0x120)

    # Update the 3 Delay Type 7-segment LED display strings:
    #   Type 1 (0x6014bb6c, dt=0): "taPE" -> "d.rEv" (ThreeB3 Delay + Reverb Combo with LIVE TIME + DEPTH!)
    #   Type 2 (0x6014bbac, dt=1): "diGi" -> " dLy"  (ThreeB3 Stereo Ping-Pong Delay)
    #   Type 3 (0x6014bbbc, dt=2): " rEv" -> " rEv"  (ThreeB3 Householder FDN Reverb)
    assert patched_ba[0x14bb6c:0x14bb74] == b'taPE\x00\x00\x00\x00'
    assert patched_ba[0x14bbac:0x14bbb4] == b'diGi\x00\x00\x00\x00'
    assert patched_ba[0x14bbbc:0x14bbc4] == b' rEv\x00\x00\x00\x00'
    patched_ba[0x14bb6c:0x14bb74] = b'd.rEv\x00\x00\x00'
    patched_ba[0x14bbac:0x14bbb4] = b' dLy\x00\x00\x00\x00'
    patched_ba[0x14bbbc:0x14bbc4] = b' rEv\x00\x00\x00\x00'
    # Automated safety check: verify ZERO ARM runtime imm_init writes collide with executable opcodes in dt=0, dt=1, dt=2!
    import json as _json
    _sites_p = os.path.join(HERE, 'fx', 'sites.json')
    if os.path.exists(_sites_p):
        _sites = _json.load(open(_sites_p))
        for _dt, _sk, _img, _allow in ((0, '3', img_delrev_hw, {0x23f0, 0x23fa}), (1, '1', img_delay_hw, set()), (2, '2', img_rev_hw, set())):
            for _sa, _bits in _sites[_sk]:
                if _sa in _allow: continue
                for _ba in range(_sa, _sa + _bits // 8):
                    _idx = ((_ba & ~1) - 0x23e4) // 2
                    if 0 <= _idx < len(_img):
                        assert _img[_idx] == 0x0001, f'ARM imm_init collision in dt={_dt}: site {_sa:#x} ({_bits}b) hits {_ba & ~1:#x} ({_img[_idx]:#06x})'

    print(f'fx-stage2 placed: d.rEv ({len(b_delrev_img)} B @0x6015190c, TIME+DEPTH), dLy ({len(b_delay_img)} B @{0x60000000+off_delay:#x}), rEv ({len(b_rev_img)} B @{0x60000000+off_rev:#x}) + LED labels d.rEv/dLy/rEv')
patched = bytes(patched_ba)
changed = [i for i in range(len(img0)) if img0[i] != patched[i]]
runs = []
for i in changed:
    if runs and i == runs[-1][1] + 1: runs[-1][1] = i
    else: runs.append([i, i])
print('patch changes', len(changed), 'bytes of the decoded Appli in', len(runs), 'runs:', [(hex(0x60000000 + s), e - s + 1) for s, e in runs[:12]])
check('patched image has the same size', len(patched) == len(img0))
new = lz(patched)
check('decode(new payload) == patched image', C.lzss_decode(new, len(patched))[0] == patched, f'{len(new)} bytes against {len(stored)}')
nxt = min([h['offset'] for h in parts if h['offset'] > appli['offset']] + [len(orig)])
room = nxt - appli['offset'] - appli['hdr_size']
check('new payload fits before the next partition', len(new) <= room, f'{len(new)} of {room} bytes')
out = bytearray(orig)
o = appli['offset']
out[o + 0x30:o + 0x38] = struct.pack('<2I', len(new), sum(new) & 0xFFFFFFFF)
tail = orig[o + appli['hdr_size'] + len(stored):nxt]
fill = tail[0] if tail else 0xFF
out[o + appli['hdr_size']:o + appli['hdr_size'] + max(len(new), len(stored))] = bytes([fill]) * max(len(new), len(stored))
out[o + appli['hdr_size']:o + appli['hdr_size'] + len(new)] = new
open(a.o, 'wb').write(out)
chk = C.parse(bytes(out)); h2 = next(h for h in chk if h['name'] == 'BQ2:Appli')
check('header: payload size, byte sum, decoded size', h2['payload_size'] == len(new) and h2['checksum'] == sum(new) & 0xFFFFFFFF and h2['decoded_size'] == len(patched), f"size {h2['payload_size']} sum {h2['checksum']:#x} decoded {h2['decoded_size']}")
check('decoder accepts the new file', C.decode_partition(bytes(out), h2)[0] == patched)
diff = [i for i in range(len(orig)) if orig[i] != out[i]]
inside = all(o <= i < o + appli['hdr_size'] + max(len(new), len(stored)) for i in diff)
check('every changed byte is in the Appli partition (header sum / size fields and payload)', inside and len(out) == len(orig), f'{len(diff)} bytes differ, file size {len(out)} = {len(orig)}')
tail = orig[o + appli['hdr_size'] + len(stored):nxt]
print('bytes between the original payload end and the next partition:', len(tail), 'distinct values', sorted(set(tail))[:4])
print('wrote', a.o, 'sha256', hashlib.sha256(out).hexdigest()[:16], 'ALL PASS' if ok else 'FAILURES')
if ok:                                                                                              # the manifest tools/tb03_flash.py checks the file against, without the emulator
    import json
    sha = lambda b: hashlib.sha256(bytes(b)).hexdigest()
    mruns = [{'va': 0x60000000 + s, 'len': e - s + 1, 'old_sha256': sha(img0[s:e + 1]), 'new_sha256': sha(patched[s:e + 1])} for s, e in runs]
    manifest = {'format': 1, 'base_file': 'BQ2_UPD_107.BIN', 'base_sha256': sha(orig), 'patched_sha256': sha(out), 'size': len(out), 'appli_base_sha256': sha(img0), 'appli_patched_sha256': sha(patched),
                'voice_hex_sha256': sha(open(a.voice, 'rb').read()), 'changed_bytes': len(changed), 'runs': mruns}
    if a.fx_od: manifest['fx_od_hex_sha256'] = sha(open(a.fx_od, 'rb').read())
    if stage2_hashes: manifest['fx_stage2_sha256'] = stage2_hashes
    json.dump(manifest, open(a.o + '.manifest.json', 'w'), indent=1)
    print('wrote', a.o + '.manifest.json')
