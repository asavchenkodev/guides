"""GIL vs free-threaded vs processes for CPU-bound work; threads for I/O; asyncio concurrency and a blocking call.
Run: python3.14 gil_async.py ; python3.14t gil_async.py   (numbers quoted in chapters 7-8)"""
import sys, time, threading, asyncio
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

def cpu(n=3_000_000):
    s = 0
    for i in range(n):
        s += i * i
    return s

def io(_=None):
    time.sleep(0.2)

def timed(fn):
    t = time.perf_counter(); fn(); return time.perf_counter() - t

def main_all():
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print(f"python {sys.version.split()[0]} gil={gil}")
    t1 = timed(lambda: cpu())
    print(f"cpu 1 task serial      {t1:.2f} s")
    t4s = timed(lambda: [cpu() for _ in range(4)])
    print(f"cpu 4 tasks serial     {t4s:.2f} s")
    with ThreadPoolExecutor(4) as ex:
        t4t = timed(lambda: list(ex.map(cpu, [3_000_000] * 4)))
    print(f"cpu 4 tasks 4 threads  {t4t:.2f} s  speedup {t4s/t4t:.2f}x")
    if gil:
        with ProcessPoolExecutor(4) as ex:
            list(ex.map(cpu, [10] * 4))   # warm the pool
            t4p = timed(lambda: list(ex.map(cpu, [3_000_000] * 4)))
        print(f"cpu 4 tasks 4 procs    {t4p:.2f} s  speedup {t4s/t4p:.2f}x")
        with ThreadPoolExecutor(20) as ex:
            tio = timed(lambda: list(ex.map(io, range(20))))
        print(f"io 20 x 0.2 s sleeps, 20 threads {tio:.2f} s")

        async def main():
            async def req(i):
                await asyncio.sleep(0.2); return i
            t = time.perf_counter()
            await asyncio.gather(*(req(i) for i in range(1000)))
            print(f"asyncio 1000 x 0.2 s awaits   {time.perf_counter()-t:.2f} s")

            async def bad(i):
                time.sleep(0.2); return i            # blocking call inside a coroutine
            t = time.perf_counter()
            await asyncio.gather(*(bad(i) for i in range(5)))
            print(f"asyncio 5 x blocking sleep    {time.perf_counter()-t:.2f} s")
            t = time.perf_counter()
            await asyncio.gather(*(asyncio.to_thread(io) for i in range(5)))
            print(f"asyncio 5 x to_thread(sleep)  {time.perf_counter()-t:.2f} s")
            # cost of a coroutine switch
            async def nop(): pass
            t = time.perf_counter(); N = 100_000
            for _ in range(N): await nop()
            t_await = (time.perf_counter() - t) / N
            print(f"await of a trivial coroutine  {t_await*1e9:.0f} ns")
            t = time.perf_counter(); N = 20_000
            for _ in range(N): await asyncio.sleep(0)
            print(f"one event-loop round trip (sleep(0)) {(time.perf_counter()-t)/N*1e6:.1f} us")
        asyncio.run(main())
        t = time.perf_counter(); th = [threading.Thread(target=lambda: None) for _ in range(1000)]
        [x.start() for x in th]; [x.join() for x in th]
        print(f"thread start+join {(time.perf_counter()-t)/1000*1e6:.0f} us each")

if __name__ == "__main__":
    main_all()
