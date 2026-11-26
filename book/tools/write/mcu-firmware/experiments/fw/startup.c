/* Startup code: vector table and Reset_Handler written in C (no assembly file needed on Cortex-M). */
#include "cm7.h"

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _sstack, _estack;
int main(void);

void Reset_Handler(void);
void Default_Handler(void) { uart_puts("unexpected exception\n"); semihost_exit(3); }

#define WEAK_ALIAS __attribute__((weak, alias("Default_Handler")))
void NMI_Handler(void) WEAK_ALIAS;
void HardFault_Handler(void) WEAK_ALIAS;
void MemManage_Handler(void) WEAK_ALIAS;
void BusFault_Handler(void) WEAK_ALIAS;
void UsageFault_Handler(void) WEAK_ALIAS;
void SVC_Handler(void) WEAK_ALIAS;
void PendSV_Handler(void) WEAK_ALIAS;
void SysTick_Handler(void) WEAK_ALIAS;
void DataReady_IRQHandler(void) WEAK_ALIAS;
void Can_IRQHandler(void) WEAK_ALIAS;
void DmaDone_IRQHandler(void) WEAK_ALIAS;
void Log_IRQHandler(void) WEAK_ALIAS;

typedef void (*vector_t)(void);
#pragma GCC diagnostic ignored "-Woverride-init"
__attribute__((section(".isr_vector"), used))
const vector_t vector_table[16 + 32] = {
  [0 ... 47]     = Default_Handler,
  [0]            = (vector_t)&_estack,     /* initial MSP: loaded by hardware from address 0x0 */
  [1]            = Reset_Handler,          /* initial PC:  loaded by hardware from address 0x4 */
  [2]            = NMI_Handler,
  [3]            = HardFault_Handler,
  [4]            = MemManage_Handler,
  [5]            = BusFault_Handler,
  [6]            = UsageFault_Handler,
  [7 ... 10]     = 0,                      /* reserved */
  [11]           = SVC_Handler,
  [12 ... 13]    = 0,
  [14]           = PendSV_Handler,
  [15]           = SysTick_Handler,
  [16 + IRQ_DRDY] = DataReady_IRQHandler,
  [16 + IRQ_CAN]  = Can_IRQHandler,
  [16 + IRQ_DMA]  = DmaDone_IRQHandler,
  [16 + IRQ_LOG]  = Log_IRQHandler,
};

#define STACK_PAINT 0xC5C5C5C5u

__attribute__((noreturn)) void Reset_Handler(void)
{
  /* 1. FPU on before any code that may use floating point (CP10, CP11 full access). */
  SCB_CPACR |= 0xFu << 20;
  dsb(); isb();

  /* 2. Copy .data initial values from flash (LMA) to RAM (VMA). */
  uint32_t *src = &_sidata, *dst = &_sdata;
  while (dst < &_edata) *dst++ = *src++;

  /* 3. Zero .bss. */
  for (dst = &_sbss; dst < &_ebss; ) *dst++ = 0;

  /* 4. Paint the unused stack so the high-water mark can be measured later. */
  uint32_t *sp_now = (uint32_t *)get_sp();
  for (dst = &_sstack; dst < sp_now - 16; ) *dst++ = STACK_PAINT;

  /* 5. Point VTOR at our table (a bootloader may have left it elsewhere). */
  SCB_VTOR = (uint32_t)vector_table;
  dsb(); isb();

  main();
  for (;;) { }
}

uint32_t stack_high_water(void)
{
  uint32_t *p = &_sstack + 256 / 4;           /* skip the MPU guard: reading it would fault */
  while (p < &_estack && *p == STACK_PAINT) p++;
  return (uint32_t)((uint8_t *)&_estack - (uint8_t *)p);
}
