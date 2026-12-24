#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
: "${RETINA_SESSION:?Set RETINA_SESSION to a disposable session}"
python3 -m http.server 18272 --bind 127.0.0.1 --directory tests >/dev/null 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
sleep 0.5
kill -0 "$server"
./retina open http://127.0.0.1:18272/
./retina wait --text City
test "$(./retina get title)" = 'Retina test'
snapshot=$(./retina snapshot -i)
echo "$snapshot" | grep -F '@e1 "textbox" "City"'
echo "$snapshot" | grep -F '@e2 "button" "Save"'
./retina fill @e1 'O"Brien & Co'
./retina click @e2
./retina get text | grep -F 'O"Brien & Co'
if ./retina click @e2; then exit 1; fi
if ./retina open 'javascript:alert(1)'; then exit 1; fi
temp=$(mktemp -d)
./retina screenshot "$temp/page.png"
./retina pdf "$temp/page.pdf"
file "$temp/page.png" | grep "PNG image"
file "$temp/page.pdf" | grep "PDF document"
echo "Browser smoke test passed"
