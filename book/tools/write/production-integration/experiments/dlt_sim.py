#!/usr/bin/env python3
"""Write and read back real DLT (AUTOSAR Log and Trace protocol) messages with the pydlt package.

Produces:
  out/coldstart.dlt          a DLT file (storage header + standard + extended header + verbose payload per message)
  out/dlt_listing.txt        the messages formatted like a DLT viewer table
  out/dlt_hexdump.txt        one message byte by byte, split into its headers
  out/dlt_sizes.txt          verbose vs non-verbose size of the same message
The scenario (ECU, application and context ids, values) is invented for the chapter's running story.
Run: python3 dlt_sim.py
"""
from pathlib import Path

from pydlt import (ArgumentString, ArgumentUInt32, ArgumentUInt8, ArgumentSInt8, ArgumentFloat32, DltFileReader,
                   DltFileWriter, DltMessage, MessageLogInfo, MessageType, StorageHeader)

OUT = Path(__file__).resolve().parent / 'out'
OUT.mkdir(exist_ok=True)
S = ArgumentString
U32, U8, S8, F32 = ArgumentUInt32, ArgumentUInt8, ArgumentSInt8, ArgumentFloat32
L = MessageLogInfo

# (time since power-on in s, app, ctx, level, args)
EVENTS = [
    (0.412, 'SYS', 'BOOT', L.DLT_LOG_INFO, [S('boot slot'), S('B'), S('bootcount'), U8(1)]),
    (0.415, 'SYS', 'BOOT', L.DLT_LOG_INFO, [S('reset reason'), S('POWER_ON'), S('board temp C'), S8(-24)]),
    (0.988, 'CAMS', 'LINK', L.DLT_LOG_INFO, [S('deser lock'), S('port'), U8(0), S('ok'), S('port'), U8(1), S('ok'), S('port'), U8(2), S('ok'), S('port'), U8(3), S('ok')]),
    (1.204, 'CAMS', 'STRM', L.DLT_LOG_INFO, [S('stream start cam'), U8(2), S('fps'), F32(30.0)]),
    (1.537, 'SVIW', 'MAIN', L.DLT_LOG_INFO, [S('first frame displayed ms'), U32(1537)]),
    (14.722, 'CAMS', 'LINK', L.DLT_LOG_WARN, [S('lock lost port'), U8(1), S('crc errors'), U32(37)]),
    (14.723, 'CAMS', 'LINK', L.DLT_LOG_INFO, [S('relock attempt'), U8(1)]),
    (14.981, 'CAMS', 'LINK', L.DLT_LOG_WARN, [S('relock failed port'), U8(1), S('attempt'), U8(1)]),
    (15.240, 'CAMS', 'LINK', L.DLT_LOG_WARN, [S('relock failed port'), U8(1), S('attempt'), U8(2)]),
    (15.262, 'DIAG', 'DEM', L.DLT_LOG_INFO, [S('event'), S('CamLeftVideoSignal'), S('FDC'), S8(127), S('status'), S('0x2F')]),
    (15.263, 'SVIW', 'MAIN', L.DLT_LOG_WARN, [S('degraded: cam'), U8(1), S('masked, view shows placeholder')]),
    (15.499, 'CAMS', 'LINK', L.DLT_LOG_ERROR, [S('relock failed port'), U8(1), S('attempt'), U8(3), S('giving up until next cycle')]),
    (31.006, 'PHM', 'SUPV', L.DLT_LOG_INFO, [S('checkpoint ok'), S('SVIW'), S('alive'), U32(1)]),
]


def main():
    msgs = []
    for i, (t, app, ctx, lvl, args) in enumerate(EVENTS):
        sec = 1773472320 + int(t)                        # storage header: wall clock of the logger
        sh = StorageHeader(sec, int((t % 1) * 1e6), 'CAM1')
        m = DltMessage.create_verbose_message(args, MessageType.DLT_TYPE_LOG, lvl, app, ctx,
                                              timestamp=int(t * 10000), session_id=0, ecu_id='CAM1',
                                              message_counter=i, str_header=sh)
        msgs.append(m)
    with DltFileWriter(OUT / 'coldstart.dlt') as w:
        w.write_messages(msgs)

    rows = []
    for i, m in enumerate(DltFileReader(OUT / 'coldstart.dlt')):
        std, ext = m.std_header, m.ext_header
        lvl = {1: 'fatal', 2: 'error', 3: 'warn', 4: 'info', 5: 'debug', 6: 'verb'}[int(ext.message_type_info)]
        text = ' '.join(str(a.data) if not isinstance(a.data, float) else f'{a.data:.1f}' for a in m.verbose_payload.arguments)
        rows.append(f'{i:3d}  {std.timestamp / 10000:9.4f}  {std.message_counter:3d}  {std.ecu_id}  {ext.application_id:<4} '
                    f'{ext.context_id:<4}  log {lvl:<5} V {ext.number_of_arguments:2d}  {text}')
    (OUT / 'dlt_listing.txt').write_text('\n'.join(rows) + '\n')

    m = msgs[5]
    b = m.to_bytes()
    sh, rest = b[:16], b[16:]
    std_len = 4 + 4 + 4 + 4            # HTYP MCNT LEN + ECU + SEID + TMSP
    parts = [('storage header', sh), ('standard header', rest[:std_len]), ('extended header', rest[std_len:std_len + 10]),
             ('payload', rest[std_len + 10:])]
    out = []
    for name, p in parts:
        out.append(f'{name:16s} ({len(p):2d} B): ' + ' '.join(f'{x:02X}' for x in p))
    (OUT / 'dlt_hexdump.txt').write_text('\n'.join(out) + '\n')

    nv = DltMessage.create_non_verbose_message(1201, bytes([1]) + (37).to_bytes(4, 'little'), timestamp=147220,
                                               ecu_id='CAM1', session_id=0)
    (OUT / 'dlt_sizes.txt').write_text(
        f'verbose message (without storage header): {len(rest)} bytes\n'
        f'non-verbose message with id 1201 and the two numbers: {len(nv.to_bytes())} bytes\n')
    print((OUT / 'dlt_listing.txt').read_text())
    print((OUT / 'dlt_hexdump.txt').read_text())
    print((OUT / 'dlt_sizes.txt').read_text())


if __name__ == '__main__':
    main()
