"""Run small, reproducible CPU inference benchmarks against a local Ollama server."""
import argparse
import json
import os
import platform
import re
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

MODELS = ('qwen3.5:0.8b', 'qwen3.5:2b', 'qwen3.5:4b', 'qwen3.5:9b')
TASKS = [
    ('arithmetic', 'Return only the integer answer: 17 * 23 + 9.', 'integer', 400),
    ('structured_json', 'Return only a JSON object with keys name and priority. The name is Atlas and the priority is 3.', 'json', {'name': 'Atlas', 'priority': 3}),
    ('logic', 'All red boxes are heavy. Box A is red. Is Box A heavy? Answer only yes or no.', 'exact', 'yes'),
    ('persian', 'این متن را در دو جمله فارسی خلاصه کن: پروژه آلفا سه روز عقب است. تیم برای رفع مشکل منتظر دسترسی به داده است. اولویت امروز دریافت دسترسی است.', 'manual', None),
    ('agent', 'Synthetic notes: Monday: ship prototype on Friday. Tuesday: API integration blocked by missing credentials. Wednesday: 2 hours available, marketing draft optional. Suggest one concrete next step and explain why in under 60 words. Do not invent facts.', 'manual', None),
]
BASE = 'http://127.0.0.1:11434'

def request(path, payload=None, timeout=180):
    req = urllib.request.Request(BASE + path, data=None if payload is None else json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
    return urllib.request.urlopen(req, timeout=timeout)

def score(text, kind, expected):
    value = text.strip()
    if kind == 'manual': return None
    if kind == 'integer': return bool(re.fullmatch(r'[+-]?\d+', value)) and int(value) == expected
    if kind == 'exact': return value.lower().rstrip('.') == expected
    if kind == 'json':
        try: return json.loads(value) == expected
        except (ValueError, TypeError): return False
    raise ValueError(kind)

def memory_mib():
    info = dict((line.split(':',1)[0], int(line.split()[1])) for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemTotal:', 'MemAvailable:')))
    return (info['MemTotal'] - info['MemAvailable']) / 1024

class MemorySampler:
    def __init__(self):
        self.peak = self.baseline = memory_mib()
        self.stop = threading.Event()
    def __enter__(self):
        def sample():
            while not self.stop.wait(.2): self.peak = max(self.peak, memory_mib())
        self.thread = threading.Thread(target=sample, daemon=True); self.thread.start(); return self
    def __exit__(self, *args):
        self.stop.set(); self.thread.join(); self.peak = max(self.peak, memory_mib())

def run_task(model, task, threads, think=False):
    name, prompt, kind, expected = task
    payload = {'model':model, 'prompt':prompt, 'stream':True, 'think':think, 'keep_alive':'5m', 'options':{'num_ctx':2048,'num_predict':512 if think else 128,'temperature':0,'seed':42,'num_thread':threads,'num_gpu':0}}
    if kind == 'json': payload['format'] = 'json'
    chunks=[]; first=None; first_activity=None; final={}; start=time.perf_counter()
    with MemorySampler() as mem:
        with request('/api/generate',payload) as res:
            for line in res:
                event=json.loads(line)
                if 'error' in event: raise RuntimeError(event['error'])
                if first_activity is None and (event.get('thinking') or event.get('response')): first_activity=time.perf_counter()-start
                if event.get('response'):
                    if first is None: first=time.perf_counter()-start
                    chunks.append(event['response'])
                if event.get('done'): final=event; break
    if not final: raise RuntimeError('No completion event')
    response=''.join(chunks); duration=final.get('eval_duration',0)/1e9
    return {'task':name,'prompt':prompt,'response':response,'passed':score(response,kind,expected),'wall_seconds':round(time.perf_counter()-start,3),'ttft_seconds':round(first,3) if first is not None else None,'first_activity_seconds':round(first_activity,3) if first_activity is not None else None,'output_tokens':final.get('eval_count',0),'tokens_per_second':round(final.get('eval_count',0)/duration,2) if duration else None,'load_seconds':round(final.get('load_duration',0)/1e9,3),'peak_system_memory_mib':round(mem.peak,1),'baseline_system_memory_mib':round(mem.baseline,1),'done_reason':final.get('done_reason')}

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--model',choices=MODELS,required=True); parser.add_argument('--out',default='results'); parser.add_argument('--think',action='store_true'); args=parser.parse_args()
    threads=min(os.cpu_count() or 2,4); start=time.perf_counter(); subprocess.run(['ollama','pull',args.model],check=True,timeout=600); pull=round(time.perf_counter()-start,2)
    with request('/api/version') as r: version=json.load(r)
    results=[]
    for task in TASKS:
        try: result=run_task(args.model,task,threads,args.think)
        except Exception as e: result={'task':task[0],'error':str(e)}
        results.append(result); print(task[0], 'complete' if 'error' not in result else 'failed',flush=True)
    with request('/api/tags') as r: tags=json.load(r)
    manifest=next((x for x in tags.get('models',[]) if x.get('name')==args.model or x.get('model')==args.model),{})
    report={'model':args.model,'digest':manifest.get('digest'),'model_bytes':manifest.get('size'),'ollama_version':version,'cpu_threads':threads,'platform':platform.platform(),'pull_seconds':pull,'settings':{'context':2048,'output_limit':512 if args.think else 128,'temperature':0,'think':args.think,'gpu':0},'tasks':results}
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True);name=args.model.replace(':','-')+('-thinking' if args.think else '');(out/(name+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    rows=['# '+args.model+' CPU benchmark'+(' (thinking)' if args.think else ' (non-thinking)'),'','| Task | TTFT (s) | Tokens/s | Wall (s) | Peak system RAM (MiB) | Check |','|---|---:|---:|---:|---:|---|']
    for x in results:
        check='Error' if 'error' in x else 'Manual review' if x['passed'] is None else 'Pass' if x['passed'] else 'Fail'
        rows.append('| '+ ' | '.join(str(v) for v in [x['task'],x.get('ttft_seconds','—'),x.get('tokens_per_second','—'),x.get('wall_seconds','—'),x.get('peak_system_memory_mib','—'),check])+' |')
    (out/(name+'.md')).write_text('\n'.join(rows)+'\n');print('\n'.join(rows))
    if any('error' in x for x in results): raise SystemExit(1)

if __name__=='__main__': main()
