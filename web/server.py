#!/usr/bin/env python3
"""
Benchmark Web 服务 — 编程语言性能测评平台
监听 0.0.0.0:8083，通过 Cloudflare Tunnel 暴露到 bench.heronwang.cn

功能:
  - 展示测评结果（图表对比）
  - 支持重新运行测评
  - 支持查看历史结果
  - 可扩展新的语言和测试项
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
import json
import os
import sys
import subprocess
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import run_benchmark, LANGUAGES, RESULTS_DIR

PORT = int(os.environ.get("PORT", 8083))
BENCHMARK_RUNNING = False
BENCHMARK_STATUS = {"running": False, "progress": "", "done": False, "error": None}


def render_page():
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>⚡ Lang Bench · 编程语言性能测评</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
:root{--cyan:#00f5d4;--blue:#00bbf9;--purple:#9b5de5;--pink:#f15bb5;--yellow:#fee440;--green:#00ff88;--orange:#ff9f1c;--red:#ee5253;--bg1:#0a0a1a;--bg2:#111229;--bg3:#1a1a3e;--text:#c8d3e0;--muted:#666;--card:rgba(255,255,255,0.04);--border:rgba(255,255,255,0.08)}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:linear-gradient(135deg,var(--bg1) 0%,var(--bg2) 50%,var(--bg3) 100%);color:var(--text);min-height:100vh}

/* nav */
nav{position:sticky;top:0;z-index:100;backdrop-filter:blur(12px);background:rgba(10,10,26,0.85);border-bottom:1px solid var(--border);padding:0.8rem 1.5rem}
nav .inner{max-width:1100px;margin:0 auto;display:flex;align-items:center;justify-content:space-between}
nav .logo{font-size:1.2rem;font-weight:bold;background:linear-gradient(90deg,var(--cyan),var(--blue),var(--purple));-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
nav .right{display:flex;align-items:center;gap:1rem}
nav .meta{color:var(--muted);font-size:0.78rem}
.btn{padding:0.5rem 1.2rem;font-size:0.85rem;cursor:pointer;border:1px solid rgba(0,245,212,0.3);border-radius:8px;background:rgba(0,245,212,0.1);color:var(--cyan);font-family:inherit;transition:all .2s}
.btn:hover{background:rgba(0,245,212,0.2)}
.btn:disabled{opacity:0.4;cursor:not-allowed}
.btn.run{background:linear-gradient(90deg,var(--cyan),var(--blue));color:var(--bg1);font-weight:bold;border:none}
.btn.run:hover{transform:scale(1.02)}

/* container */
.container{max-width:1100px;margin:0 auto;padding:1.5rem 1rem 4rem}

/* lang badges */
.lang-badges{display:flex;gap:0.5rem;flex-wrap:wrap;margin-bottom:1rem}
.lang-badge{padding:0.3rem 0.8rem;border-radius:6px;font-size:0.78rem;font-weight:bold;font-family:monospace}
.lang-badge.C{background:rgba(0,245,212,0.15);color:var(--cyan);border:1px solid rgba(0,245,212,0.3)}
.lang-badge.C\\+\\+{background:rgba(0,187,249,0.15);color:var(--blue);border:1px solid rgba(0,187,249,0.3)}
.lang-badge.Rust{background:rgba(255,159,28,0.15);color:var(--orange);border:1px solid rgba(255,159,28,0.3)}
.lang-badge.Go{background:rgba(0,255,136,0.15);color:var(--green);border:1px solid rgba(0,255,136,0.3)}
.lang-badge.Python{background:rgba(155,93,229,0.15);color:var(--purple);border:1px solid rgba(155,93,229,0.3)}

/* section */
.section{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:1.5rem;margin-bottom:1.5rem}
.section h2{font-size:1.1rem;color:var(--cyan);margin-bottom:1rem;display:flex;align-items:center;gap:0.5rem}
.section h2 .icon{font-size:1.3rem}

/* category tabs */
.cat-tabs{display:flex;gap:0.5rem;margin-bottom:1rem;flex-wrap:wrap}
.cat-tab{padding:0.4rem 1rem;border-radius:20px;font-size:0.82rem;cursor:pointer;background:var(--card);border:1px solid var(--border);color:var(--muted);transition:all .2s}
.cat-tab.active{background:rgba(0,245,212,0.15);border-color:rgba(0,245,212,0.4);color:var(--cyan)}
.cat-tab:hover{color:var(--text)}

/* chart */
.chart-wrap{overflow-x:auto}
.bar-chart{display:flex;flex-direction:column;gap:0.5rem}
.bar-row{display:flex;align-items:center;gap:0.5rem}
.bar-label{width:60px;font-size:0.8rem;font-family:monospace;text-align:right;flex-shrink:0}
.bar-track{flex:1;height:28px;background:rgba(0,0,0,0.2);border-radius:6px;overflow:hidden;position:relative}
.bar-fill{height:100%;border-radius:6px;transition:width .5s ease;display:flex;align-items:center;padding-left:0.5rem;font-size:0.75rem;font-family:monospace;color:rgba(0,0,0,0.8);font-weight:bold;white-space:nowrap}
.bar-value{font-size:0.78rem;font-family:monospace;color:var(--text);min-width:70px;flex-shrink:0}

/* table */
table{width:100%;border-collapse:collapse;font-size:0.82rem}
th,td{padding:0.5rem 0.7rem;text-align:right;border-bottom:1px solid var(--border)}
th{color:var(--muted);font-weight:normal;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.5px}
th:first-child,td:first-child{text-align:left}
tr:hover{background:rgba(255,255,255,0.02)}
td.win{color:var(--green);font-weight:bold}
.lang-cell{font-family:monospace;font-weight:bold}

/* size tabs */
.size-tabs{display:flex;gap:0.4rem;margin-bottom:1rem}
.size-tab{padding:0.3rem 0.8rem;border-radius:6px;font-size:0.78rem;cursor:pointer;background:var(--card);border:1px solid var(--border);color:var(--muted)}
.size-tab.active{background:rgba(0,187,249,0.15);border-color:rgba(0,187,249,0.4);color:var(--blue)}

/* status */
.status-box{padding:0.8rem 1rem;border-radius:8px;font-size:0.85rem;margin-bottom:1rem;display:none}
.status-box.show{display:block}
.status-box.running{background:rgba(0,187,249,0.1);border:1px solid rgba(0,187,249,0.3);color:var(--blue)}
.status-box.done{background:rgba(0,255,136,0.1);border:1px solid rgba(0,255,136,0.3);color:var(--green)}
.status-box.error{background:rgba(238,82,82,0.1);border:1px solid rgba(238,82,82,0.3);color:var(--red)}
.spinner{display:inline-block;width:14px;height:14px;border:2px solid rgba(0,187,249,0.2);border-top-color:var(--blue);border-radius:50%;animation:spin .6s linear infinite;vertical-align:middle;margin-right:0.3rem}
@keyframes spin{to{transform:rotate(360deg)}}

footer{text-align:center;padding:2rem;color:var(--muted);font-size:0.8rem;border-top:1px solid var(--border);margin-top:2rem}
.back-link{text-align:center;margin-bottom:1rem}
.back-link a{color:var(--blue);font-size:0.82rem;text-decoration:none}
</style>
</head>
<body>
<nav>
<div class="inner">
<span class="logo">⚡ Lang Bench</span>
<div class="right">
<span class="meta" id="lastRun">加载中...</span>
<button class="btn run" id="runBtn" onclick="runBenchmark()">▶ 重新测评</button>
</div>
</div>
</nav>

<div class="container">
<div class="back-link"><a href="https://heronwang.cn">← 返回主页</a></div>

<div class="status-box" id="statusBox"></div>

<div class="section">
<h2><span class="icon">📊</span> 测评语言</h2>
<div class="lang-badges">
<span class="lang-badge C">C</span>
<span class="lang-badge C++">C++</span>
<span class="lang-badge Rust">Rust</span>
<span class="lang-badge Go">Go</span>
<span class="lang-badge Python">Python</span>
</div>
<p style="color:var(--muted);font-size:0.85rem">对比不同编程语言在数组运算和排序算法上的性能表现，数据规模 1K / 10K / 100K。所有程序使用相同算法实现，编译优化级别 -O2。</p>
</div>

<div class="section">
<h2><span class="icon">🔢</span> 数组运算性能</h2>
<div class="cat-tabs">
<div class="cat-tab active" onclick="switchCat('array_op','add',this)">加法 add</div>
<div class="cat-tab" onclick="switchCat('array_op','sub',this)">减法 sub</div>
<div class="cat-tab" onclick="switchCat('array_op','mul',this)">乘法 mul</div>
<div class="cat-tab" onclick="switchCat('array_op','div',this)">除法 div</div>
</div>
<div class="size-tabs">
<div class="size-tab active" onclick="switchSize(1000,this)">1K</div>
<div class="size-tab" onclick="switchSize(10000,this)">10K</div>
<div class="size-tab" onclick="switchSize(100000,this)">100K</div>
</div>
<div id="arrayChart"></div>
</div>

<div class="section">
<h2><span class="icon">🔄</span> 排序算法性能</h2>
<div class="cat-tabs">
<div class="cat-tab active" onclick="switchCat('sort','quick',this)">快速排序</div>
<div class="cat-tab" onclick="switchCat('sort','merge',this)">归并排序</div>
<div class="cat-tab" onclick="switchCat('sort','bubble',this)">冒泡排序</div>
<div class="cat-tab" onclick="switchCat('sort','std',this)">标准库排序</div>
</div>
<div class="size-tabs">
<div class="size-tab active" onclick="switchSize(1000,this)">1K</div>
<div class="size-tab" onclick="switchSize(10000,this)">10K</div>
<div class="size-tab" onclick="switchSize(100000,this)">100K</div>
</div>
<div id="sortChart"></div>
</div>

<div class="section">
<h2><span class="icon">💾</span> 内存占用对比</h2>
<div class="size-tabs">
<div class="size-tab active" onclick="switchMemSize(1000,this)">1K</div>
<div class="size-tab" onclick="switchMemSize(10000,this)">10K</div>
<div class="size-tab" onclick="switchMemSize(100000,this)">100K</div>
</div>
<div id="memChart"></div>
<div style="margin-top:1.5rem">
<h3 style="font-size:0.9rem;color:var(--cyan);margin-bottom:0.6rem">🏠 基础内存 (Runtime)</h3>
<div id="baseMemChart"></div>
<p style="margin-top:0.8rem;color:var(--muted);font-size:0.78rem">📝 基础内存 = 程序启动时空载占用的物理内存，反映语言运行时本身的内存开销。测试内存 = 数据数组占用的额外内存。</p>
</div>
</div>

<div class="section">
<h2><span class="icon">📋</span> 完整数据表 <span style="font-size:0.75rem;color:var(--muted);font-weight:normal">（每项运行 <span id="runsInfo">5</span> 次取均值）</span></h2>
<div id="fullTable"></div>
</div>

</div>

<footer>⚡ Lang Bench · Powered by Python 3 · Cloudflare Tunnel · heronwang.cn</footer>

<script>
const COLORS={C:'#00f5d4','C++':'#00bbf9',Rust:'#ff9f1c',Go:'#00ff88',Python:'#9b5de5'};
let allData=null;
let currentCat='array_op',currentTest='add',currentSize=1000,currentMemSize=1000;

// ── 加载数据 ─────────────────────────────
async function loadData(){
  const r=await fetch('/api/results');
  allData=await r.json();
  if(allData&&allData.data){
    $('lastRun').textContent='最后测评: '+(allData.timestamp||'').substring(0,16).replace('T',' ');
    // 显示运行次数
    let runs='';
    for(const [lang,ld] of Object.entries(allData.data)){
      if(ld.meta&&ld.meta.runs&&!runs)runs=ld.meta.runs;
    }
    if(runs)$('runsInfo').textContent=runs;
    renderChart('arrayChart','array_op','add',1000);
    renderChart('sortChart','sort','quick',1000);
    renderMemChart(1000);
    renderBaseMemChart();
    renderTable();
  }
}

function $(id){return document.getElementById(id)}

// ── 渲染柱状图 ───────────────────────────
function renderChart(containerId,cat,test,size){
  const container=$(containerId);
  if(!container)return;
  const rows=[];
  for(const [lang,langData] of Object.entries(allData.data)){
    const r=langData.results.find(x=>x.category===cat&&x.test===test&&x.size===size);
    if(r)rows.push({lang,time:r.time_ms||r.time});
  }
  if(!rows.length){container.innerHTML='<p style="color:var(--muted)">无数据（该规模下可能未测试）</p>';return}
  rows.sort((a,b)=>a.time-b.time);
  const maxTime=Math.max(...rows.map(r=>r.time));
  const fastest=Math.min(...rows.map(r=>r.time));

  let html='<div class="bar-chart">';
  for(const r of rows){
    const pct=Math.max(r.time/maxTime*100,3);
    const isWin=r.time===fastest;
    const color=COLORS[r.lang]||'#888';
    html+=`<div class="bar-row">
      <div class="bar-label" style="color:${color}">${r.lang}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${color}">${isWin?'🏆 ':''}</div></div>
      <div class="bar-value">${r.time.toFixed(3)} ms${isWin?' ✨':''}</div>
    </div>`;
  }
  html+='</div>';
  container.innerHTML=html;
}

// ── 渲染内存占用图表 ─────────────────────
function renderMemChart(size){
  const container=$('memChart');if(!container)return;
  const rows=[];
  for(const [lang,langData] of Object.entries(allData.data)){
    // 取该语言在该 size 下的最大 mem_kb (忽略 0 值)
    let maxMem=0;
    for(const r of langData.results){
      if(r.size===size&&r.mem_kb&&r.mem_kb>0&&r.mem_kb>maxMem)maxMem=r.mem_kb;
    }
    if(maxMem>0)rows.push({lang,mem:maxMem});
  }
  if(!rows.length){container.innerHTML='<p style="color:var(--muted)">无数据</p>';return}
  rows.sort((a,b)=>a.mem-b.mem);
  const maxMem=Math.max(...rows.map(r=>r.mem));
  const minMem=Math.min(...rows.map(r=>r.mem));

  let html='<div class="bar-chart">';
  for(const r of rows){
    const pct=Math.max(r.mem/maxMem*100,3);
    const isWin=r.mem===minMem;
    const color=COLORS[r.lang]||'#888';
    html+=`<div class="bar-row">
      <div class="bar-label" style="color:${color}">${r.lang}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${color}">${isWin?'🏆 ':''}</div></div>
      <div class="bar-value">${r.mem} KB${isWin?' ✨':''}</div>
    </div>`;
  }
  html+='</div>';
  container.innerHTML=html;
}

// ── 渲染基础内存图表 ─────────────────────
function renderBaseMemChart(){
  const container=$('baseMemChart');if(!container)return;
  const rows=[];
  for(const [lang,langData] of Object.entries(allData.data)){
    const m=langData.meta&&langData.meta.base_mem_kb;
    if(m&&m>0)rows.push({lang,mem:m});
  }
  if(!rows.length){container.innerHTML='<p style="color:var(--muted)">无数据</p>';return}
  rows.sort((a,b)=>a.mem-b.mem);
  const maxMem=Math.max(...rows.map(r=>r.mem));
  const minMem=Math.min(...rows.map(r=>r.mem));

  let html='<div class="bar-chart">';
  for(const r of rows){
    const pct=Math.max(r.mem/maxMem*100,3);
    const isWin=r.mem===minMem;
    const color=COLORS[r.lang]||'#888';
    const memStr=r.mem>=1024?(r.mem/1024).toFixed(1)+' MB':r.mem+' KB';
    html+=`<div class="bar-row">
      <div class="bar-label" style="color:${color}">${r.lang}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${color}">${isWin?'🏆 ':''}</div></div>
      <div class="bar-value">${memStr}${isWin?' ✨':''}</div>
    </div>`;
  }
  html+='</div>';
  container.innerHTML=html;
}
function renderTable(){
  const container=$('fullTable');
  const langs=Object.keys(allData.data);
  const tests=new Set();
  for(const langData of Object.values(allData.data)){
    for(const r of langData.results){tests.add(r.category+'|'+r.test+'|'+r.size)}
  }
  const sortedTests=[...tests].sort();

  let html='<table><thead><tr><th>测试项</th><th>规模</th>';
  for(const lang of langs){html+=`<th>${lang}</th>`}
  html+='<th>内存</th></tr></thead><tbody>';
  for(const t of sortedTests){
    const parts=t.split('|');
    const cat=parts[0],test=parts[1],size=parseInt(parts[2]);
    const row=[];
    let fastest=Infinity,fastestLang='';
    for(const lang of langs){
      const r=allData.data[lang].results.find(x=>x.category===cat&&x.test===test&&x.size===parseInt(size));
      if(r){row.push({lang,time:r.time_ms||r.time});if((r.time_ms||r.time)<fastest){fastest=(r.time_ms||r.time);fastestLang=lang}}
    }
    html+=`<tr><td>${cat} / ${test}</td><td style="text-align:center">${size}</td>`;
    for(const lang of langs){
      const item=row.find(x=>x.lang===lang);
      if(item){
        const win=item.time===fastest;
        html+=`<td class="${win?'win':''}">${item.time.toFixed(3)}</td>`;
      }else{html+='<td style="color:var(--muted)">—</td>'}
    }
    // 内存列 — 显示所有语言的内存范围 (最小～最大)
    let mems=[];
    for(const lang of langs){
      const r=allData.data[lang].results.find(x=>x.category===cat&&x.test===test&&x.size===size);
      if(r&&r.mem_kb&&r.mem_kb>0)mems.push(r.mem_kb);
    }
    const memStr=mems.length?Math.min(...mems)+'～'+Math.max(...mems)+' KB':'—';
    html+=`<td style="color:var(--muted)">${memStr}</td>`;
    html+='</tr>';
  }
  html+='</tbody></table>';
  container.innerHTML=html;
}

// ── 交互 ────────────────────────────────
function switchCat(cat,test,el){
  currentCat=cat;currentTest=test;
  el.parentElement.querySelectorAll('.cat-tab').forEach(t=>t.classList.remove('active'));
  el.classList.add('active');
  const container=cat==='array_op'?'arrayChart':'sortChart';
  renderChart(container,cat,test,currentSize);
}
function switchSize(size,el){
  currentSize=size;
  el.parentElement.querySelectorAll('.size-tab').forEach(t=>t.classList.remove('active'));
  el.classList.add('active');
  renderChart('arrayChart',currentCat,currentTest,size);
  renderChart('sortChart',currentCat,currentTest,size);
}
function switchMemSize(size,el){
  currentMemSize=size;
  el.parentElement.querySelectorAll('.size-tab').forEach(t=>t.classList.remove('active'));
  el.classList.add('active');
  renderMemChart(size);
}

// ── 运行测评 ─────────────────────────────
async function runBenchmark(){
  const btn=$('runBtn');
  const box=$('statusBox');
  btn.disabled=true;
  box.className='status-box running show';
  box.innerHTML='<span class="spinner"></span>正在运行测评，预计需要 1-2 分钟...';
  try{
    // 发起测评
    const r=await fetch('/api/run',{method:'POST'});
    const d=await r.json();
    if(d.status==='busy'){
      box.innerHTML='<span class="spinner"></span>已有测评正在运行，等待完成...';
    }else if(d.status!=='started'){
      box.className='status-box error show';
      box.innerHTML='❌ '+(d.error||d.message||'启动失败');
      btn.disabled=false;
      return;
    }
    // 轮询状态直到完成
    const poll=async()=>{
      try{
        const sr=await fetch('/api/status');
        const sd=await sr.json();
        if(sd.done){
          box.className='status-box done show';
          box.innerHTML='✅ 测评完成！共 '+sd.results+' 项测试数据已更新。';
          allData=sd.data;
          $('lastRun').textContent='最后测评: '+(sd.timestamp||'').substring(0,16).replace('T',' ');
          // 重新加载运行次数
          let runs='';
          for(const [lang,ld] of Object.entries(allData.data)){
            if(ld.meta&&ld.meta.runs&&!runs)runs=ld.meta.runs;
          }
          if(runs)$('runsInfo').textContent=runs;
          renderChart('arrayChart',currentCat,currentTest,currentSize);
          renderChart('sortChart',currentCat,currentTest,currentSize);
          renderMemChart(currentMemSize);
          renderBaseMemChart();
          renderTable();
          btn.disabled=false;
          setTimeout(()=>box.classList.remove('show'),5000);
        }else if(sd.error){
          box.className='status-box error show';
          box.innerHTML='❌ '+sd.error;
          btn.disabled=false;
        }else{
          box.innerHTML='<span class="spinner"></span>正在运行测评... '+(sd.progress||'');
          setTimeout(poll,3000);
        }
      }catch(e){
        box.className='status-box error show';
        box.innerHTML='❌ 轮询失败: '+e.message;
        btn.disabled=false;
      }
    };
    setTimeout(poll,3000);
  }catch(e){
    box.className='status-box error show';
    box.innerHTML='❌ 网络错误: '+e.message;
    btn.disabled=false;
  }
}

loadData();
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):

    def _json(self, data, status=200, cache=None):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        if cache:
            self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def _html(self, html_str, cache=None):
        body = html_str.encode('utf-8')
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if cache:
            self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split('?')[0]

        if path in ('/', '/index.html'):
            self._html(render_page(), cache="public, max-age=300, s-maxage=600")
            return

        if path == '/api/results':
            latest = RESULTS_DIR / "latest.json"
            if latest.exists():
                with open(latest) as f:
                    data = json.load(f)
                self._json(data, cache="public, max-age=60, s-maxage=300")
            else:
                self._json({"error": "no results", "data": {}}, 404)
            return

        if path == '/api/languages':
            self._json({"languages": list(LANGUAGES.keys())}, cache="public, max-age=300, s-maxage=600")
            return

        if path == '/api/status':
            self._json(BENCHMARK_STATUS)
            return

        self._json({"error": "not found"}, 404)

    def do_POST(self):
        path = self.path.split('?')[0]

        if path == '/api/run':
            global BENCHMARK_RUNNING
            if BENCHMARK_RUNNING:
                self._json({"status": "busy", "error": "已有测评正在运行"})
                return

            # 在后台线程中运行测评
            def run_in_background():
                global BENCHMARK_RUNNING, BENCHMARK_STATUS
                BENCHMARK_RUNNING = True
                BENCHMARK_STATUS = {"running": True, "progress": "compiling", "done": False, "error": None}
                try:
                    # 设置 PATH 包含 cargo
                    os.environ["PATH"] = os.environ.get("PATH", "") + ":/home/heron/.cargo/bin"
                    result = run_benchmark()
                    total = sum(len(d["results"]) for d in result["data"].values())
                    BENCHMARK_STATUS = {"running": False, "progress": "done", "done": True, "error": None,
                                       "results": total, "data": result, "timestamp": result["timestamp"]}
                except Exception as e:
                    BENCHMARK_STATUS = {"running": False, "progress": "error", "done": False, "error": str(e)}
                finally:
                    BENCHMARK_RUNNING = False

            thread = threading.Thread(target=run_in_background, daemon=True)
            thread.start()

            self._json({"status": "started", "message": "测评已开始，预计 1-2 分钟"})
            return

        self._json({"error": "not found"}, 404)

    def log_message(self, fmt, *args):
        pass


if __name__ == '__main__':
    server = HTTPServer(('0.0.0.0', PORT), Handler)
    print(f"⚡ Benchmark 服务已启动: http://localhost:{PORT}")
    print(f"   外网: https://bench.heronwang.cn")
    print("-" * 50)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
        server.server_close()
