// bench.cpp — C++ v3: 实际 RSS 内存测量 + 多次运行求均值
// 编译: g++ -O2 -o bench_cpp bench.cpp
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <algorithm>
#include <chrono>
#include <random>
#include <sys/resource.h>
#include <unistd.h>

static const int RUNS = 5;

static double now_ms() {
    auto t = std::chrono::high_resolution_clock::now();
    return std::chrono::duration<double, std::milli>(t.time_since_epoch()).count();
}

static long get_rss_kb() {
    FILE* f = fopen("/proc/self/statm", "r");
    if (!f) return 0;
    long size, resident;
    fscanf(f, "%ld %ld", &size, &resident);
    fclose(f);
    return resident * sysconf(_SC_PAGESIZE) / 1024;
}

static std::vector<double> gen_array(int n) {
    std::mt19937 rng(42);
    std::uniform_real_distribution<double> dist(1.0, 1001.0);
    std::vector<double> a(n);
    for (int i = 0; i < n; i++) a[i] = dist(rng);
    return a;
}

static void bench_array_op_once(int n, char op, double* out_time, long* out_mem) {
    long rss0 = get_rss_kb();
    auto a = gen_array(n); auto b = gen_array(n);
    std::vector<double> c(n);
    long rss1 = get_rss_kb();
    double t0 = now_ms();
    for (int i = 0; i < n; i++) {
        switch (op) {
            case '+': c[i] = a[i] + b[i]; break;
            case '-': c[i] = a[i] - b[i]; break;
            case '*': c[i] = a[i] * b[i]; break;
            case '/': c[i] = a[i] / b[i]; break;
        }
    }
    double elapsed = now_ms() - t0;
    volatile double sum = 0; for (auto v : c) sum += v;
    *out_time = elapsed;
    *out_mem = rss1 - rss0; if (*out_mem < 0) *out_mem = 0;
}

static void bubble_sort(double* a, int n) {
    for(int i=0;i<n-1;i++) for(int j=0;j<n-i-1;j++) if(a[j]>a[j+1]) std::swap(a[j],a[j+1]);
}
static void quick_sort(double* a, int lo, int hi) {
    if(lo>=hi) return; double pivot=a[hi]; int i=lo-1;
    for(int j=lo;j<hi;j++) if(a[j]<pivot) std::swap(a[++i],a[j]);
    std::swap(a[i+1],a[hi]); quick_sort(a,lo,i); quick_sort(a,i+2,hi);
}
static void merge_sort(double* a, int lo, int hi, double* tmp) {
    if(hi-lo<=1) return; int mid=(lo+hi)/2; merge_sort(a,lo,mid,tmp); merge_sort(a,mid,hi,tmp);
    int i=lo,j=mid,k=lo;
    while(i<mid&&j<hi) tmp[k++]=(a[i]<=a[j])?a[i++]:a[j++];
    while(i<mid) tmp[k++]=a[i++]; while(j<hi) tmp[k++]=a[j++];
    memcpy(a+lo,tmp+lo,(hi-lo)*sizeof(double));
}
static void bench_sort_once(int n, const char* algo, double* out_time, long* out_mem) {
    long rss0 = get_rss_kb();
    auto a = gen_array(n); std::vector<double> tmp(n);
    long rss1 = get_rss_kb();
    double t0 = now_ms();
    if(strcmp(algo,"bubble")==0) bubble_sort(a.data(),n);
    else if(strcmp(algo,"quick")==0) quick_sort(a.data(),0,n-1);
    else if(strcmp(algo,"merge")==0) merge_sort(a.data(),0,n,tmp.data());
    else if(strcmp(algo,"std")==0) std::sort(a.begin(),a.end());
    double elapsed = now_ms() - t0;
    volatile double check = a[n/2];
    *out_time = elapsed;
    *out_mem = rss1 - rss0; if (*out_mem < 0) *out_mem = 0;
}

int main() {
    int sizes[] = {1000, 10000, 100000};
    const char* op_names[] = {"add","sub","mul","div"};
    const char* sorts[] = {"bubble","quick","merge","std"};
    struct rusage ru; getrusage(RUSAGE_SELF, &ru);

    printf("{\"language\":\"C++\",\"results\":[");
    bool first = true;
    for (int s : sizes) {
        for (int oi=0;oi<4;oi++) {
            char op = op_names[oi][0]=='a'?'+':op_names[oi][0]=='s'?'-':op_names[oi][0]=='m'?'*':'/';
            double total_t=0; long max_mem=0;
            for(int r=0;r<RUNS;r++){double t;long m;bench_array_op_once(s,op,&t,&m);total_t+=t;if(m>max_mem)max_mem=m;}
            if(!first)printf(",");first=false;
            printf("{\"category\":\"array_op\",\"test\":\"%s\",\"size\":%d,\"time_ms\":%.4f,\"mem_kb\":%ld,\"runs\":%d}",op_names[oi],s,total_t/RUNS,max_mem,RUNS);
        }
        for (int si=0;si<4;si++) {
            if(strcmp(sorts[si],"bubble")==0&&s>10000)continue;
            double total_t=0; long max_mem=0;
            for(int r=0;r<RUNS;r++){double t;long m;bench_sort_once(s,sorts[si],&t,&m);total_t+=t;if(m>max_mem)max_mem=m;}
            if(!first)printf(",");first=false;
            printf("{\"category\":\"sort\",\"test\":\"%s\",\"size\":%d,\"time_ms\":%.4f,\"mem_kb\":%ld,\"runs\":%d}",sorts[si],s,total_t/RUNS,max_mem,RUNS);
        }
    }
    printf("],\"meta\":{\"runs\":%d,\"base_mem_kb\":%ld}}", RUNS, ru.ru_maxrss);
    return 0;
}
