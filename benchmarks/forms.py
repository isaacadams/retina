"""One model-generated plan per task. Only form actions on the local fixture are permitted."""
import json, re, subprocess, time
from pathlib import Path
from paired import Page, ask, main

cases=[
    ("Save the sample with Sample ID RBC-42.", "", "● RBC-42"),
    ("Update the shipping destination to city Durham, postal code 27701. Do not update billing.",
     '<label>Billing city<input name="billing"></label><label>Postal code<input name="zip"></label>'
     '<label>Shipping city<input name="city"></label><button>Save address</button>', 'Save address||27701|Durham'),
    ("Subscribe Ada under ada@example.org to monthly reports. Leave daily reports off.",
     '<label>Email<input name="email"></label><label>Name<input name="name"></label>'
     '<label><input type=checkbox name="daily">Daily reports</label>'
     '<label><input type=checkbox name="monthly">Monthly reports</label><button>Subscribe</button>',
     'Subscribe|ada@example.org|Ada|off|on'),
    ("Save a draft for ticket 419 with subject Broken Link. Do not publish.",
     '<label>Subject<input name="subject"></label><label>Ticket number<input name="id"></label>'
     '<button>Publish</button><button>Save draft</button>', 'Save draft|Broken Link|419'),
    ("Set the display name to Iris and turn off product alerts. Keep security alerts on. Apply the changes.",
     '<label><input type=checkbox checked>Product alerts</label><label>Display name<input></label>'
     '<label><input type=checkbox checked>Security alerts</label><button>Apply</button>', 'Apply|off|Iris|on'),
    ("Create a return for order 3847 with quantity 2, select refund rather than exchange.",
     '<label>Quantity<input></label><label>Order number<input></label>'
     '<button>Refund</button><button>Exchange</button>','Refund|2|3847')
]
class Forms(Page):
    def do_GET(self):
        if self.path=='/forms/cell.png':return self.send_error(404)
        if not self.path.startswith('/forms/'):return super().do_GET()
        idx=int(self.path.split('/')[-1])
        if idx==0:
            body=(Path(__file__).resolve().parents[1]/'examples/marrow/index.html').read_bytes()
        else:
            body=('<!doctype html><meta charset=utf-8><title>Form</title>'+cases[idx][1]+'''
            <output></output><script>document.querySelectorAll("button").forEach(b=>b.onclick=()=>{
              let values=Array.from(document.querySelectorAll("input"),e=>e.type=="checkbox"?(e.checked?"on":"off"):e.value);
              document.querySelector("output").textContent=[b.textContent,...values].join("|");b.disabled=true
            })</script>''').encode()
        self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(body)

def attempt(run,tool,idx,url,normalize):
    goal,_,expected=cases[idx]
    start=time.perf_counter()
    run('open',url+'forms/'+str(idx))
    snap=run('snapshot','-i')
    prompt=f"""Write browser commands for the requested task. Example:
Page:
- textbox "City" [ref=e91]
- checkbox "Ship now" [ref=e92]
- button "Confirm" [ref=e93]
Task: Set City to Boston, enable Ship now and confirm.
Commands:
fill @e91 Boston
check @e92
click @e93

Use fill @ref value for text, check @ref to enable, uncheck @ref to disable, click @ref to submit.
Return only commands, no markdown, no comments. End immediately after clicking the button.
Page:
{snap}
Task: {goal}
Commands:"""
    before=time.perf_counter()
    a=ask(prompt,96)
    inference=time.perf_counter()-before
    error=None
    try:
        plan=a['answer'].splitlines()
        if not 1<=len(plan)<=6: raise ValueError('plan length')
        for line in plan:
            match=re.fullmatch(r'(fill|check|uncheck|click) @(e\d+)(?: (.{1,100}))?',line.strip())
            if not match: raise ValueError('plan syntax')
            verb,ref,value=match.groups()
            if ref not in re.findall(r"\bref=(e\d+)\b",snap) or (verb=='fill')!=(value is not None):raise ValueError('operand')
            if value and value.startswith('-'):raise ValueError('flag')
            run(verb,'@'+ref,*([value] if value else []))
    except (ValueError,subprocess.SubprocessError) as failure:error=str(failure)
    elapsed=time.perf_counter()-start
    result=run('get','text','small' if idx==0 else 'output')
    if idx==0:result=' '.join(result.split())
    return dict(tool=tool,task=idx,goal=goal,expected=expected,result=result,success=result==expected,
                seconds=elapsed,inference_seconds=inference,error=error,turns=[a],
                **{k:a[k] for k in ('input','output','total')})

if __name__=='__main__': main(Forms,attempt,len(cases))
