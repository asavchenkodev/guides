// Steady allocation with a fixed live heap; run under different GOGC values to see the
// memory-versus-CPU trade-off of a tracing collector.
package main

import (
	"fmt"
	"os"
	"runtime"
	"runtime/debug"
	"time"
)

type session struct {
	id   int
	data [96]byte
	next *session
}

var live []*session
var sink []byte

func main() {
	live = make([]*session, 500_000) // ~64 MB of long-lived objects
	for i := range live {
		live[i] = &session{id: i}
	}
	start := time.Now()
	for i := 0; i < 4_000_000; i++ { // ~4 GB of short-lived garbage
		sink = make([]byte, 1024)
		sink[0] = byte(i)
	}
	elapsed := time.Since(start)
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	var st debug.GCStats
	debug.ReadGCStats(&st)
	var maxPause time.Duration
	for _, p := range st.Pause {
		if p > maxPause {
			maxPause = p
		}
	}
	fmt.Fprintf(os.Stdout, "GOGC=%-4s gcs=%-4d time=%.2fs gc_cpu=%.1f%% heap_peak_sys=%dMB max_pause=%.0fus total_pause=%.1fms\n",
		os.Getenv("GOGC"), m.NumGC, elapsed.Seconds(), 100*m.GCCPUFraction, m.HeapSys>>20,
		float64(maxPause.Microseconds()), float64(st.PauseTotal.Microseconds())/1000)
}
