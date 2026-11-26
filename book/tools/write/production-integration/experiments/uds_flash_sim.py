#!/usr/bin/env python3
"""A complete UDS flash sequence over ISO-TP on a virtual CAN bus, recorded as a candump-style trace.

Tester: udsoncan client (the same library many test benches use) over can-isotp.
ECU:    a small flash-bootloader simulator written here, implementing the services of a typical OEM flash
        specification (pre-programming, programming session, seed/key, erase with response pending, download,
        check memory, check dependencies, reset, post-programming).
Bus:    python-can 'virtual' interface; a third bus object records every frame with its timestamp.

Output: out/flash_trace.txt (full trace), out/flash_summary.txt (one line per UDS exchange).
The security algorithm is a toy (XOR); real ECUs use an OEM-specific algorithm or certificates (0x29).
Run: python3 uds_flash_sim.py
"""
import struct
import threading
import time
import zlib
from pathlib import Path

import can
import isotp
import udsoncan
from udsoncan.client import Client
from udsoncan.connections import PythonIsoTpConnection
from udsoncan.common.MemoryLocation import MemoryLocation

OUT = Path(__file__).resolve().parent / 'out'
OUT.mkdir(exist_ok=True)
REQ, RSP = 0x7A0, 0x7A8          # physical request / response identifiers (OEM-assigned)
IMAGE = bytes((i * 7 + 3) & 0xFF for i in range(1024))   # 1 KiB "application block" keeps the trace short
ADDR = 0x00080000
MAXBLK = 0x0102                   # maxNumberOfBlockLength = 258: SID + block counter + 256 data bytes


def isotp_params():
    return {'stmin': 0, 'blocksize': 8, 'tx_padding': 0xCC, 'tx_data_length': 8, 'rx_flowcontrol_timeout': 1000,
            'rx_consecutive_frame_timeout': 1000, 'wftmax': 0}


class Ecu(threading.Thread):
    """Flash bootloader simulator: one request in, one or more responses out."""

    def __init__(self, bus):
        super().__init__(daemon=True)
        self.notifier = can.Notifier(bus, [])
        addr = isotp.Address(isotp.AddressingMode.Normal_11bits, rxid=REQ, txid=RSP)
        self.tp = isotp.NotifierBasedCanStack(bus, self.notifier, address=addr, params=isotp_params())
        self.tp.start()
        self.session, self.unlocked, self.seed = 1, False, b''
        self.mem, self.erased, self.next_bsc, self.dl = bytearray(), False, 1, None
        self.running = True

    def send(self, b):
        self.tp.send(bytes(b))
        while self.tp.transmitting():
            time.sleep(0.0005)

    def nrc(self, sid, code):
        self.send([0x7F, sid, code])

    def run(self):
        while self.running:
            req = self.tp.recv(block=True, timeout=0.05)
            if req:
                self.handle(req)

    def handle(self, r):
        sid = r[0]
        if sid == 0x10:
            self.session = r[1]
            if r[1] == 1:
                self.unlocked = False
            self.send([0x50, r[1], 0x00, 0x32, 0x01, 0xF4])          # P2 = 50 ms, P2* = 500 x 10 ms
        elif sid == 0x3E:
            if not r[1] & 0x80:
                self.send([0x7E, r[1]])
        elif sid == 0x22:
            did = r[1] << 8 | r[2]
            data = {0xF189: b'04.12.0', 0xF195: b'SW0412', 0xF180: b'BL02.03', 0xF186: bytes([self.session])}.get(did)
            if data is None:
                return self.nrc(sid, 0x31)
            self.send(bytes([0x62, r[1], r[2]]) + data)
        elif sid == 0x85:
            self.send([0xC5, r[1]])
        elif sid == 0x28:
            self.send([0x68, r[1]])
        elif sid == 0x27:
            if self.session != 2:
                return self.nrc(sid, 0x7F)
            if r[1] == 0x11:
                self.seed = bytes([0x3A, 0x91, 0x5C, 0x07])
                self.send(bytes([0x67, 0x11]) + self.seed)
            elif r[1] == 0x12:
                key = bytes(b ^ k for b, k in zip(self.seed, b'\xA5\x5A\xC3\x3C'))
                if bytes(r[2:]) != key:
                    return self.nrc(sid, 0x35)
                self.unlocked = True
                self.send([0x67, 0x12])
        elif sid == 0x2E:
            if self.session == 2 and not self.unlocked:
                return self.nrc(sid, 0x33)
            self.send([0x6E, r[1], r[2]])
        elif sid == 0x31:
            rid = r[2] << 8 | r[3]
            if rid == 0x0203:                                          # check programming preconditions
                self.send([0x71, 0x01, 0x02, 0x03, 0x00])
            elif rid == 0xFF00:                                        # erase memory
                if not self.unlocked:
                    return self.nrc(sid, 0x33)
                self.nrc(sid, 0x78)                                    # response pending: erase takes time
                time.sleep(0.12)
                self.mem, self.erased = bytearray(b'\xFF' * len(IMAGE)), True
                self.send([0x71, 0x01, 0xFF, 0x00, 0x00])
            elif rid == 0x0202:                                        # check memory: CRC32 given by tester
                ok = struct.unpack('>I', bytes(r[4:8]))[0] == zlib.crc32(self.mem)
                self.send([0x71, 0x01, 0x02, 0x02, 0x00 if ok else 0x01])
            elif rid == 0xFF01:                                        # check programming dependencies
                self.send([0x71, 0x01, 0xFF, 0x01, 0x00])
            else:
                self.nrc(sid, 0x31)
        elif sid == 0x34:
            if not self.erased:
                return self.nrc(sid, 0x70)
            self.next_bsc = 1
            self.send([0x74, 0x20, MAXBLK >> 8, MAXBLK & 0xFF])         # lengthFormatIdentifier 0x20: 2-byte length
        elif sid == 0x36:
            if r[1] != self.next_bsc:
                return self.nrc(sid, 0x73)
            off = (r[1] - 1) * (MAXBLK - 2)
            self.mem[off:off + len(r) - 2] = r[2:]
            self.next_bsc = (self.next_bsc + 1) & 0xFF
            self.send([0x76, r[1]])
        elif sid == 0x37:
            self.send([0x77])
        elif sid == 0x11:
            self.send([0x51, r[1]])
            self.session, self.unlocked = 1, False
        elif sid == 0x14:
            self.send([0x54])
        else:
            self.nrc(sid, 0x11)


