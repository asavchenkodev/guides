/* The running example at driver level: IMU burst over SPI (DMA), convert, filter, pack and send a CAN frame.
   QEMU's mps2 board has no SPI/DMA/CAN, so the register blocks below are RAM structs with the same shape. */
#include "cm7.h"
#include "app.h"

can_regs_t can_fake;                      /* stands in for the CAN controller's TX mailbox registers */

/* Big-endian IMU registers: gyro x,y,z, accel x,y,z, temperature, frame counter (16 bytes). */
void imu_convert(const uint8_t *raw, imu_sample_t *s)
{
  for (int i = 0; i < 3; i++) {
    s->gyro[i]  = (int16_t)((raw[2 * i] << 8) | raw[2 * i + 1]);
    s->accel[i] = (int16_t)((raw[6 + 2 * i] << 8) | raw[6 + 2 * i + 1]);
  }
  s->temp = (int16_t)((raw[12] << 8) | raw[13]);
  s->counter = (uint16_t)((raw[14] << 8) | raw[15]);
}

/* First-order low-pass on yaw rate and longitudinal acceleration (float: uses the FPU). */
void filter_update(filter_t *f, const imu_sample_t *s)
{
  const float a = 0.2f;
  f->yaw_rate_dps += a * ((float)s->gyro[2] / 16.4f - f->yaw_rate_dps);   /* 16.4 LSB per deg/s */
  f->accel_x_g    += a * ((float)s->accel[0] / 2048.0f - f->accel_x_g);   /* 2048 LSB per g */
  f->n++;
}

/* Explicit little-endian (Intel) packing of the CAN payload: no struct overlay, no packing pragmas.
   Signals: yaw rate 16 bit signed, 0.01 deg/s per bit; accel x 16 bit signed, 0.001 g per bit;
   alive counter 4 bit; CRC-8 SAE J1850 in byte 7. */
static uint8_t crc8_j1850(const uint8_t *d, int n)
{
  uint8_t crc = 0xFF;
  for (int i = 0; i < n; i++) {
    crc ^= d[i];
    for (int b = 0; b < 8; b++) crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x1D) : (uint8_t)(crc << 1);
  }
  return crc ^ 0xFF;
}

void can_pack(const filter_t *f, uint8_t alive, uint8_t out[8])
{
  int16_t yaw = (int16_t)(f->yaw_rate_dps * 100.0f);
  int16_t ax  = (int16_t)(f->accel_x_g * 1000.0f);
  out[0] = (uint8_t)yaw;           out[1] = (uint8_t)((uint16_t)yaw >> 8);
  out[2] = (uint8_t)ax;            out[3] = (uint8_t)((uint16_t)ax >> 8);
  out[4] = 0; out[5] = 0;
  out[6] = (uint8_t)(alive & 0x0F);
  out[7] = crc8_j1850(out, 7);
}

int can_send(volatile can_regs_t *can, uint32_t id, const uint8_t *d, uint8_t len)
{
  if (!(can->TSR & CAN_TSR_TME0)) return -1;          /* mailbox 0 busy: a load from the peripheral */
  can->TDTR = len;
  can->TDLR = (uint32_t)d[0] | (uint32_t)d[1] << 8 | (uint32_t)d[2] << 16 | (uint32_t)d[3] << 24;
  can->TDHR = (uint32_t)d[4] | (uint32_t)d[5] << 8 | (uint32_t)d[6] << 16 | (uint32_t)d[7] << 24;
  can->TIR  = (id << 21) | CAN_TIR_TXRQ;              /* standard 11-bit id, request transmission */
  return 0;
}

/* Logging is often the deepest stack path in small firmware: a formatting buffer on the stack. */
void log_frame(const char *tag, const uint8_t *d, int n)
{
  char line[64];
  int k = 0;
  while (*tag && k < 20) line[k++] = *tag++;
  for (int i = 0; i < n && k < 60; i++) {
    const char *hx = "0123456789ABCDEF";
    line[k++] = ' '; line[k++] = hx[d[i] >> 4]; line[k++] = hx[d[i] & 15];
  }
  line[k++] = '\n'; line[k] = 0;
  uart_puts(line);
}

void app_step(const uint8_t *burst, filter_t *f, int send)
{
  imu_sample_t s;
  imu_convert(burst, &s);
  filter_update(f, &s);
  if (send) {
    uint8_t frame[8];
    can_fake.TSR = CAN_TSR_TME0;
    can_pack(f, (uint8_t)(f->n / 10), frame);
    can_send(&can_fake, 0x1A0, frame, 8);
    log_frame("CAN 1A0:", frame, 8);
  }
}
