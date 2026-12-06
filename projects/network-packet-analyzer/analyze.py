import argparse
import json
import struct
from collections import Counter
from pathlib import Path

BYTE_ORDER = {
    bytes.fromhex("d4c3b2a1"): "<",
    bytes.fromhex("4d3cb2a1"): "<",
    bytes.fromhex("a1b2c3d4"): ">",
    bytes.fromhex("a1b23c4d"): ">",
}


def classify(frame):
    if len(frame) < 14:
        return "truncated"
    offset = 14
    ethertype = int.from_bytes(frame[12:14], "big")
    while ethertype in (0x8100, 0x88A8):
        if len(frame) < offset + 4:
            return "truncated"
        ethertype = int.from_bytes(frame[offset + 2:offset + 4], "big")
        offset += 4
    if ethertype != 0x0800:
        return "other Ethernet"

    ip = frame[offset:]
    if len(ip) < 20 or ip[0] >> 4 != 4:
        return "truncated"
    header_length = (ip[0] & 15) * 4
    total_length = int.from_bytes(ip[2:4], "big")
    if header_length < 20 or total_length < header_length or len(ip) < header_length:
        return "invalid IPv4"
    protocol = ip[9]
    if protocol == 17:
        return "UDP"
    if protocol != 6:
        return f"IPv4 protocol {protocol}"
    fragment_offset = int.from_bytes(ip[6:8], "big") & 0x1fff
    ports = ip[header_length:min(total_length, header_length + 4)]
    if fragment_offset == 0 and len(ports) == 4 and 80 in struct.unpack(">HH", ports):
        return "HTTP port (TCP)"
    return "TCP"


def analyze(stream):
    magic = stream.read(4)
    if magic not in BYTE_ORDER:
        raise ValueError("expected classic PCAP")
    order = BYTE_ORDER[magic]
    header = stream.read(20)
    if len(header) != 20:
        raise ValueError("truncated global header")
    major, minor, _, _, snaplen, link_type = struct.unpack(order + "HHIIII", header)
    if (major, minor) != (2, 4) or (link_type & 0xffff) != 1 or not snaplen:
        raise ValueError("expected PCAP 2.4 with Ethernet frames")

    counts = Counter()
    while record := stream.read(16):
        if len(record) != 16:
            raise ValueError("truncated packet record")
        _, _, captured, original = struct.unpack(order + "IIII", record)
        if captured > min(snaplen, original, 16 * 1024 * 1024):
            raise ValueError("invalid captured length")
        frame = stream.read(captured)
        if len(frame) != captured:
            raise ValueError("truncated packet data")
        counts[classify(frame)] += 1
    return {"packets": sum(counts.values()), "protocols": dict(sorted(counts.items()))}


def main():
    parser = argparse.ArgumentParser(description="Summarize an Ethernet PCAP")
    parser.add_argument("pcap", type=Path)
    args = parser.parse_args()
    try:
        with args.pcap.open("rb") as stream:
            print(json.dumps(analyze(stream), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
