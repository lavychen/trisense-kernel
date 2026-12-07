#!/usr/bin/env python3
"""Send exactly three identifiable unencrypted GRE test frames; no forwarding."""
import json
import socket
import struct
import sys
import time

iface, destination_mac, src, dst, key, inner_src = sys.argv[1:]


def checksum(data):
    if len(data) % 2:
        data += b'\0'
    total = sum(struct.unpack('!' + 'H' * (len(data) // 2), data))
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    return ~total & 65535


def ip(source, destination, protocol, payload):
    head = struct.pack('!BBHHHBBH4s4s', 0x45, 0, 20 + len(payload), 505, 0x4000, 64, protocol, 0,
                       socket.inet_aton(source), socket.inet_aton(destination))
    return head[:10] + struct.pack('!H', checksum(head)) + head[12:] + payload


def mac(text):
    return bytes.fromhex(text.replace(':', ''))


s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
s.bind((iface, 0))
source_mac = s.getsockname()[4]
payload = b'K05-UNENCRYPTED-INJECTION'
udp = struct.pack('!HHHH', 45906, 45905, 8 + len(payload), 0) + payload
inner = mac('02:05:00:ff:00:01') + mac('02:05:00:00:01:01') + b'\x08\x00' + ip(inner_src, '192.168.102.1', 17, udp)
gre = struct.pack('!HHI', 0x2000, 0x6558, int(key)) + inner
frame = mac(destination_mac) + source_mac + b'\x08\x00' + ip(src, dst, 47, gre)
for _ in range(3):
    s.send(frame)
    time.sleep(.1)
print(json.dumps(dict(frames=3, outer_source=src, outer_destination=dst, key=int(key), inner_source=inner_src,
                      marker=payload.decode(), frame_bytes=len(frame))))
