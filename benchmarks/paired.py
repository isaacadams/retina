"""Paired browser agent tasks. Only the harness needs Python."""
import itertools
import argparse, json, os, random, re, subprocess, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Two decisions. Control positions and scoring keys stay independent of the tool.
tasks = [
 ("Buy the cheapest laptop with at least 16 GB of RAM and have it delivered tomorrow.",
  ["Iris 8GB $399","Pine 32GB $899","Ash 16GB $699","Oak 16GB $749"], ["Standard (5 days)","Next day","Local pickup"], (2,1)),
 ("Reserve the latest departure before 17:00, then take an aisle seat.",
  ["16:55","17:30","15:40","17:00"],["12A window","14B middle","11C aisle"],(0,2)),
 ("Pick the invoice for Acme with the largest unpaid balance and email a reminder.",
  ["Acme $98 due","Bolt $630 due","Acme $440 paid","Acme $275 due"], ["Remind via email","Mark paid","Void invoice"],(3,0)),
 ("Find the ticket for a login failure in production and assign it to Taylor.",
  ["Login issue / staging","Auth failure / production","Billing / production","Logout / development"],["Jordan","Alex","Taylor"],(1,2)),
 ("Choose the smallest storage plan that fits 80 GB and renew every year.",
  ["20 GB","50 GB","100 GB","1 TB"],["Annual","Monthly","One time"],(2,0)),
 ("Schedule the first available meeting after noon, then request a video call.",
  ["11:45 AM","12:15 PM","1:00 PM","3:30 PM"], ["In person","Video conference","Phone"],(1,1)),
 ("Select the branch with a failed test suite and rerun only its failures.",
  ["release: 4 failed","docs: passed","main: pending","dev: passed"], ["Run all","Skip failed","Retry failed tests"],(0,2)),
 ("Choose the least expensive refundable room and include breakfast only.",
  ["Suite $220 refundable","Single $79 final sale","Double $100 nonrefundable","Twin $120 refundable"],["Breakfast","Full board","No meals"],(3,0)),
]
class Page(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        if not self.path[1:].isdigit(): return self.send_error(404)
        _,one,two,_=tasks[int(self.path[1:])]
        html="""<!doctype html><meta charset=utf-8><title>Start</title><main></main>
        <script>let steps=%s, chosen=[];
        function show(){let m=document.querySelector('main');m.replaceChildren();
          for(const [i,label] of (steps[chosen.length]||[]).entries()){
            let b=document.createElement('button');b.textContent=label;
            b.onclick=()=>{chosen.push(i);document.title=chosen.join('-');show()};m.append(b)}}
        show()</script>"""%json.dumps([one,two])
        self.send_response(200); self.send_header('Content-Type','text/html')
        self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(html.encode())

def ask(prompt,limit=16):
    data=dict(messages=[dict(role='user',content=prompt)],seed=451,temperature=0,
              max_tokens=limit,cache_prompt=False)
    req=urllib.request.Request('http://127.0.0.1:18755/v1/chat/completions',
        data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=120) as response: out=json.load(response)
    usage=out['usage']
    assert not usage.get('prompt_tokens_details',{}).get('cached_tokens',0)
    return dict(prompt=prompt,answer=out['choices'][0]['message']['content'].strip(),
                model=out['model'],server=out['system_fingerprint'],input=usage['prompt_tokens'],
                output=usage['completion_tokens'],total=usage['total_tokens'])

def trial(run,tool,idx,url,normalize):
    goal,_,_,expected=tasks[idx]
    turns=[]; error=None; elapsed_model=0
    start=time.perf_counter()
    try:
        run('open',url+str(idx))
        for step in (1,2):
            snap=run('snapshot','-i')
            refs=re.findall(r'\[ref=(e[0-9]+)\]',snap)
            lookup={f'e{i+1}':ref for i,ref in enumerate(refs)} if normalize else {ref:ref for ref in refs}
            if normalize:
                reverse={v:k for k,v in lookup.items()}
                snap=re.sub(r'\[ref=(e[0-9]+)\]',lambda m:'[ref='+reverse[m[1]]+']',snap)
            prompt=f'Goal: {goal}\nStep {step} of 2. Choose the best button for this step.\n{snap}\nReply only with @ followed by its displayed ref (letter e and digits).'
            t=time.perf_counter()
            answer=ask(prompt)
            elapsed_model+=time.perf_counter()-t
            turns.append(answer)
            ref=re.fullmatch(r'@?(e[0-9]+)',answer['answer'])
            if not ref: raise ValueError('invalid ref')
            if ref[1] not in lookup: raise ValueError('unknown ref')
            answer['resolved']=lookup[ref[1]]
            run('click','@'+lookup[ref[1]])
    except (ValueError,subprocess.SubprocessError) as e: error=str(e)
    elapsed=time.perf_counter()-start
    result=run('get','title')
    return dict(task=idx,tool=tool,success=result=='-'.join(map(str,expected)),result=result,
        error=error,seconds=elapsed,inference_seconds=elapsed_model,turns=turns,
        **{k:sum(x[k] for x in turns) for k in ('input','output','total')})

def main(page=Page,attempt=trial,count=8,benchmark=None):
    ap=argparse.ArgumentParser()
    ap.add_argument('retina');ap.add_argument('reference');ap.add_argument('--no-sandbox',action='store_true')
    ap.add_argument('--baseline')
    ap.add_argument('--normalize',action='store_true')
    ap.add_argument('--test',action='store_true')
    args=ap.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',0),page)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    with tempfile.TemporaryDirectory() as root:
        runners={}; browsers=[]
        def setup(tool,exe):
            work=Path(root)/tool;work.mkdir()
            env=dict(os.environ,HOME=str(work),RETINA_HOME=str(work/'rt'),AGENT_BROWSER_SOCKET_DIR=str(work/'s'))
            for k in ('RETINA_SESSION','RETINA_PORT'):env.pop(k,None)
            p=subprocess.Popen(['chromium','--remote-debugging-port=0','--headless',
               '--disable-background-networking','--user-data-dir='+str(work/'profile'),
               *(['--no-sandbox'] if args.no_sandbox else []),'about:blank'],
               env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            browsers.append(p)
            f=work/'profile/DevToolsActivePort'
            for _ in range(600):
                if p.poll() is not None:
                    raise RuntimeError(f"{tool} fixture browser exited during startup")
                lines=f.read_text().splitlines() if f.exists() else []
                if len(lines)>=2 and lines[0].isdigit():
                    port=lines[0]
                    break
                time.sleep(.05)
            else:
                raise TimeoutError(f"{tool} fixture did not publish a CDP port")
            def run(*cmd):
                return subprocess.check_output([exe,'--cdp',port,*cmd],env=env,timeout=35,text=True).strip()
            runners[tool]=run
            run('open',url+'0');run('snapshot','-i');run('click','@e1');run('get','title')
        try:
            setup('Retina',args.retina);setup('agent-browser',args.reference)
            if args.baseline: setup('Previous',args.baseline)
            if benchmark is not None: return benchmark(runners, url)
            ask('Reply only with @e1.')
            permutations=list(itertools.permutations(runners))
            orders=(permutations*count)[:count]
            if len(runners)==3 and count==8:
                orders[-1]=permutations[3]
            random.Random(91).shuffle(orders)
            for i,order in enumerate(orders):
                for tool in order:
                    print(json.dumps(attempt(runners[tool],tool,i,url,args.normalize)),flush=True)
                if args.test:break
        finally:
            for run in runners.values():
                try:run('close')
                except subprocess.SubprocessError:pass
            for p in browsers:
                if p.poll() is None:p.terminate()
                p.wait(timeout=10)
if __name__=='__main__': main()
