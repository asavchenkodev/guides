#!/usr/bin/env python3
"""Cross-check the firmware's hand-written CAN packing (QEMU output) against a DBC decoded by cantools."""
import cantools
DBC = '''VERSION ""
BS_:
BU_: IMU
BO_ 416 ImuStatus: 8 IMU
 SG_ YawRate : 0|16@1- (0.01,0) [-327.68|327.67] "deg/s" Vector__XXX
 SG_ AccelX : 16|16@1- (0.001,0) [-32.768|32.767] "g" Vector__XXX
 SG_ Alive : 48|4@1+ (1,0) [0|15] "" Vector__XXX
 SG_ Crc : 56|8@1+ (1,0) [0|255] "" Vector__XXX
'''
db = cantools.database.load_string(DBC, 'dbc')
m = db.get_message_by_name('ImuStatus')
def crc8(d):                       # CRC-8 SAE J1850: poly 0x1D, init 0xFF, final xor 0xFF
    c = 0xFF
    for b in d:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 0x1D) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c ^ 0xFF
fw = bytes.fromhex('F906B20000000160')   # printed by the firmware in QEMU (qemu_output.txt, DEMO 0)
print('firmware bytes :', fw.hex(' ').upper())
print('decoded via DBC:', m.decode(fw))
print('CRC over bytes 0..6 =', hex(crc8(fw[:7])), '(byte 7 is', hex(fw[7]) + ')')
print('expected yaw 20*(1-0.8^10) =', round(20 * (1 - 0.8 ** 10), 3), ' accel 410/2048*(1-0.8^10) =', round(410 / 2048 * (1 - 0.8 ** 10), 4))
