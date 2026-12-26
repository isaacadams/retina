import subprocess,json
def run(*a):
    return subprocess.check_output(['retina','--cdp','9448',*a],text=True).strip()
rows=[]
for price,code,expect in [(150,'SAVE20',130),(65,'SAVE20',45),(100,'BAD',100),(150,'BAD',150)]:
    run('open','http://127.0.0.1:8913/?price='+str(price))
    run('find','label','Code','fill',code)
    run('find','text','Apply','click')
    actual=run('get','text','strong')
    assert actual=='$'+str(expect),actual
    rows.append(dict(price=price,code=code,expected=expect,actual=actual))
print(json.dumps(rows,indent=2))
