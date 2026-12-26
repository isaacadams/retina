"""Wait for a local HTTP fixture rather than assuming a fixed startup time."""
import sys
import time
import urllib.request

url = f"http://127.0.0.1:{int(sys.argv[1])}/"
for attempt in range(100):
    try:
        with urllib.request.urlopen(url, timeout=1):
            break
    except OSError:
        time.sleep(.05)
else:
    raise SystemExit(f"fixture did not start on {url}")
