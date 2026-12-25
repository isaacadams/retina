"""Exercise an isolated, Retina-managed browser. No user data or external sites."""
from pathlib import Path
from browser_exit import browser_directory, closing_browser
import json,subprocess,os,threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
exe=Path(__file__).resolve().parents[1]/'retina'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(exe.parent/'tests')))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with browser_directory() as root:
    env=dict(os.environ,RETINA_HOME=root)
    for k in ('RETINA_PORT','RETINA_SESSION'):env.pop(k,None)
    def run(*args):
        p=subprocess.run([exe,*args],env=env,text=True,capture_output=True,timeout=30)
        assert not p.returncode,(args,p.stdout,p.stderr)
        return p.stdout.strip()
    try:
        run(*(['--args','--no-sandbox'] if os.getenv('TEST_NO_SANDBOX') else []),'open',url)
        assert run('get','title')=='Retina test'
        run('open',url+'capture.html')
        run('back')
        assert run('get','url')==url
        run('forward')
        assert run('get','url')==url+'capture.html'
        run('pushstate','/cart')
        assert run('get','url')==url+'cart'
        run('tab','new',url)
        tab_list = run('tab', 'list')
        assert len(tab_list.splitlines()) == 2, tab_list
        run('tab','close')
        assert run('get','url')==url+'cart'
        run('eval',"console.log('hello from the page')")
        assert "hello from the page" in run('console')
        assert 'capture.html' in run('network','requests')
        run("eval", "fetch('/capture.html?marker=private').then(r=>r.status)")
        assert "marker=private" not in run("network", "requests")
        run("eval", "console.log('marker'+String.fromCharCode(27)+'[2J')")
        out = run("console")
        assert "marker" in out and "\x1b" not in out
        run('profiler','start')
        run('get','url')
        out=Path(root)/'cpu.json'
        run('profiler','stop',out)
        assert json.loads(out.read_text())['nodes']
        run('trace','start')
        run('eval',"performance.mark('retina-test')")
        run('trace','stop',out)
        assert 'retina-test' in out.read_text()
        print('Navigation, tabs, network, console and profiling passed')
    finally:
        with closing_browser(root):
            run('close')
        server.shutdown()
