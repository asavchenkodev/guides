/* Demo firmware for the bare-metal chapter. Build one variant per DEMO value (see build.sh):
   0 boot facts and the running example, 1 interrupt nesting and stack frames, 2 torn 64-bit read,
   3 BusFault from a DMA overrun, 4 null callback, 5 divide by zero, 6 stack overflow into an MPU guard. */
#include "cm7.h"
#include "app.h"
#include <stddef.h>
void *memcpy(void *d, const void *s, size_t n);

#ifndef DEMO
#define DEMO 0
#endif

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _sstack, _estack, _end;
extern const void *vector_table[];

uint32_t boot_count_init = 0x1234ABCDu;      /* .data: its initial value is copied from flash */
uint32_t zeroed;                             /* .bss */
__attribute__((unused)) static const uint8_t burst_ref[16] = {       /* one IMU burst as the sensor sends it (big-endian) */
  0x00, 0x12, 0xFF, 0xE0, 0x01, 0x48,        /* gyro x, y, z: 18, -32, 328 LSB -> yaw 20.0 deg/s */
  0x01, 0x9A, 0xFF, 0x80, 0x08, 0x00,        /* accel x, y, z: 410, -128, 2048 LSB -> 0.2 g, ~0, 1 g */
  0x0C, 0x2A,                                /* temperature raw */
  0x01, 0x37 };                              /* frame counter 0x0137 */

/* ---------- fault handling: one naked entry per fault, one C function that reads the stacked frame */
typedef struct { uint32_t r0, r1, r2, r3, r12, lr, pc, xpsr; } frame_t;
struct crash_rec { uint32_t magic, which, exc_return, sp, cfsr, hfsr, mmfar, bfar; frame_t f; };
__attribute__((section(".noinit"))) struct crash_rec crash;

#define FAULT_ENTRY(name, id) __attribute__((naked)) void name(void) { __asm volatile( \
  "tst lr, #4\n ite eq\n mrseq r0, msp\n mrsne r0, psp\n mov r1, lr\n movs r2, #" #id "\n b fault_c\n"); }
FAULT_ENTRY(HardFault_Handler, 3)
FAULT_ENTRY(MemManage_Handler, 4)
FAULT_ENTRY(BusFault_Handler, 5)
FAULT_ENTRY(UsageFault_Handler, 6)

static void kv(const char *k, uint32_t v) { uart_puts(k); uart_hex(v); uart_puts("\n"); }

__attribute__((used, noreturn)) void fault_c(const frame_t *f, uint32_t exc_return, uint32_t which)
{
  crash.magic = 0xDEADFA17u; crash.which = which; crash.exc_return = exc_return; crash.sp = (uint32_t)f;
  crash.cfsr = SCB_CFSR; crash.hfsr = SCB_HFSR; crash.mmfar = SCB_MMFAR; crash.bfar = SCB_BFAR; crash.f = *f;
  static const char *names[] = { "", "", "", "HardFault", "MemManage", "BusFault", "UsageFault" };
  uart_puts("*** "); uart_puts(names[which]); uart_puts("\n");
  kv("EXC_RETURN ", exc_return); kv("frame at   ", (uint32_t)f);
  kv("R0   ", f->r0); kv("R1   ", f->r1); kv("R2   ", f->r2); kv("R3   ", f->r3);
  kv("R12  ", f->r12); kv("LR   ", f->lr); kv("PC   ", f->pc); kv("xPSR ", f->xpsr);
  kv("CFSR  ", crash.cfsr); kv("HFSR  ", crash.hfsr); kv("MMFAR ", crash.mmfar); kv("BFAR  ", crash.bfar);
  semihost_exit(1);
  for (;;) { }
}

/* ---------- interrupt demo: record, don't print, inside ISRs */
typedef struct { char tag; uint32_t sp, exc_return, ipsr; } ev_t;
__attribute__((unused)) static ev_t ev[16]; static volatile int nev;
__attribute__((unused)) static uint32_t get_ipsr(void) { uint32_t v; __asm volatile("mrs %0, ipsr" : "=r"(v)); return v; }
#define RECORD(t) do { ev[nev].tag = (t); ev[nev].sp = get_sp(); \
  ev[nev].exc_return = (uint32_t)__builtin_return_address(0); ev[nev].ipsr = get_ipsr(); nev++; } while (0)

static volatile uint32_t ticks_hi, ticks_lo;  /* 64-bit tick counter kept as two words, updated by an ISR */

#if DEMO == 1
void Can_IRQHandler(void)       { RECORD('C'); nvic_pend(IRQ_DRDY); RECORD('c'); nvic_pend(IRQ_LOG); RECORD('x'); }
void DataReady_IRQHandler(void) { RECORD('D'); }
void Log_IRQHandler(void)       { RECORD('L'); }
#elif DEMO == 2
void SysTick_Handler(void)      { if (++ticks_lo == 0) ticks_hi++; }
#endif

#if DEMO == 4
static void (*dma_done_cb)(void);              /* never registered: stays NULL in .bss */
void DmaDone_IRQHandler(void) { dma_done_cb(); }
#endif

#if DEMO == 6
__attribute__((noinline)) static uint32_t depth(uint32_t n)
{
  volatile uint8_t pad[40]; pad[0] = (uint8_t)n;
  return n == 0 ? pad[0] : depth(n - 1) + pad[0];
}
#endif

