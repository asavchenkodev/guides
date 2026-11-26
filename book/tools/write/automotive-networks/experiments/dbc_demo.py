#!/usr/bin/env python3
"""Encode and decode two CAN messages with cantools from chassis.dbc (illustrative database)."""
import cantools
db = cantools.database.load_file('chassis.dbc')
m = db.get_message_by_name('VehSpeed')
raw = m.encode({'VehSpeed': 30.0, 'VehSpeedValid': 1, 'VehSpeed_Counter': 5, 'VehSpeed_CRC': 0x3C})
print(f"VehSpeed id=0x{m.frame_id:03X} dlc={m.length} data={raw.hex(' ').upper()}")
print(db.decode_message(0x0C4, raw))
b = db.get_message_by_name('BrakeReq')
raw = b.encode({'DecelRequest': -6.0, 'AebActive': 1, 'BrakeReq_Counter': 9, 'BrakeReq_CRC': 0xA7})
print(f"BrakeReq id=0x{b.frame_id:03X} data={raw.hex(' ').upper()}")
print(db.decode_message('BrakeReq', raw))
for s in b.signals:
    print(f"  {s.name:17s} start={s.start:2d} len={s.length:2d} scale={s.scale} offset={s.offset} unit={s.unit or '-'}")
