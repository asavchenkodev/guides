# Disassemble codegen.c for Cortex-M7 and Cortex-M0+ at -O2. Run: sh codegen.sh > codegen_output.txt
HERE=$(cd "$(dirname "$0")" && pwd); OUT=/tmp/mcu-build/codegen; mkdir -p $OUT
for cpu in cortex-m7 cortex-m0plus; do
  arm-none-eabi-gcc -mcpu=$cpu -mthumb -O2 -c "$HERE/codegen.c" -o $OUT/$cpu.o
  echo "######## $cpu"
  arm-none-eabi-objdump -d --no-show-raw-insn $OUT/$cpu.o | sed -n '/^Disassembly/,$p' | grep -v '^$' | sed 's/^ *//'
done
