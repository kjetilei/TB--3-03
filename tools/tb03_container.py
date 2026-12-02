#!/usr/bin/env python3
"""Read-only parser for Roland Boutique 2 BQ2_UPD.BIN (layout inferred from bytes; see reports/container_format.md).

Partition header (offset from partition start): 0x00 name[16], 0x10 build[16], 0x20 version[8],
0x28 u32 load_addr, 0x2C u32 hdr_size, 0x30 u32 payload_size, 0x34 u32 checksum(32-bit byte-sum of the stored payload),
0x38 u32 load_addr2, 0x3C u32 decoded_size. Payload follows at hdr_size.
Compressed payloads: LZSS, flag byte LSB-first, 1=literal, 0=(12-bit pos, 4-bit len-3) pair.
"""
import hashlib, json, pathlib, struct, sys

PARTS = (0x0000, 0x10000, 0x40000, 0x80000)


def lzss_decode(src, out_size, init_fill=0x00, r0=0xFEE):
    """Okumura LZSS (N=4096, F=18, THRESHOLD=2). Returns (data, consumed). Raises ValueError on malformed input."""
    ring = bytearray([init_fill]) * 4096
    r, out, i, n = r0, bytearray(), 0, len(src)
    while len(out) < out_size:
        if i >= n: raise ValueError('input exhausted')
        flags = src[i]; i += 1
        for bit in range(8):
            if len(out) >= out_size: break
            if flags >> bit & 1:
                if i >= n: raise ValueError('input exhausted')
                c = src[i]; i += 1
                out.append(c); ring[r] = c; r = (r + 1) & 4095
            else:
                if i + 1 >= n: raise ValueError('input exhausted')
                b0, b1 = src[i], src[i + 1]; i += 2
                pos = b0 | (b1 & 0xF0) << 4
                for k in range((b1 & 0x0F) + 3):
                    c = ring[(pos + k) & 4095]
                    out.append(c); ring[r] = c; r = (r + 1) & 4095
                    if len(out) >= out_size: break
    return bytes(out[:out_size]), i


def parse_header(b, off):
    name = b[off:off + 16].decode('ascii', 'replace').rstrip()
    build = b[off + 16:off + 32].decode('ascii', 'replace')
    ver = b[off + 32:off + 40].decode('ascii', 'replace')
    load, hsz, psz, ck, load2, dsz = struct.unpack_from('<6I', b, off + 0x28)
    return dict(offset=off, name=name, build=build, version=ver, load_addr=load, hdr_size=hsz, payload_size=psz,
                checksum=ck, load_addr2=load2, decoded_size=dsz)


def parse(b):
    out = []
    for off in PARTS[1:]:
        h = parse_header(b, off)
        if not h['name'].startswith('BQ2:'): raise ValueError(f'no BQ2 header at 0x{off:X}')
        if h['hdr_size'] != 0x40 or off + h['hdr_size'] + h['payload_size'] > len(b): raise ValueError(f'bad header at 0x{off:X}')
        out.append(h)
    return out


def payload_of(b, h): return b[h['offset'] + h['hdr_size']:h['offset'] + h['hdr_size'] + h['payload_size']]


def decode_partition(b, h):
    payload = payload_of(b, h)
    if h['payload_size'] == h['decoded_size']: return payload, 'raw'
    data, used = lzss_decode(payload, h['decoded_size'])
    return data, f'lzss consumed {used}/{len(payload)}'


if __name__ == '__main__':
    b = pathlib.Path(sys.argv[1]).read_bytes()
    boot = dict(magic=b[:9].decode('ascii'), words=[hex(x) for x in struct.unpack_from('<12I', b, 0)])
    res = {'boot': boot, 'partitions': []}
    for h in parse(b):
        try:
            d, how = decode_partition(b, h)
            h.update(decode=how, decoded_sha256=hashlib.sha256(d).hexdigest(),
                     checksum_matches_payload_sum=sum(payload_of(b, h)) & 0xFFFFFFFF == h['checksum'])
            if len(sys.argv) > 2:
                pathlib.Path(sys.argv[2]).mkdir(parents=True, exist_ok=True)
                (pathlib.Path(sys.argv[2]) / (h['name'][4:].strip().lower() + '.bin')).write_bytes(d)
        except ValueError as e:
            h['decode'] = f'FAILED: {e}'
        res['partitions'].append(h)
    print(json.dumps(res, indent=1))
