# Retina live checkout

[Watch the 32-second trailer](../demo.mp4) · [Captions](../demo.vtt) · [Source and original recording](source.zip) · [Comparison and raw results](../../benchmarks/CHECKOUT.md)

From 4 to 20 seconds, you see a continuous screen recording of Chromium and a command monitor. Retina reads the Code and Apply references, fills SAVE20, clicks Apply and reads the total from the page. The monitor prints PASS only if the result equals $80. The second run reopens the page, reads new references and repeats every action. The browser panel is live throughout. The script pauses so you can follow each step.

The monitor displays the real CLI commands and their output, omitting the common `--cdp 9448` connection option. Python coordinates the CLI subprocesses, displays the command log and checks the total. There is no model in the recorded replay. In the [separate agent benchmark](../../benchmarks/CHECKOUT.md), a model receives snapshots and chooses which discount to click.

## Replay the checkout

Build Retina using the [quick start](../../README.md#try-it-on-linux). In one terminal at the project root, serve the local fixture.

```sh
python3 -m http.server 8913 --bind 127.0.0.1 --directory examples/checkout
```

From a second terminal at the repository root, use a fresh session and run the same check twice. The script below extracts references from this two-control example only.

```sh
set -eu
export PATH="$PWD:$PATH"
retina --headed open 'http://127.0.0.1:8913/?check'
for run in 1 2; do
  if [ "$run" = 2 ]; then retina open 'http://127.0.0.1:8913/?check'; fi
  page=$(retina snapshot -i)
  echo "$page"
  field=$(echo "$page" | sed -n 's/.*"Code".*ref=\(e[0-9]*\).*/@\1/p')
  button=$(echo "$page" | sed -n 's/.*"Apply".*ref=\(e[0-9]*\).*/@\1/p')
  retina fill "$field" SAVE20
  retina click "$button"
  total=$(retina get text strong)
  test "$total" = '$80'
  echo "Run $run passed at $total"
  retina screenshot "checkout-$run.png"
done
retina close
```

The [label-based alternative](../../examples/checkout/check.sh) performs the same check using readable locators. It writes total.png in the current directory.

## Render the film

Install the [Bloodshot prerequisites](https://github.com/anomalyco/bloodshot/blob/78f6e10e2c320f35d72c009ae653b6b06370bcb8/docs/setup.md) and FFmpeg with libx264. The archive includes the raw 17-second recording with handles, command timestamps, capture script, graphics and Blood source. Bloodshot renders 16 seconds of titles and results and generates the full 32-second stereo score using Blood 0.0.23 pkg/audio. FFmpeg inserts the middle 16 seconds of live footage at normal speed. No external music, narration or sound samples are used.

```sh
git clone https://github.com/anomalyco/bloodshot.git
cd bloodshot
git checkout 78f6e10e2c320f35d72c009ae653b6b06370bcb8
./scripts/bloodshot setup
unzip /path/to/source.zip
export PULSE=retina
./scripts/bloodshot build pulse
./target/pulse --render target/cards.mp4
bash assemble.sh
```

To recapture, use a dedicated 1920×1080 X11 display, a fresh Chromium profile and a debugging port on loopback only. Place the 810×978 browser at (1030, 52). Serve the checkout as above and run `PORT=9448 python3 take.py` with Retina, FFmpeg with x11grab, Tk, Pillow and DejaVu fonts installed. This overwrites live.mp4. Adjust the trim in assemble.sh for any capture startup delay.

## Why a checkout?

The [agent-browser skills](https://agent-browser.dev/skills) cover exploratory testing, reproducing issues and saving evidence. [One developer](https://news.ycombinator.com/item?id=50602456) describes making screenshots and video part of a completion check. [Another](https://news.ycombinator.com/item?id=50385555) tests both new and returning users. [This X demo](https://x.com/lahfir/status/2088109763783700827) shows the broader workflow of an agent operating across apps. These are individual examples, without frequency estimates.

A checkout lets the viewer grade the result independently. The browser can accept a click and still charge the wrong price. The check reads the displayed total before reporting success.
