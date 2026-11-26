// Start N goroutines that all block on one channel; report time and memory.
package main

import (
	"fmt"
	"os"
	"strconv"
	"sync"
	"time"
)

func main() {
	n, _ := strconv.Atoi(os.Args[1])
	gate := make(chan struct{})
	var started, done sync.WaitGroup
	t0 := time.Now()
	for i := 0; i < n; i++ {
		started.Add(1)
		done.Add(1)
		go func() { started.Done(); <-gate; done.Done() }()
	}
	started.Wait()
	fmt.Printf("go: %d goroutines started in %.0f ms\n", n, float64(time.Since(t0).Microseconds())/1000)
	close(gate)
	done.Wait()
}