def main():
    t0 = time.time()
    rec_bus = can.Bus(interface='virtual', channel='flash', receive_own_messages=False)
    ecu_bus = can.Bus(interface='virtual', channel='flash', receive_own_messages=False)
    tst_bus = can.Bus(interface='virtual', channel='flash', receive_own_messages=False)
    frames = []
    stop = threading.Event()

    def record():
        while not stop.is_set():
            m = rec_bus.recv(timeout=0.05)
            if m:
                frames.append((m.timestamp - t0, m.arbitration_id, bytes(m.data)))
    rt = threading.Thread(target=record, daemon=True)
    rt.start()
    ecu = Ecu(ecu_bus)
    ecu.start()

    notifier = can.Notifier(tst_bus, [])
    addr = isotp.Address(isotp.AddressingMode.Normal_11bits, rxid=RSP, txid=REQ)
    tp = isotp.NotifierBasedCanStack(tst_bus, notifier, address=addr, params=isotp_params())
    conn = PythonIsoTpConnection(tp)
    cfg = dict(udsoncan.configs.default_client_config)
    cfg.update({'security_algo': lambda level, seed, params=None: bytes(b ^ k for b, k in zip(seed, b'\xA5\x5A\xC3\x3C')),
                'server_address_format': 32, 'server_memorysize_format': 32, 'p2_timeout': 1, 'p2_star_timeout': 5,
                'data_identifiers': {'default': udsoncan.AsciiCodec(7), 0xF186: '>B'}})
    marks = []

    def step(name, fn):
        marks.append((time.time() - t0, name))
        return fn()

    with Client(conn, config=cfg) as c:
        step('read SW version', lambda: c.read_data_by_identifier(0xF189))
        step('extended session', lambda: c.change_session(3))
        step('check preconditions', lambda: c.routine_control(0x0203, 1))
        step('DTC setting off', lambda: c.control_dtc_setting(2))
        step('communication control off', lambda: c.communication_control(3, 1))
        step('programming session', lambda: c.change_session(2))
        step('security access', lambda: c.unlock_security_access(0x11))
        step('write fingerprint', lambda: c.write_data_by_identifier(0xF198, 'TST0042'))
        step('erase memory', lambda: c.routine_control(0xFF00, 1, bytes([0x44]) + struct.pack('>II', ADDR, len(IMAGE))))
        step('request download', lambda: c.request_download(MemoryLocation(ADDR, len(IMAGE), 32, 32)))
        blk = MAXBLK - 2
        for i in range(0, len(IMAGE), blk):
            n = i // blk + 1
            step(f'transfer data {n}', lambda n=n, i=i: c.transfer_data(n & 0xFF, IMAGE[i:i + blk]))
        step('request transfer exit', lambda: c.request_transfer_exit())
        step('check memory', lambda: c.routine_control(0x0202, 1, struct.pack('>I', zlib.crc32(IMAGE))))
        step('check dependencies', lambda: c.routine_control(0xFF01, 1))
        step('ECU reset', lambda: c.ecu_reset(1))
        time.sleep(0.05)
        step('extended session (post)', lambda: c.change_session(3))
        step('communication control on', lambda: c.communication_control(0, 1))
        step('DTC setting on', lambda: c.control_dtc_setting(1))
        step('clear DTCs', lambda: c.clear_dtc(0xFFFFFF))
        step('default session', lambda: c.change_session(1))
        step('read SW version', lambda: c.read_data_by_identifier(0xF189))
    time.sleep(0.1)
    stop.set()
    rt.join()
    ecu.running = False

    lines = []
    mi = 0
    for ts, aid, data in frames:
        while mi < len(marks) and marks[mi][0] <= ts:
            lines.append(f'# {marks[mi][1]}')
            mi += 1
        lines.append(f'({ts:10.6f})  vcan0  {aid:03X}   [{len(data)}]  ' + ' '.join(f'{b:02X}' for b in data))
    (OUT / 'flash_trace.txt').write_text('\n'.join(lines) + '\n')
    n_req = sum(1 for _, a, _ in frames if a == REQ)
    n_rsp = sum(1 for _, a, _ in frames if a == RSP)
    (OUT / 'flash_summary.txt').write_text(
        f'frames total {len(frames)}, tester->ECU {n_req}, ECU->tester {n_rsp}\n'
        f'image {len(IMAGE)} bytes, blocks {(len(IMAGE) + MAXBLK - 3) // (MAXBLK - 2)}\n'
        f'crc32 {zlib.crc32(IMAGE):08X}, ecu memory matches: {bytes(ecu.mem) == IMAGE}\n')
    print((OUT / 'flash_summary.txt').read_text())


if __name__ == '__main__':
    main()
