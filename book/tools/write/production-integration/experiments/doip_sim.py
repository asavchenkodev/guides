#!/usr/bin/env python3
"""DoIP (ISO 13400-2) on loopback: a minimal gateway/ECU simulator and a tester using the doipclient package.

Run under tcpdump to get a real capture that Wireshark/tshark decodes as DoIP and UDS:
    tcpdump -i lo -w out/doip.pcap 'port 13400' &  python3 doip_sim.py ; kill %1
    tshark -r out/doip.pcap -Y doip -O doip,uds

The simulator answers: vehicle identification (UDP), routing activation, diagnostic messages to the camera ECU
(logical address 0x1A10) behind the gateway (0x1010): ReadDataByIdentifier F189 / F18C and ReadDTCInformation 19 02.
VIN and addresses are invented.
"""
import socket
import struct
import threading
import time

from doipclient import DoIPClient

import os
NODELAY = os.environ.get('NODELAY_ENV') == '1'   # NODELAY_ENV=1: disable Nagle on the server socket
GW, CAM, TESTER = 0x1010, 0x1A10, 0x0E80
VIN = b'WTESTVIN000000042'           # 17 characters, invented
EID = bytes.fromhex('02C0FFEE0042')


def hdr(ptype, payload, ver=2):
    return struct.pack('>BBHI', ver, ver ^ 0xFF, ptype, len(payload)) + payload


def uds(req):
    if req[:3] == b'\x22\xF1\x89':
        return b'\x62\xF1\x89' + b'04.12.0'
    if req[:3] == b'\x22\xF1\x8C':
        return b'\x62\xF1\x8C' + b'CAM24W1100873'
    if req[:2] == b'\x19\x02':
        # availability mask FF, two DTCs: B1A1F-29 (status 0x28: confirmed, failed since last clear, not now)
        # and U0123-87 (status 0x2F: currently failing, pending, confirmed)
        return b'\x59\x02\xFF' + bytes.fromhex('9A1F29') + b'\x28' + bytes.fromhex('C12387') + b'\x2F'
    if req[:1] == b'\x3E':
        return None if req[1] & 0x80 else b'\x7E\x00'
    return bytes([0x7F, req[0], 0x11])


def udp_server(stop):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('127.0.0.1', 13400))
    s.settimeout(0.2)
    while not stop.is_set():
        try:
            data, peer = s.recvfrom(4096)
        except socket.timeout:
            continue
        ver, inv, ptype, ln = struct.unpack('>BBHI', data[:8])
        if ptype == 0x0001:          # vehicle identification request
            payload = VIN + struct.pack('>H', GW) + EID + EID + b'\x00\x00'   # VIN, address, EID, GID, action, sync
            s.sendto(hdr(0x0004, payload, ver), peer)
    s.close()


def tcp_server(stop):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 13400))
    srv.listen(1)
    srv.settimeout(0.2)
    while not stop.is_set():
        try:
            c, _ = srv.accept()
        except socket.timeout:
            continue
        c.settimeout(0.2)
        if NODELAY:
            c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        buf = b''
        while not stop.is_set():
            try:
                d = c.recv(4096)
            except socket.timeout:
                continue
            if not d:
                break
            buf += d
            while len(buf) >= 8:
                ver, inv, ptype, ln = struct.unpack('>BBHI', buf[:8])
                if len(buf) < 8 + ln:
                    break
                p, buf = buf[8:8 + ln], buf[8 + ln:]
                if ptype == 0x0005:      # routing activation request
                    sa = struct.unpack('>H', p[:2])[0]
                    c.sendall(hdr(0x0006, struct.pack('>HHB', sa, GW, 0x10) + b'\x00' * 4, ver))
                elif ptype == 0x8001:    # diagnostic message
                    sa, ta = struct.unpack('>HH', p[:4])
                    c.sendall(hdr(0x8002, struct.pack('>HHB', ta, sa, 0x00) + p[4:], ver))   # positive ack
                    rsp = uds(p[4:])
                    if rsp:
                        time.sleep(0.004)
                        c.sendall(hdr(0x8001, struct.pack('>HH', ta, sa) + rsp, ver))
        c.close()
    srv.close()


def main():
    stop = threading.Event()
    for fn in (udp_server, tcp_server):
        threading.Thread(target=fn, args=(stop,), daemon=True).start()
    time.sleep(0.3)
    # 1. vehicle identification over UDP (unicast here; in a car the tester broadcasts or waits for announcements)
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    u.settimeout(1)
    u.sendto(hdr(0x0001, b''), ('127.0.0.1', 13400))
    data, _ = u.recvfrom(4096)
    print('vehicle identification response:', data.hex(' '))
    # 2. TCP connection, routing activation (done by DoIPClient on connect), diagnostic requests to the camera ECU
    c = DoIPClient('127.0.0.1', CAM, client_logical_address=TESTER)
    for req in (b'\x22\xF1\x89', b'\x22\xF1\x8C', b'\x19\x02\x08'):
        c.send_diagnostic(req)
        rsp = c.receive_diagnostic()
        print(req.hex(' '), '->', rsp.hex(' '))
    c.close()
    stop.set()
    time.sleep(0.5)


if __name__ == '__main__':
    main()
