#!/bin/sh
# Requires a visible disposable Chromium tab. ffprobe is optional test tooling.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -f "$tmp/first.webm" "$tmp/second.webm" "$tmp/rejected.mp4"; rmdir "$tmp"' EXIT
./retina open about:blank
./retina eval 'document.body.innerHTML="<button>Start</button>"'
if ./retina record start "$tmp/rejected.mp4"; then exit 1; fi
test ! -e "$tmp/rejected.mp4"
if ./retina record start "$tmp/first.webm" --fps 61; then exit 1; fi
./retina record start "$tmp/first.webm" --fps 12 --cursor
sleep 0.2
./retina eval 'document.body.style.background="red"'
sleep 0.25
./retina record restart "$tmp/second.webm"
./retina eval 'document.body.style.background="navy"'
sleep 0.2
./retina record stop
if ./retina record stop; then exit 1; fi
if ./retina record start "$tmp/first.webm"; then exit 1; fi
python3 - "$tmp/first.webm" "$tmp/second.webm" <<'PY'
from pathlib import Path
import sys, shutil, subprocess, json, base64

for path in map(Path, sys.argv[1:]):
    data = path.read_bytes()
    assert data[:4] == bytes.fromhex("1a45dfa3")
    assert b"webm" in data and b"V_VP8" in data
    assert data.count(bytes.fromhex("1f43b675")) >= 2
    assert path.stat().st_mode & 0o077 == 0
    # Exercise the same Chromium video decoder a viewer would use.
    expression = """(async()=>{const v=document.createElement('video');
        v.muted=true;v.src='data:video/webm;base64,""" + base64.b64encode(data).decode() + """';
        await v.play();const info=[v.videoWidth,v.videoHeight,v.duration];v.pause();return info})()"""
    width, height, duration = json.loads(subprocess.check_output(
        ["./retina", "eval", "--stdin"], input=expression, text=True, timeout=12))
    assert width > 0 and height > 0 and duration > 0.1
    if shutil.which("ffprobe"):
        result = subprocess.check_output([
            "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format",
            "-of", "json", path,
        ])
        doc = json.loads(result)
        assert "webm" in doc["format"]["format_name"]
        assert float(doc["format"]["duration"]) > 0.1
        assert len(doc["streams"]) == 1
        stream = doc["streams"][0]
        assert stream["codec_name"] == "vp8" and int(stream["nb_read_frames"]) >= 2
PY
echo "Native WebM recording checks passed"
