#!/bin/sh
# Run with a fresh managed session and an empty tab.
set -eu
cd "$(dirname "$0")/.."
r() { ./retina "$@"; }
r open about:blank >/dev/null
r eval --stdin <<'JS' >/dev/null
document.body.innerHTML='<div style="height:120px">Parent</div><iframe id="embed"></iframe>'
document.querySelector('iframe').srcdoc='<label>City<input></label><button onclick="document.querySelector(\'output\').textContent=event.isTrusted">OK</button><output></output>'
JS
r wait --fn "document.getElementById('embed').contentDocument?.querySelector('button')!=null"
r frame '#embed'
r wait --text City
ref=$(r snapshot -i | sed -n '/City/s/.*\[ref=\(e[0-9]*\)\].*/\1/p')
test -n "$ref"
r fill "@$ref" Perth
test "$(r get value input)" = Perth
r click button
test "$(r get text output)" = true
r frame main
test "$(r get text div)" = Parent
r eval --stdin <<'JS' >/dev/null
const link=document.createElement('a')
link.download='note.txt'
link.href=URL.createObjectURL(new Blob(['retina test'],{type:'text/plain'}))
link.textContent='Download note'
document.body.append(link)
JS
tmp=$(mktemp -d)
trap 'rm -f "$tmp/result.txt" "$tmp/wait.txt"; rmdir "$tmp"' EXIT
r download a "$tmp/result.txt" --timeout 3000
test "$(cat "$tmp/result.txt")" = 'retina test'
if r download a "$tmp/result.txt"; then exit 1; fi
r eval 'void setTimeout(()=>document.querySelector("a").click(),500)' >/dev/null
r wait --download "$tmp/wait.txt" --timeout 3000
test "$(cat "$tmp/wait.txt")" = 'retina test'
echo 'Frame and download checks passed'
