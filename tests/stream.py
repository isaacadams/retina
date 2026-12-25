"""Verify a real WebSocket upgrade and JPEG frame on a disposable tab."""
import base64,json,os,socket,subprocess,struct,urllib.request
from urllib.parse import urlsplit

def run(*args):
    return subprocess.check_output([os.environ.get('RETINA_TEST_BIN','./retina'),*args],text=True,timeout=10).strip()

link=run('stream','enable')
try:
    assert run('stream','status')==link
    with urllib.request.urlopen(link,timeout=3) as res:
        assert b'WebSocket' in res.read()
    parts=urlsplit(link)
    assert parts.hostname=='127.0.0.1'
    with socket.create_connection((parts.hostname,parts.port),timeout=5) as client:
        client.sendall((f'GET {parts.path} HTTP/1.1\r\nHost: {parts.netloc}\r\n'
                        'Connection: Upgrade\r\nUpgrade: websocket\r\n'
                        'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        with client.makefile('rb') as f:
            assert b'101' in f.readline()
            while (line:=f.readline())!=b'\r\n': assert line
            op,n=f.read(2)
            assert op==129
            if n==126: n=struct.unpack('!H',f.read(2))[0]
            elif n==127: n=struct.unpack('!Q',f.read(8))[0]
            event=json.loads(f.read(n))
            assert event['type']=='frame' and base64.b64decode(event['data']).startswith(b'\xff\xd8')
finally:
    run('stream','disable')
assert run('stream','status')=='disabled'
print('Read-only viewer, WebSocket frame and disable checks passed')