static void mpu_guard(void)
{
  /* Region 0: whole address space, background (privileged default map). Region 7: no access to the lowest
     256 bytes of the stack (stack grows down towards it). PMSAv7: size field = log2(bytes) - 1. */
  MPU_RNR = 7; MPU_RBAR = (uint32_t)&_sstack;
  MPU_RASR = (0u << 24) /* AP=000 no access */ | (1u << 28) /* XN */ | ((8u - 1u) << 1) /* 256 B */ | 1u;
  MPU_CTRL = (1u << 2) /* PRIVDEFENA */ | 1u /* ENABLE */;   /* HFNMIENA=0: MPU off inside HardFault */
  dsb(); isb();
}

int main(void)
{
  uart_init();
  mpu_guard();

#if DEMO == 0
  uart_puts("== boot facts\n");
  kv("CPUID            ", SCB_CPUID);
  kv("vector[0] (MSP)  ", (uint32_t)vector_table[0]);
  kv("vector[1] (PC)   ", (uint32_t)vector_table[1]);
  kv("VTOR             ", SCB_VTOR);
  kv("SP in main       ", get_sp());
  kv("CONTROL          ", get_control());
  kv(".data LMA (flash)", (uint32_t)&_sidata);
  kv(".data VMA (RAM)  ", (uint32_t)&_sdata);
  kv(".bss start       ", (uint32_t)&_sbss);
  kv(".bss end         ", (uint32_t)&_ebss);
  kv("end of RAM use   ", (uint32_t)&_end);
  kv("boot_count_init  ", boot_count_init);
  kv("zeroed           ", zeroed);
  kv("MPU_TYPE         ", MPU_TYPE);
  uart_puts("== running example: 10 samples at 1 kHz, CAN every 10th\n");
  filter_t f = { 0 };
  for (int i = 1; i <= 20; i++) app_step(burst_ref, &f, i % 10 == 0);
  kv("stack high-water bytes ", stack_high_water());
#elif DEMO == 1
  nvic_prio(IRQ_CAN, 0xA0); nvic_prio(IRQ_LOG, 0xA0); nvic_prio(IRQ_DRDY, 0x40);
  nvic_enable(IRQ_CAN); nvic_enable(IRQ_LOG); nvic_enable(IRQ_DRDY);
  for (int pass = 0; pass < 2; pass++) {
    if (pass == 1) { volatile float x = 1.5f; x = x * 2.0f; (void)x; }   /* touch the FPU: CONTROL.FPCA = 1 */
    nev = 0;
    uint32_t sp_main = get_sp(), ctl = get_control();
    nvic_pend(IRQ_CAN);
    dsb(); isb();
    uart_puts(pass ? "== after FPU use\n" : "== no FPU context\n");
    kv("main SP ", sp_main); kv("CONTROL ", ctl);
    for (int i = 0; i < nev; i++) {
      char t[3] = { ev[i].tag, ' ', 0 }; uart_puts(t);
      uart_puts("IPSR="); uart_dec(ev[i].ipsr); uart_puts(" SP="); uart_hex(ev[i].sp);
      uart_puts(" below main="); uart_dec(sp_main - ev[i].sp);
      uart_puts(" EXC_RETURN="); uart_hex(ev[i].exc_return); uart_puts("\n");
    }
  }
#elif DEMO == 2
  ticks_hi = 0; ticks_lo = 0xFFFFFFFFu;        /* one tick before the low word wraps */
  nvic_prio(15, 0x80);
  uint32_t hi = ticks_hi;                       /* naive read: high word first ... */
  SCB_ICSR = 1u << 26;                          /* PENDSTSET: force the SysTick ISR exactly here */
  dsb(); isb();
  uint32_t lo = ticks_lo;                       /* ... then low word: the ISR ran in between */
  kv("naive hi ", hi); kv("naive lo ", lo);
  ticks_hi = 0; ticks_lo = 0xFFFFFFFFu;
  uint32_t h1, l, h2; int tries = 0;
  do {                                          /* read hi, lo, hi again until hi is stable */
    h1 = ticks_hi;
    if (tries++ == 0) { SCB_ICSR = 1u << 26; dsb(); isb(); }
    l = ticks_lo; h2 = ticks_hi;
  } while (h1 != h2);
  kv("retry hi ", h2); kv("retry lo ", l); kv("retries  ", (uint32_t)tries);
#elif DEMO == 3
  static struct { uint8_t rx[12]; volatile can_regs_t *can; } drv = { {0}, &can_fake };   /* rx is 4 bytes too short */
  kv("drv.can before ", (uint32_t)drv.can);
  memcpy(drv.rx, burst_ref, sizeof burst_ref);  /* stands in for the DMA transfer of 16 bytes */
  kv("drv.can after  ", (uint32_t)drv.can);
  uint8_t frame[8] = { 1, 2, 3, 4, 5, 6, 7, 8 };
  can_send(drv.can, 0x1A0, frame, 8);
  uart_puts("not reached\n");
#elif DEMO == 4
  nvic_prio(IRQ_DMA, 0x40); nvic_enable(IRQ_DMA); nvic_pend(IRQ_DMA); dsb(); isb();
#elif DEMO == 5
  SCB_CCR |= 1u << 4;                           /* DIV_0_TRP */
  SCB_SHCSR |= 1u << 18;                        /* USGFAULTENA: UsageFault handled by its own handler */
  volatile uint32_t sum = 1000, count = 0;
  kv("average ", sum / count);
#elif DEMO == 6
  kv("stack bottom ", (uint32_t)&_sstack);
  kv("result ", depth(200));
#endif
  semihost_exit(0);
}
