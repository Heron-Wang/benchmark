// bench.rs — Rust v3: 实际 RSS 内存测量 + 多次运行求均值
// 编译: rustc -O -o bench_rust bench.rs
use std::time::Instant;
use std::fs;

const RUNS: usize = 5;

fn now_ms(start: Instant) -> f64 {
    start.elapsed().as_secs_f64() * 1000.0
}

fn get_rss_kb() -> i64 {
    // 读取 /proc/self/statm 获取实际 RSS
    let statm = fs::read_to_string("/proc/self/statm").unwrap_or_default();
    let parts: Vec<&str> = statm.split_whitespace().collect();
    if parts.len() >= 2 {
        let resident: i64 = parts[1].parse().unwrap_or(0);
        let page_size = 4i64; // Linux 默认 4KB per page
        return resident * page_size;
    }
    0
}

fn gen_array(n: usize) -> Vec<f64> {
    let mut state: u64 = 42;
    let mut a = Vec::with_capacity(n);
    for _ in 0..n {
        state ^= state << 13; state ^= state >> 7; state ^= state << 17;
        a.push((state % 1000000) as f64 / 1000.0 + 1.0);
    }
    a
}

fn bench_array_op_once(n: usize, op: char) -> (f64, i64) {
    let rss0 = get_rss_kb();
    let a = gen_array(n); let b = gen_array(n);
    let mut c = vec![0.0f64; n];
    let rss1 = get_rss_kb();

    let start = Instant::now();
    for i in 0..n {
        match op {
            '+' => c[i] = a[i] + b[i],
            '-' => c[i] = a[i] - b[i],
            '*' => c[i] = a[i] * b[i],
            '/' => c[i] = a[i] / b[i],
            _ => {}
        }
    }
    let elapsed = now_ms(start);
    let _sum: f64 = c.iter().sum();

    let mem = (rss1 - rss0).max(0);
    (elapsed, mem)
}

fn bubble_sort(a: &mut [f64]) {
    let n=a.len(); for i in 0..n-1 { for j in 0..n-i-1 { if a[j]>a[j+1] { a.swap(j,j+1); } } }
}
fn quick_sort(a: &mut [f64]) {
    if a.len()<=1 { return; }
    let pivot=a[a.len()-1]; let mut i=0;
    for j in 0..a.len()-1 { if a[j]<pivot { a.swap(i,j); i+=1; } }
    a.swap(i,a.len()-1); quick_sort(&mut a[..i]); quick_sort(&mut a[i+1..]);
}
fn merge_sort(a: &mut [f64]) {
    let n=a.len(); if n<=1 { return; }
    let mid=n/2; merge_sort(&mut a[..mid]); merge_sort(&mut a[mid..]);
    let mut merged=Vec::with_capacity(n); let (mut i,mut j)=(0,mid);
    while i<mid&&j<n { if a[i]<=a[j] { merged.push(a[i]); i+=1; } else { merged.push(a[j]); j+=1; } }
    while i<mid { merged.push(a[i]); i+=1; } while j<n { merged.push(a[j]); j+=1; }
    a.copy_from_slice(&merged);
}
fn std_sort(a: &mut [f64]) {
    a.sort_by(|x, y| x.partial_cmp(y).unwrap_or(std::cmp::Ordering::Equal));
}

fn bench_sort_once(n: usize, algo: &str) -> (f64, i64) {
    let rss0 = get_rss_kb();
    let mut a = gen_array(n);
    let rss1 = get_rss_kb();

    let start = Instant::now();
    match algo {
        "bubble" => bubble_sort(&mut a),
        "quick" => quick_sort(&mut a),
        "merge" => merge_sort(&mut a),
        "std" => std_sort(&mut a),
        _ => {}
    }
    let elapsed = now_ms(start);

    let mem = (rss1 - rss0).max(0);
    (elapsed, mem)
}

fn main() {
    let sizes = [1000, 10000, 100000];
    let op_names = ["add","sub","mul","div"];
    let sorts = ["bubble","quick","merge","std"];
    let base_mem = get_rss_kb();

    print!("{{\"language\":\"Rust\",\"results\":[");
    let mut first = true;
    for &s in &sizes {
        for &name in &op_names {
            let op = match name { "add"=>'+',"sub"=>'-',"mul"=>'*',"div"=>'/',_=>'+' };
            let mut total_t=0.0; let mut max_mem=0i64;
            for _ in 0..RUNS { let (t,m)=bench_array_op_once(s,op); total_t+=t; if m>max_mem{max_mem=m;} }
            if !first { print!(","); }
            print!("{{\"category\":\"array_op\",\"test\":\"{}\",\"size\":{},\"time_ms\":{:.4},\"mem_kb\":{},\"runs\":{}}}", name, s, total_t/RUNS as f64, max_mem, RUNS);
            first = false;
        }
        for &algo in &sorts {
            if algo=="bubble"&&s>10000 { continue; }
            let mut total_t=0.0; let mut max_mem=0i64;
            for _ in 0..RUNS { let (t,m)=bench_sort_once(s,algo); total_t+=t; if m>max_mem{max_mem=m;} }
            if !first { print!(","); }
            print!("{{\"category\":\"sort\",\"test\":\"{}\",\"size\":{},\"time_ms\":{:.4},\"mem_kb\":{},\"runs\":{}}}", algo, s, total_t/RUNS as f64, max_mem, RUNS);
            first = false;
        }
    }
    println!("],\"meta\":{{\"runs\":{},\"base_mem_kb\":{}}}}}", RUNS, base_mem);
}
