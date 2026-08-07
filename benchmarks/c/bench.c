/* bench.c — C v3: 实际 RSS 内存测量 + 多次运行求均值
 * 编译: gcc -O2 -o bench_c bench.c -lm
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include <sys/resource.h>
#include <unistd.h>

#define RUNS 5

static double now_ms() {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

/* 读取当前进程实际 RSS (KB) */
static long get_rss_kb() {
    FILE* f = fopen("/proc/self/statm", "r");
    if (!f) return 0;
    long size, resident;
    fscanf(f, "%ld %ld", &size, &resident);
    fclose(f);
    return resident * sysconf(_SC_PAGESIZE) / 1024;
}

static double* gen_array(int n) {
    double* a = (double*)malloc(n * sizeof(double));
    srand(42);
    for (int i = 0; i < n; i++)
        a[i] = (double)rand() / RAND_MAX * 1000.0 + 1.0;
    return a;
}

/* 数组运算 — 返回 (时间ms, 内存KB) */
static void bench_array_op_once(int n, char op, double* out_time, long* out_mem) {
    long rss0 = get_rss_kb();
    double* a = gen_array(n);
    double* b = gen_array(n);
    double* c = (double*)malloc(n * sizeof(double));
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
    volatile double sum = 0;
    for (int i = 0; i < n; i++) sum += c[i];

    *out_time = elapsed;
    *out_mem = rss1 - rss0;  /* 增量内存 */
    if (*out_mem < 0) *out_mem = 0;

    free(a); free(b); free(c);
}

static void bubble_sort(double* a, int n) {
    for (int i=0;i<n-1;i++) for (int j=0;j<n-i-1;j++) if (a[j]>a[j+1]) {double t=a[j];a[j]=a[j+1];a[j+1]=t;}
}
static void quick_sort(double* a, int lo, int hi) {
    if (lo>=hi) return;
    double pivot=a[hi]; int i=lo-1;
    for (int j=lo;j<hi;j++) if (a[j]<pivot) {i++; double t=a[i];a[i]=a[j];a[j]=t;}
    double t=a[i+1];a[i+1]=a[hi];a[hi]=t;
    quick_sort(a,lo,i); quick_sort(a,i+2,hi);
}
static void merge_sort(double* a, int lo, int hi, double* tmp) {
    if (hi-lo<=1) return;
    int mid=(lo+hi)/2; merge_sort(a,lo,mid,tmp); merge_sort(a,mid,hi,tmp);
    int i=lo,j=mid,k=lo;
    while(i<mid&&j<hi) tmp[k++]=(a[i]<=a[j])?a[i++]:a[j++];
    while(i<mid) tmp[k++]=a[i++];
    while(j<hi) tmp[k++]=a[j++];
    memcpy(a+lo,tmp+lo,(hi-lo)*sizeof(double));
}
static int cmp_double(const void* a, const void* b) {
    double da = *(const double*)a, db = *(const double*)b;
    return (da > db) - (da < db);
}

static void bench_sort_once(int n, const char* algo, double* out_time, long* out_mem) {
    long rss0 = get_rss_kb();
    double* a = gen_array(n);
    double* tmp = (double*)malloc(n * sizeof(double));
    long rss1 = get_rss_kb();

    double t0 = now_ms();
    if (strcmp(algo,"bubble")==0) bubble_sort(a, n);
    else if (strcmp(algo,"quick")==0) quick_sort(a, 0, n-1);
    else if (strcmp(algo,"merge")==0) merge_sort(a, 0, n, tmp);
    else if (strcmp(algo,"std")==0) qsort(a, n, sizeof(double), cmp_double);
    double elapsed = now_ms() - t0;
    volatile double check = a[n/2];

    *out_time = elapsed;
    *out_mem = rss1 - rss0;
    if (*out_mem < 0) *out_mem = 0;

    free(a); free(tmp);
}

int main() {
    int sizes[] = {1000, 10000, 100000};
    const char* op_names[] = {"add","sub","mul","div"};
    const char* sorts[] = {"bubble","quick","merge","std"};
    struct rusage ru; getrusage(RUSAGE_SELF, &ru);

    printf("{\"language\":\"C\",\"results\":[");
    int first = 1;
    for (int si = 0; si < 3; si++) {
        int n = sizes[si];
        for (int oi = 0; oi < 4; oi++) {
            char op = op_names[oi][0]=='a'?'+':op_names[oi][0]=='s'?'-':op_names[oi][0]=='m'?'*':'/';
            double total_t = 0; long max_mem = 0;
            for (int r = 0; r < RUNS; r++) {
                double t; long m;
                bench_array_op_once(n, op, &t, &m);
                total_t += t; if (m > max_mem) max_mem = m;
            }
            if (!first) printf(",");
            printf("{\"category\":\"array_op\",\"test\":\"%s\",\"size\":%d,\"time_ms\":%.4f,\"mem_kb\":%ld,\"runs\":%d}",
                   op_names[oi], n, total_t/RUNS, max_mem, RUNS);
            first = 0;
        }
        for (int si2 = 0; si2 < 4; si2++) {
            if (strcmp(sorts[si2], "bubble") == 0 && n > 10000) continue;
            double total_t = 0; long max_mem = 0;
            for (int r = 0; r < RUNS; r++) {
                double t; long m;
                bench_sort_once(n, sorts[si2], &t, &m);
                total_t += t; if (m > max_mem) max_mem = m;
            }
            if (!first) printf(",");
            printf("{\"category\":\"sort\",\"test\":\"%s\",\"size\":%d,\"time_ms\":%.4f,\"mem_kb\":%ld,\"runs\":%d}",
                   sorts[si2], n, total_t/RUNS, max_mem, RUNS);
            first = 0;
        }
    }
    printf("],\"meta\":{\"runs\":%d,\"base_mem_kb\":%ld}}", RUNS, ru.ru_maxrss);
    return 0;
}
