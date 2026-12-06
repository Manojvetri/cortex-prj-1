# Network Packet Analyzer

New portfolio implementation. Reads classic Ethernet PCAP files and reports counts by IPv4 protocol, including HTTP traffic on TCP port 80. It inspects packet metadata and leaves payloads out of the report.

Run `python analyze.py capture.pcap`. For live troubleshooting, capture traffic you are authorized to inspect in Wireshark and save it in classic PCAP format. This reader accepts microsecond or nanosecond PCAP files in either byte order, with optional Ethernet VLAN tags. IPv6 and PCAPNG require conversion or another reader.

Run `python -m unittest` for the synthetic capture tests.
