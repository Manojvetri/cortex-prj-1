import io
import struct
import unittest

from analyze import analyze


def capture(frames, order):
    buf = io.BytesIO()
    buf.write(struct.pack(order + "IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1))
    for frame in frames:
        buf.write(struct.pack(order + "IIII", 0, 0, len(frame), len(frame)))
        buf.write(frame)
    return buf.getvalue()


def frame(protocol, port=53):
    ethernet = bytes(12) + bytes.fromhex("0800")
    transport = struct.pack(">HH", 12345, port) + bytes(16)
    ip = bytearray(20)
    ip[0] = 0x45
    ip[2:4] = (20 + len(transport)).to_bytes(2, "big")
    ip[9] = protocol
    return ethernet + ip + transport


class AnalyzerTests(unittest.TestCase):
    def test_counts_in_both_byte_orders(self):
        for order in ("<", ">"):
            data = capture([frame(6, 80), frame(6, 443), frame(17)], order)
            result = analyze(io.BytesIO(data))
            self.assertEqual(result["packets"], 3)
            self.assertEqual(result["protocols"], {"HTTP port (TCP)": 1, "TCP": 1, "UDP": 1})

    def test_truncated_data(self):
        with self.assertRaisesRegex(ValueError, "truncated packet data"):
            analyze(io.BytesIO(capture([frame(6)], "<")[:-1]))
