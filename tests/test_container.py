import pathlib, struct, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'tools'))
import tb03_container as c


def part(name, ver, payload, decoded_size, load=0x60000000):
    h = name.ljust(16).encode() + b'21-0121_14:45:18' + ver.encode()
    h += struct.pack('<6I', load, 0x40, len(payload), sum(payload), load, decoded_size)
    return h + payload


class T(unittest.TestCase):
    def test_lzss_literal_and_match(self):
        # flags 0b00001111: 4 literals 'abcd', then a match to ring pos 0xFEE (len 3+4=7 -> 'abcdabc')
        pos = 0xFEE
        src = bytes([0x0F]) + b'abcd' + bytes([pos & 0xFF, (pos >> 4 & 0xF0) | 4])
        self.assertEqual(c.lzss_decode(src, 11)[0], b'abcdabcdabc')

    def test_lzss_zero_fill(self):
        pos = 0x000  # never written yet: ring is zero-filled
        src = bytes([0x00, pos & 0xFF, (pos >> 4 & 0xF0) | 0])
        self.assertEqual(c.lzss_decode(src, 3)[0], b'\x00\x00\x00')

    def test_truncated_raises(self):
        with self.assertRaises(ValueError): c.lzss_decode(bytes([0xFF, 1, 2]), 8)

    def test_parse_and_checksum(self):
        raw = b'\x01\x02\x03'
        img = bytearray(b'\xff' * 0x80100)
        img[0x10000:0x10000 + 0x43] = part('BQ2:Updater', '1.010989', raw, 3)
        img[0x40000:0x40000 + 0x43] = part('BQ2:SUB-CPU', '1.030989', raw, 3, 0x08000000)
        img[0x80000:0x80000 + 0x43] = part('BQ2:Appli', '1.070989', raw, 3)
        hs = c.parse(bytes(img))
        self.assertEqual([h['name'] for h in hs], ['BQ2:Updater', 'BQ2:SUB-CPU', 'BQ2:Appli'])
        self.assertEqual(c.decode_partition(bytes(img), hs[0])[0], raw)
        self.assertEqual(hs[0]['checksum'], 6)

    def test_bad_header_rejected(self):
        with self.assertRaises(ValueError): c.parse(b'\xff' * 0x80100)


if __name__ == '__main__': unittest.main()
