"""Run with python3 checkout.py /path/to/retina /path/to/agent-browser.
Uses paired.py's isolated Chromium runners and local llama.cpp endpoint.
"""
import json, random, re, time
from pathlib import Path
from paired import Page, main, ask

class Shop(Page):
    def do_GET(self):
        if self.path == '/0':
            return super().do_GET()
        if self.path == '/cart':
            body = (Path(__file__).resolve().parents[1]/'examples/checkout/index.html').read_bytes()
        elif self.path.startswith('/case/'):
            offers, _ = case(int(self.path.split('/')[-1]))
            body = ('<!doctype html><title>Pick</title><main>'+''.join(
                f'<button onclick="document.title={i}">{name}</button>' for i,name in enumerate(offers))+'</main>').encode()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(body)

def case(i):
    rng=random.Random(91+i)
    values=rng.sample(range(5,40),4)
    expired=i%4
    best=max((j for j in range(4) if j!=expired),key=values.__getitem__)
    offers=[f"Save {v}% "+("expired" if j==expired else "active") for j,v in enumerate(values)]
    return offers,best

def test(run,url,mode,i):
    start=time.perf_counter()
    model=None
    if mode=='choose':
        run('open',url+f'case/{i}')
        snapshot=run('snapshot','-i')
        prompt='Select the largest active discount. Ignore expired offers. Return just the button reference, e.g. @e2.\n'+snapshot
        model=ask(prompt)
        ref=model['answer']
        if ref in {"@"+r for r in re.findall(r"ref=(e[0-9]+)",snapshot)}:
            run('click',ref)
        result=run('get','title')
        expected=str(case(i)[1])
    else:
        run('open',url+'cart')
        if mode=='labels':
            run('find','label','Code','fill','SAVE20')
            run('find','text','Apply','click')
        else:
            snapshot=run('snapshot','-i')
            for label,cmd in [('Code',['fill','SAVE20']),('Apply',['click'])]:
                ref=re.search(r'"'+label+r'".*?ref=(e\d+)',snapshot)[1]
                run(cmd[0],'@'+ref,*cmd[1:])
        result=run('get','text','strong')
        expected='$80'
    return dict(seconds=time.perf_counter()-start,success=result==expected,result=result,expected=expected,model=model)

def bench(runners,url):
    for mode,count in [('labels',20),('refs',20),('choose',12)]:
        for run in runners.values():
            test(run,url,mode,125)
        for i in range(count):
            for position,tool in enumerate(list(runners)[::1 if i%2==0 else -1]):
                print(json.dumps(dict(mode=mode,trial=i,order=position,tool=tool,
                    **test(runners[tool],url,mode,i))),flush=True)

if __name__=='__main__':
    main(page=Shop,benchmark=bench)
