#!/bin/sh
set -eu
retina open http://127.0.0.1:8913/
retina find label Code fill SAVE20
retina find text Apply click
retina screenshot total.png
test "$(retina get text strong)" = '$80'
