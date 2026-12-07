#!/usr/bin/env python3
"""UDP business endpoint identity, never a forwarding process."""
import socket
import sys

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(('0.0.0.0', 45905))
while True:
    data, address = s.recvfrom(2048)
    s.sendto(sys.argv[1].encode() + b':' + data, address)
