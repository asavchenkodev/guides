#!/usr/bin/env python3
"""Compile CUDA kernels without a GPU (NVRTC from the nvidia-cuda-nvrtc-cu12 wheel) and report what ptxas did.

Usage: python3 nvrtc_build.py kernels.cu [sm_87] [out_dir]
Writes <out>/kernels.<arch>.cubin, .ptx and .ptxas.txt (register / shared memory / spill report per kernel),
and, if nvdisasm is found, .sass.txt. Needs: pip install nvidia-cuda-nvrtc-cu12 nvidia-cuda-runtime-cu12
nvidia-cuda-cccl-cu12 (headers) and optionally nvidia-cuda-nvdisasm.
"""
import ctypes, glob, os, subprocess, sys
from pathlib import Path

import nvidia
NV = Path(list(nvidia.__path__)[0])


def lib():
    for p in glob.glob(str(NV / 'cuda_nvrtc' / 'lib' / 'libnvrtc.so*')):
        if 'builtins' not in p:
            return ctypes.CDLL(p)
    raise SystemExit('libnvrtc not found')


def check(r, nv, prog=None):
    if r != 0:
        log = ''
        if prog is not None:
            n = ctypes.c_size_t(); nv.nvrtcGetProgramLogSize(prog, ctypes.byref(n))
            b = ctypes.create_string_buffer(n.value); nv.nvrtcGetProgramLog(prog, b); log = b.value.decode()
        raise SystemExit(f'nvrtc error {r}\n{log}')


def build(src_path, arch='sm_87', out=None):
    src_path = Path(src_path)
    out = Path(out or src_path.parent / 'build'); out.mkdir(exist_ok=True)
    nv = lib()
    prog = ctypes.c_void_p()
    check(nv.nvrtcCreateProgram(ctypes.byref(prog), src_path.read_bytes(), src_path.name.encode(), 0, None, None), nv)
    inc = [NV / 'cuda_runtime' / 'include', NV / 'cuda_cccl' / 'include', NV / 'cuda_nvrtc' / 'include', NV / 'cuda_nvcc' / 'include']
    opts = [f'--gpu-architecture={arch}', '-std=c++17', '--ptxas-options=-v', '-default-device', '-lineinfo'] + \
           [f'-I{p}' for p in inc if p.exists()]
    arr = (ctypes.c_char_p * len(opts))(*[o.encode() for o in opts])
    r = nv.nvrtcCompileProgram(prog, len(opts), arr)
    n = ctypes.c_size_t(); nv.nvrtcGetProgramLogSize(prog, ctypes.byref(n))
    b = ctypes.create_string_buffer(n.value); nv.nvrtcGetProgramLog(prog, b)
    log = b.value.decode()
    check(r, nv, prog)
    stem = out / f'{src_path.stem}.{arch}'
    (Path(f'{stem}.ptxas.txt')).write_text(log)
    n = ctypes.c_size_t(); nv.nvrtcGetCUBINSize(prog, ctypes.byref(n))
    b = ctypes.create_string_buffer(n.value); nv.nvrtcGetCUBIN(prog, b)
    cub = Path(f'{stem}.cubin'); cub.write_bytes(b.raw)
    n = ctypes.c_size_t(); nv.nvrtcGetPTXSize(prog, ctypes.byref(n))
    if n.value:
        b = ctypes.create_string_buffer(n.value)
        if nv.nvrtcGetPTX(prog, b) == 0:
            Path(f'{stem}.ptx').write_bytes(b.value)
    dis = glob.glob(str(NV / '*' / 'bin' / 'nvdisasm'))
    if dis:
        s = subprocess.run([dis[0], '-c', '-g', str(cub)], capture_output=True, text=True)
        Path(f'{stem}.sass.txt').write_text(s.stdout + s.stderr)
    print(log)
    return log


if __name__ == '__main__':
    build(sys.argv[1], *(sys.argv[2:3] or ['sm_87']), *(sys.argv[3:4]))
