/* UART output, semihosting exit and the two libc functions the compiler may call on its own. */
#include "cm7.h"
#include <stddef.h>

void uart_init(void)
{
  UART0_BAUDDIV = 16;          /* the mps2 UART needs a divider >= 16 to transmit */
  UART0_CTRL = 1u;             /* TX enable */
}

void uart_puts(const char *s)
{
  while (*s) {
    while (UART0_STATE & 1u) { }   /* TX buffer full: poll */
    UART0_DATA = (uint8_t)*s++;
  }
}

void uart_hex(uint32_t v)
{
  char b[11] = "0x";
  for (int i = 0; i < 8; i++) b[2 + i] = "0123456789ABCDEF"[(v >> (28 - 4 * i)) & 15u];
  b[10] = 0;
  uart_puts(b);
}

void uart_dec(uint32_t v)
{
  char b[12]; int i = 11; b[i] = 0;
  do { b[--i] = (char)('0' + v % 10u); v /= 10u; } while (v);
  uart_puts(&b[i]);
}

/* Semihosting: BKPT 0xAB traps to the debugger (here QEMU). Without a debugger attached this would fault. */
void semihost_exit(int code)
{
  uint32_t block[2] = { 0x20026u /* ADP_Stopped_ApplicationExit */, (uint32_t)code };
  register uint32_t r0 __asm("r0") = 0x20u;   /* SYS_EXIT_EXTENDED */
  register uint32_t r1 __asm("r1") = (uint32_t)block;
  __asm volatile("bkpt #0xAB" : "+r"(r0) : "r"(r1) : "memory");
  for (;;) { }
}

void *memcpy(void *d, const void *s, size_t n)
{
  uint8_t *dp = d; const uint8_t *sp = s;
  while (n--) *dp++ = *sp++;
  return d;
}

void *memset(void *d, int c, size_t n)
{
  uint8_t *dp = d;
  while (n--) *dp++ = (uint8_t)c;
  return d;
}
