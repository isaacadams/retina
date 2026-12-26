"""Record live Chromium and a command monitor on a dedicated 1920x1080 X display."""
import os,re,time,subprocess as sp,tkinter as tk,shlex,sys
port=os.getenv('PORT','9448')
url='http://127.0.0.1:8913/'
w=tk.Tk();w.overrideredirect(True);w.geometry('1920x1080+0+0')
bg='#100b12';ink='#fff5ed';mint='#7effce';red='#ff455d';muted='#c4afb8'
c=tk.Canvas(w,width=1920,height=1080,highlightthickness=0,bg=bg);c.pack()
w.update();w.lower();w.update()
from PIL import Image,ImageTk,ImageDraw,ImageFont
labels=[]
def label(y,s,size,col=ink,mono=True,x=74):
    face='/usr/share/fonts/truetype/dejavu/DejaVuSans'+('Mono' if mono else '-Bold')+'.ttf'
    font=ImageFont.truetype(face,size)
    img=Image.new('RGBA',(int(font.getlength(s))+14,2*size))
    ImageDraw.Draw(img).text((3,size),s,fill=col,font=font,anchor='lm')
    labels.append(ImageTk.PhotoImage(img))
    c.create_image(x,y,image=labels[-1],anchor='w')
def step(t):
    w.update()
    while time.monotonic()<zero+t:
        w.update();time.sleep(.008)
def run(*args):
    out=sp.check_output(['retina','--cdp',port,*args],text=True,timeout=5).strip()
    print(round(time.monotonic()-zero,3),shlex.join(args),out,flush=True)
    return out
def command(y,*args):
    label(y,'›',42,red);label(y,'retina '+' '.join(args),40,x=118)
    w.update()
    return run(*args)
zero=time.monotonic()
from plan import decide,edit,complete
from regression import save_plan,bind
from pathlib import Path
import json,socket,signal,difflib
def write(path,obj):
    Path(path).write_text(json.dumps(obj,indent=2)+'\n')
def pause(duration):
    step(time.monotonic()-zero+duration)
def mark(name):
    w.update()
    print('MARK',name,round(time.monotonic()-zero,3))
def heading(section,title,subtitle):
    c.delete('all')
    label(90,section,32,red)
    label(199,title,65,ink,False)
    label(288,subtitle,40,muted,False)
    c.create_line(76,352,944,352,fill='#834251',width=2)
    w.update()
def check(j):
    heading(*[('01   /   QWEN   +   RETINA','Reproduce the bug.','SAVE20 should take $20 off.'),
              ('03   /   QWEN   +   RETINA','Verify the fix.','Reload the same checkout.'),
              ('04   /   MODEL OFFLINE','Replay without AI.','Run the saved test again.')][j])
    mark('start'+str(j))
    run('open',url)
    pause(.35)
    snapshot=command(420,'snapshot','-i')
    for i,line in enumerate(snapshot.splitlines()):label(494+57*i,line,34,mint,x=118)
    if j<2:
        label(637,'Qwen is picking the controls…',36,muted,x=118)
        w.update()
        reply=decide(snapshot)
        write(['reproduce.json','verify.json'][j],reply)
        print(reply)
        field,button=reply['answer'].split()
        plan=save_plan(snapshot,f'fill {field} SAVE20\nclick {button}')
        c.create_rectangle(70,595,975,682,fill=bg,outline='')
        label(637,'Qwen selected  '+field+'  '+button,36,mint,x=118)
    else:
        plan=json.loads(Path('discount.json').read_text())
        label(637,'Loaded discount.json',36,mint,x=118)
    mark('selected'+str(j))
    pause(.82)
    a,b=bind(snapshot,plan)
    command(720,*a);pause(1.12)
    command(797,*b);pause(1.05)
    if j==0:
        message=run('get','text','p')
        assert '−$20' in message
    result=command(875,'get','text','strong')
    passed=result==plan['expected']
    c.create_rectangle(76,939,945,1026,fill=mint if passed else '#ff6377',outline='')
    label(982,('PASS' if passed else 'FAIL')+'   '+result+'   /   Expected '+plan['expected'],40,bg,True,104)
    mark('verdict'+str(j))
    pause(3)
    if j==1 and passed:write('discount.json',plan)
    return result,plan['expected']
def repair():
    actual,expected="$90","$80"
    assert actual!=expected
    file=Path('web/pricing.js')
    source=file.read_text()
    heading('02   /   QWEN   +   PRICING.JS','Find the bug.',actual+' charged. '+expected+' expected.')
    mark('review')
    lines=source.splitlines()
    for i,line in enumerate(lines):label(410+61*i,str(i+1)+'  '+line,36,ink,x=75)
    label(943,'Qwen is reading pricing.js…',36,muted)
    w.update()
    diagnosis=json.loads(Path('diagnosis.json').read_text())
    assert source in diagnosis['prompt']
    reply=complete(diagnosis)
    write('edit.json',reply)
    print(reply)
    statements=re.findall(r'return [^;\n]+;',diagnosis['answer']+'\n'+reply['answer'])
    identified=[i for i,line in enumerate(lines) if line.strip() in statements]
    assert identified,identified
    n=identified[-1]
    num=n+1
    code=next(v for v in statements if v not in source and re.fullmatch(r'return (?:price|savings|[0-9 +*/()-])+;',v))
    assert code!=lines[n].strip()
    old=lines[n].strip()
    code=code.strip()
    assert old.startswith('return ') and re.fullmatch(r'return (?:price|savings|[0-9 +*/()-])+;',code)
    assert '++' not in code and '--' not in code and '/*' not in code and '//' not in code
    lines[n]='  '+code
    changed='\n'.join(lines)+'\n'
    patch=''.join(difflib.unified_diff(source.splitlines(True),changed.splitlines(True),'a/pricing.js','b/pricing.js'))
    print(patch)
    Path('fix.diff').write_text(patch)
    file.write_text(changed)
    heading('02   /   QWEN   +   PRICING.JS','Fix the math.',f'Qwen edited line {num}.')
    label(451,'−  BEFORE',34,red)
    label(539,old,45,ink)
    label(699,'+  AFTER',34,mint)
    label(787,code,45,mint)
    label(955,'Saved pricing.js',36,muted)
    mark('edited')
    pause(4)
    actual,expected=check(1)
    assert actual==expected
    pid=int(os.environ['MODEL_PID'])
    assert Path(f'/proc/{pid}/comm').read_text().strip()=='llama-server'
    os.kill(pid,signal.SIGTERM)
    for _ in range(100):
        with socket.socket() as sock:
            if sock.connect_ex(('127.0.0.1',18755))!=0:break
        time.sleep(.1)
    else:raise RuntimeError('Model still running')
    mark('offline')
    actual,expected=check(2)
    assert actual==expected
rec=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','x11grab','-draw_mouse','0','-framerate','24','-video_size','1920x1080','-i',os.environ['DISPLAY'],'-c:v','libx264','-crf','11','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p','second.mp4'],stdin=sp.PIPE)
zero=time.monotonic()
pause(.7)
try:repair()
finally:rec.communicate(b'q')
