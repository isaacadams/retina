# Your AI says it’s fixed. Prove it.

[Watch the 40-second film](../demo.mp4) · [Captions](../demo.vtt) · [Production source and raw take](source.zip) · [Test both builds](../../benchmarks/REGRESSION.md)

From 4 to 28 seconds the film shows one continuous screen recording of Chromium alongside the agent’s command monitor. Qwen reads the snapshot through the Python harness and selects the controls. Retina fills the field, clicks Apply and reads the total. The monitor omits the shared --cdp 9448 connection option and pauses between actions for readability.

The first build claims to give $20 off but charges $90. The harness stops the model and runs the saved test on a prepared patched build twice. Both times it checks for $80. The Python harness handles saving and replaying discount.json. [See the model response](../../benchmarks/checkout-agent.json) and [reproduce the comparison](../../benchmarks/REGRESSION.md#reproduce).

## Replay the checkout

The following standalone example checks just the fixed page twice and saves screenshots.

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

Install the [Bloodshot prerequisites](https://github.com/anomalyco/bloodshot/blob/78f6e10e2c320f35d72c009ae653b6b06370bcb8/docs/setup.md) and FFmpeg with libx264. The archive includes the raw 25-second recording with handles, command timestamps, capture script, graphics and Blood source. Bloodshot renders 16 seconds of titles and results and generates the full 40-second stereo score using Blood 0.0.23 pkg/audio. FFmpeg inserts the middle 24 seconds of live footage at normal speed. No external music, narration or sound samples are used.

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

The render uses the archived live take. The capture script is included for inspection. It assumes an isolated Linux X11 display with Chromium on port 9448, a local HTTP server serving site/ on port 8913, Retina on PATH, the repository benchmarks directory on PYTHONPATH, Pillow, Tk and a dedicated llama.cpp server on port 18755. Only supply MODEL_PID for a disposable server you own. The script stops that process after the initial check. Inference time and reference numbers vary.

## Why a checkout?

The [agent-browser skills](https://agent-browser.dev/skills) cover exploratory testing, reproducing issues and saving evidence. [One developer](https://news.ycombinator.com/item?id=50602456) describes making screenshots and video part of a completion check. [Another](https://news.ycombinator.com/item?id=50385555) tests both new and returning users. [This X demo](https://x.com/lahfir/status/2088109763783700827) shows the broader workflow of an agent operating across apps. These are individual examples, without frequency estimates.

A checkout lets the viewer grade the result independently. The browser can accept a click and still charge the wrong price. The check reads the displayed total before reporting success.
