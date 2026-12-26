"""Replay a validated model plan against both local storefront builds."""
import json
import re
import time
from pathlib import Path
from checkout import Shop, main

def controls(snapshot):
    return {name: '@'+ref for name, ref in re.findall(r'"([^"]+)" .*?ref=(e\d+)', snapshot)}

def save_plan(snapshot, answer):
    by_ref = {ref:name for name,ref in controls(snapshot).items()}
    actions = []
    for line in answer.strip().splitlines():
        match = re.fullmatch(r'(?:- )?(?:(fill|click) )?(@e\d+)( SAVE20)?', line.strip())
        if not match:
            raise ValueError(line)
        verb, ref, value = match.groups()
        actions.append([verb or ('fill' if value else 'click'), by_ref[ref], *(['SAVE20'] if value else [])])
    if actions != [['fill','Code','SAVE20'],['click','Apply']]:
        raise ValueError(actions)
    return dict(actions=actions, expected='$80')

def bind(snapshot, plan):
    refs = controls(snapshot)
    return [[verb,refs[name],*args] for verb,name,*args in plan['actions']]

class Builds(Shop):
    def do_GET(self):
        if self.path not in ('/bug.html','/fixed.html'):
            return super().do_GET()
        root = Path(__file__).with_name('repair')
        source = 'before.js' if self.path == '/bug.html' else 'pricing.js'
        body = (root/'index.html').read_bytes().replace(
            b'<script src="pricing.js"></script>',
            b'<script>'+ (root/source).read_bytes() + b'</script>')
        self.send_response(200)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(body)

def bench(runners, url):
    plan = json.loads(Path(__file__).with_name('discount.json').read_text())
    for i in range(-2,40):
        build = 'bug' if i%4 in (0,3) else 'fixed'
        for order,tool in enumerate(list(runners)[::1 if i%2==0 else -1]):
            run = runners[tool]
            start = time.perf_counter()
            run('open',url+build+'.html')
            for action in bind(run('snapshot','-i'),plan):
                run(*action)
            total = run('get','text','strong')
            passed = total == plan['expected']
            elapsed = time.perf_counter()-start
            if i>=0:
                print(json.dumps(dict(tool=tool,trial=i,order=order,build=build,total=total,
                    passed=passed,correct=passed==(build=='fixed'),ms=elapsed*1000)),flush=True)

if __name__=='__main__':
    main(page=Builds,benchmark=bench)
