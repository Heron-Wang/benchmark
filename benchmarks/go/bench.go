// bench.go — Go v3: 实际 RSS 内存测量 + 多次运行求均值
// 编译: go build -o bench_go bench.go
package main

import (
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"runtime"
	"sort"
	"time"
)

const RUNS = 5

func nowMs() float64 {
	return float64(time.Now().UnixNano()) / 1e6
}

func getRssKB() int64 {
	// 读取 /proc/self/statm
	data, err := os.ReadFile("/proc/self/statm")
	if err != nil {
		return 0
	}
	var size, resident int64
	fmt.Sscanf(string(data), "%d %d", &size, &resident)
	return resident * 4 // 4KB per page
}

func genArray(n int) []float64 {
	rand.Seed(42)
	a := make([]float64, n)
	for i := 0; i < n; i++ { a[i] = rand.Float64()*1000 + 1 }
	return a
}

func benchArrayOpOnce(n int, op byte) (float64, int64) {
	rss0 := getRssKB()
	a := genArray(n); b := genArray(n)
	c := make([]float64, n)
	rss1 := getRssKB()

	t0 := nowMs()
	for i := 0; i < n; i++ {
		switch op {
		case '+': c[i] = a[i] + b[i]
		case '-': c[i] = a[i] - b[i]
		case '*': c[i] = a[i] * b[i]
		case '/': c[i] = a[i] / b[i]
		}
	}
	elapsed := nowMs() - t0
	var sum float64; for _, v := range c { sum += v }

	mem := rss1 - rss0; if mem < 0 { mem = 0 }
	return elapsed, mem
}

func bubbleSort(a []float64) {
	n:=len(a); for i:=0;i<n-1;i++ { for j:=0;j<n-i-1;j++ { if a[j]>a[j+1] { a[j],a[j+1]=a[j+1],a[j] } } }
}
func quickSort(a []float64) {
	if len(a)<=1 { return }
	pivot:=a[len(a)-1]; i:=0
	for j:=0;j<len(a)-1;j++ { if a[j]<pivot { a[i],a[j]=a[j],a[i]; i++ } }
	a[i],a[len(a)-1]=a[len(a)-1],a[i]; quickSort(a[:i]); quickSort(a[i+1:])
}
func mergeSort(a []float64) {
	n:=len(a); if n<=1 { return }
	mid:=n/2; mergeSort(a[:mid]); mergeSort(a[mid:])
	merged:=make([]float64,0,n); i,j:=0,mid
	for i<mid&&j<n { if a[i]<=a[j] { merged=append(merged,a[i]); i++ } else { merged=append(merged,a[j]); j++ } }
	for i<mid { merged=append(merged,a[i]); i++ }
	for j<n { merged=append(merged,a[j]); j++ }
	copy(a,merged)
}
func stdSort(a []float64) { sort.Float64s(a) }

func benchSortOnce(n int, algo string) (float64, int64) {
	rss0 := getRssKB()
	a := genArray(n)
	rss1 := getRssKB()

	t0 := nowMs()
	switch algo {
	case "bubble": bubbleSort(a)
	case "quick": quickSort(a)
	case "merge": mergeSort(a)
	case "std": stdSort(a)
	}
	elapsed := nowMs() - t0

	mem := rss1 - rss0; if mem < 0 { mem = 0 }
	return elapsed, mem
}

type Result struct {
	Category string  `json:"category"`
	Test     string  `json:"test"`
	Size     int     `json:"size"`
	TimeMs   float64 `json:"time_ms"`
	MemKB    int64   `json:"mem_kb"`
	Runs     int     `json:"runs"`
}

func main() {
	sizes := []int{1000, 10000, 100000}
	opNames := []string{"add","sub","mul","div"}
	sortsList := []string{"bubble","quick","merge","std"}
	baseMem := getRssKB()

	var results []Result
	for _, s := range sizes {
		for _, name := range opNames {
			op := byte('+')
			switch name { case "sub": op='-'; case "mul": op='*'; case "div": op='/' }
			var totalT float64; var maxMem int64
			for r:=0;r<RUNS;r++ { t,m:=benchArrayOpOnce(s,op); totalT+=t; if m>maxMem{maxMem=m} }
			results = append(results, Result{"array_op", name, s, totalT/float64(RUNS), maxMem, RUNS})
		}
		for _, algo := range sortsList {
			if algo=="bubble"&&s>10000 { continue }
			var totalT float64; var maxMem int64
			for r:=0;r<RUNS;r++ { t,m:=benchSortOnce(s,algo); totalT+=t; if m>maxMem{maxMem=m} }
			results = append(results, Result{"sort", algo, s, totalT/float64(RUNS), maxMem, RUNS})
		}
	}

	output := map[string]interface{}{
		"language": "Go",
		"results":  results,
		"meta":     map[string]interface{}{"runs": RUNS, "base_mem_kb": baseMem},
	}
	enc := json.NewEncoder(os.Stdout)
	enc.Encode(output)
	_ = fmt.Sprintf("")
	_ = runtime.MemStats{}
}
