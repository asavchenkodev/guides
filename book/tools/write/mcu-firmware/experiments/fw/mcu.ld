/* Linker script for the chapter's demo firmware (QEMU mps2-an500, Cortex-M7).
   FLASH stands for the on-chip flash of a real part; on the QEMU board it is SSRAM at 0x0. */
MEMORY
{
  FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 1024K
  RAM   (rwx) : ORIGIN = 0x20000000, LENGTH = 256K
}

ENTRY(Reset_Handler)
_stack_size = 0x1000;            /* 4 KiB main stack (MSP) */

SECTIONS
{
  .isr_vector : {                /* must be first: the core reads SP and PC from here */
    KEEP(*(.isr_vector))
  } > FLASH

  .text : {
    *(.text .text.*)
    *(.rodata .rodata.*)
    . = ALIGN(4);
  } > FLASH

  /* Stack at the very start of RAM: an overflow runs off the RAM and faults
     instead of silently overwriting .data/.bss. An MPU guard region covers the lowest 256 bytes. */
  .stack (NOLOAD) : {
    . = ALIGN(8);
    _sstack = .;
    . += _stack_size;
    . = ALIGN(8);
    _estack = .;
  } > RAM

  .data : {                      /* lives in RAM (VMA), initial values stored in FLASH (LMA) */
    _sdata = .;
    *(.data .data.*)
    . = ALIGN(4);
    _edata = .;
  } > RAM AT > FLASH
  _sidata = LOADADDR(.data);

  .bss (NOLOAD) : {
    _sbss = .;
    *(.bss .bss.*)
    *(COMMON)
    . = ALIGN(4);
    _ebss = .;
  } > RAM

  .dma (NOLOAD) : {              /* DMA buffers: 32-byte aligned, one MPU region, non-cacheable */
    . = ALIGN(32);
    *(.dma .dma.*)
    . = ALIGN(32);
  } > RAM

  .noinit (NOLOAD) : {           /* survives a warm reset: crash record */
    *(.noinit .noinit.*)
  } > RAM

  _end = .;
  /DISCARD/ : { *(.ARM.exidx*) *(.comment) }
}
