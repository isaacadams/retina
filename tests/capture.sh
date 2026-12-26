#!/bin/sh
# Run against a disposable tab with Retina's session selected.
set -eu
cd "$(dirname "$0")/.."
temp=$(mktemp -d)
python3 -m http.server 18381 --bind 127.0.0.1 --directory tests >/dev/null 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; rm -f "$temp/"*; rmdir "$temp"' EXIT
python3 tests/wait_fixture.py 18381
kill -0 "$server"
./retina open http://127.0.0.1:18381/capture.html
./retina wait --text Checkout
./retina snapshot --urls -c >"$temp/tree"
grep -E 'heading "Checkout" \[level=1, ref=e[0-9]+\]'  "$temp/tree"
grep -F 'url=http://127.0.0.1:18381/details' "$temp/tree"
grep -F 'checkbox "Agreed" [checked=true,' "$temp/tree"
grep -F 'StaticText "Ready"' "$temp/tree"
if grep 'private' "$temp/tree"; then exit 1; fi
./retina snapshot -i --json | python3 -c 'import json,sys; data=json.load(sys.stdin)["data"]; assert any(v["name"]=="City" for v in data["refs"].values()); assert "StaticText" not in data["snapshot"]'
city=$(grep 'textbox "City"' "$temp/tree" | sed 's/^.*textbox/textbox/')
./retina snapshot --selector label -i | grep -F "$city"
if ./retina snapshot -s '#nonexistent'; then exit 1; fi
./retina snapshot -i --delta
./retina snapshot -i --delta | grep -F 'unchanged'
./retina diff snapshot | grep -F 'No changes detected'
./retina diff snapshot -i -b "$temp/tree" | grep -F 'removals'
./retina screenshot --full --annotate "$temp/annotated.png" > "$temp/legend"
grep -E '\[[0-9]+\] textbox "City"' "$temp/legend"
save=$(sed -n 's/.*\[\([0-9]*\)\] button "Save".*/@e\1/p' "$temp/legend" | head -1)
test -n "$save"
./retina screenshot "$save" --screenshot-format jpeg --screenshot-quality 80 "$temp/element.jpg"
file "$temp/annotated.png" | grep 'PNG image'
file "$temp/element.jpg" | grep 'JPEG image'
./retina screenshot "$temp/normal.png"
./retina screenshot --if-changed "$temp/skipped.png" | grep -F 'unchanged'
test ! -e "$temp/skipped.png"
./retina pdf "$temp/report.pdf"
file "$temp/report.pdf" | grep 'PDF document'
./retina diff screenshot -b "$temp/normal.png" -o "$temp/identical.png" | grep -F 'Images match'
if ./retina diff screenshot -b "$temp/normal.png" -t 1.01; then exit 1; fi
./retina diff url http://127.0.0.1:18381/ http://127.0.0.1:18381/capture.html --screenshot -o "$temp/changed.png" >"$temp/changes"
grep -F 'Images differ' "$temp/changes"
grep -F 'Checkout' "$temp/changes"
file "$temp/changed.png" | grep 'PNG image'
./retina screenshot "$temp/first.png"
./retina eval 'document.querySelector("output").textContent="Done"' >/dev/null
./retina screenshot --threshold 0.1 "$temp/below.png" | grep -F 'unchanged'
test ! -e "$temp/below.png"
./retina eval 'document.body.style.background="black"' >/dev/null
./retina screenshot --threshold 0.1 "$temp/above.png"
test -s "$temp/above.png"
if ./retina screenshot --threshold -1 "$temp/invalid.png"; then exit 1; fi
# Existing references follow the actual node, never the current ordinal,
# including when the page assigns its own legacy __retina array.
./retina eval 'document.body.innerHTML="<button>Save</button>"' >/dev/null
save=$(./retina snapshot -i | sed -n 's/.*ref=\(e[0-9]*\).*/@\1/p')
test -n "$save"
./retina eval 'document.body.insertAdjacentHTML("afterbegin","<button>Cancel</button>");window.__retina=[document.querySelector("button")]' >/dev/null
./retina snapshot -i | grep -F "Save\" [ref=${save#@}]"
./retina snapshot -s "$save" | grep -F 'button "Save"'
./retina eval 'document.querySelector("button:last-child").textContent="Delete"' >/dev/null
if ./retina snapshot -s "$save"; then exit 1; fi
./retina eval 'document.body.innerHTML="<button>Save</button>"' >/dev/null
if ./retina screenshot "$save" "$temp/stale.png"; then exit 1; fi
if ./retina snapshot -i | grep -F "ref=${save#@}]"; then exit 1; fi
echo 'Capture checks passed'
