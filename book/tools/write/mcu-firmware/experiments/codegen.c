/* What the compiler makes of register access, volatile, packing and critical sections.
   Run: sh codegen.sh   (prints the disassembly of each function for Cortex-M7 and Cortex-M0+) */
#include <stdint.h>

#define SPI1_SR_PLAIN (*(uint32_t *)0x40013008u)            /* WRONG: not volatile */
#define SPI1_SR       (*(volatile uint32_t *)0x40013008u)
#define GPIOA_ODR     (*(volatile uint32_t *)0x40020014u)
#define GPIOA_BSRR    (*(volatile uint32_t *)0x40020018u)
#define SR_RXNE       (1u << 0)

/* 1. Polling a status flag without volatile: the load is hoisted out of the loop. */
void wait_rx_plain(void)    { while (!(SPI1_SR_PLAIN & SR_RXNE)) { } }
/* 2. The same with volatile: one load per iteration. */
void wait_rx(void)          { while (!(SPI1_SR & SR_RXNE)) { } }

/* 3. A flag set by an ISR. Without volatile the loop may never see the change. */
int data_ready_plain;
volatile int data_ready;
void wait_flag_plain(void)  { while (!data_ready_plain) { } }
void wait_flag(void)        { while (!data_ready) { } }

/* 4. Read-modify-write versus an atomic set/reset register. */
void led_on_rmw(void)       { GPIOA_ODR |= 1u << 5; }
void led_on_bsrr(void)      { GPIOA_BSRR = 1u << 5; }

/* 5. Packed structures: the compiler must assume misalignment. */
struct __attribute__((packed)) wire { uint8_t type; uint32_t value; uint16_t crc; };
struct natural { uint8_t type; uint32_t value; uint16_t crc; };
uint32_t get_packed(const struct wire *w)    { return w->value; }
uint32_t get_natural(const struct natural *n) { return n->value; }
unsigned sizes(void) { return sizeof(struct wire) * 100 + sizeof(struct natural); }   /* 7 and 12 */

/* 6. Explicit big-endian decode versus a byte swap instruction. */
uint32_t be32_shift(const uint8_t *p) { return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3]; }
uint32_t be32_bswap(uint32_t v)       { return __builtin_bswap32(v); }

/* 7. Critical sections: PRIMASK (all maskable interrupts) versus BASEPRI (only priority >= 0x40 numerically). */
volatile uint32_t shared_hi, shared_lo;
uint64_t read64_primask(void)
{
  uint32_t p; __asm volatile("mrs %0, primask\n cpsid i" : "=r"(p) :: "memory");
  uint64_t v = (uint64_t)shared_hi << 32 | shared_lo;
  __asm volatile("msr primask, %0" :: "r"(p) : "memory");
  return v;
}
uint64_t read64_basepri(void)
{
  uint32_t old, lvl = 0x40;
  __asm volatile("mrs %0, basepri\n msr basepri_max, %1" : "=&r"(old) : "r"(lvl) : "memory");   /* "=&r": early clobber, see text */
  uint64_t v = (uint64_t)shared_hi << 32 | shared_lo;
  __asm volatile("msr basepri, %0" :: "r"(old) : "memory");
  return v;
}

/* 8. Clearing a peripheral's interrupt flag at the end of an ISR: add a DSB so the write lands before the
      exception return, or the still-asserted request re-enters the ISR. */
#define TIM2_SR (*(volatile uint32_t *)0x40000010u)
void tim2_isr_late_clear(void) { TIM2_SR = ~1u; }
void tim2_isr_late_clear_dsb(void) { TIM2_SR = ~1u; __asm volatile("dsb" ::: "memory"); }
