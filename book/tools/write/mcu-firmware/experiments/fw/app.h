#ifndef APP_H
#define APP_H
#include <stdint.h>

typedef struct { volatile uint32_t TSR, TIR, TDTR, TDLR, TDHR; } can_regs_t;
#define CAN_TSR_TME0 (1u << 26)
#define CAN_TIR_TXRQ (1u << 0)

typedef struct { int16_t gyro[3], accel[3], temp; uint16_t counter; } imu_sample_t;
typedef struct { float yaw_rate_dps, accel_x_g; uint32_t n; } filter_t;

extern can_regs_t can_fake;
void imu_convert(const uint8_t *raw, imu_sample_t *s);
void filter_update(filter_t *f, const imu_sample_t *s);
void can_pack(const filter_t *f, uint8_t alive, uint8_t out[8]);
int  can_send(volatile can_regs_t *can, uint32_t id, const uint8_t *d, uint8_t len);
void log_frame(const char *tag, const uint8_t *d, int n);
void app_step(const uint8_t *burst, filter_t *f, int send);
uint32_t stack_high_water(void);
#endif
