# Build and run every demo variant in QEMU. Run: sh build.sh   (the project folder is noexec; output goes to /tmp)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-/tmp/mcu-build}
mkdir -p "$OUT"
CFLAGS="-mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -O2 -g -ffreestanding -fno-builtin
        -fno-tree-loop-distribute-patterns -Wall -Wextra -fstack-usage -fcallgraph-info=su"
for d in 0 1 2 3 4 5 6; do
  mkdir -p "$OUT/d$d"
  for f in startup util app main; do
    (cd "$OUT/d$d" && arm-none-eabi-gcc $CFLAGS -DDEMO=$d -c "$HERE/$f.c" -o $f.o)
  done
  arm-none-eabi-gcc -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -nostdlib -T "$HERE/mcu.ld" \
    -Wl,-Map="$OUT/d$d/fw.map" -Wl,--gc-sections -o "$OUT/d$d/fw.elf" "$OUT/d$d"/*.o -lgcc
  echo "===== DEMO $d"
  timeout 10 qemu-system-arm -M mps2-an500 -nographic -semihosting -kernel "$OUT/d$d/fw.elf" \
    -serial mon:stdio 2>&1 || echo "(exit $?)"
done

# Map faulting PCs back to source lines
for d in 3 4 5; do arm-none-eabi-nm -n "$OUT/d$d/fw.elf" | grep -E ' (can_send|main|DmaDone_IRQHandler|fault_c)$'; done
