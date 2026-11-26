package main

import (
	"bufio"
	"fmt"
	"os"
	"sort"
	"strconv"
	"strings"
)

func main() {
	f, err := os.Open(os.Args[1])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	defer f.Close()
	errors := map[string]int{}
	sc := bufio.NewScanner(f)
	for sc.Scan() {
		fields := strings.Fields(sc.Text()) // ts method path status latency
		if status, err := strconv.Atoi(fields[3]); err == nil && status >= 500 {
			errors[fields[2]]++
		}
	}
	paths := make([]string, 0, len(errors))
	for p := range errors {
		paths = append(paths, p)
	}
	sort.Slice(paths, func(i, j int) bool {
		if errors[paths[i]] != errors[paths[j]] {
			return errors[paths[i]] > errors[paths[j]]
		}
		return paths[i] < paths[j]
	})
	for _, p := range paths[:min(3, len(paths))] {
		fmt.Println(p, errors[p])
	}
}
