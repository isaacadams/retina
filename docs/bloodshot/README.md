# Your AI says it’s fixed. Prove it.

[Watch the film](../demo.mp4) · [Captions](../demo.vtt) · [Bloodshot source and raw captures](source.zip) · [Measurements](../../benchmarks/REGRESSION.md)

The checkout says SAVE20 took $20 off a $100 cart. Retina reads the actual charge of $90 in Chromium. Qwen receives the browser result, expected total and JavaScript source. Its [response](../../benchmarks/repair/edit.json) identifies the error and supplies the corrected calculation. The local agent writes [this diff](../../benchmarks/repair/fix.diff) to the same file the browser loads.

Qwen chooses the controls again on the reloaded page. After the $80 check passes, the harness saves the check, shuts down the model server and checks that its port is closed. The final replay uses fresh control references and no inference.

The browser footage is a real X11 recording alongside a live command monitor. The film joins two recordings of the same checkout, omits failed retries and shortens waits. [Run notes](../../benchmarks/repair/README.md) explain the intervention and constraints. The command log omits the shared CDP connection option and shows selected commands. [Read the full timeline](../../benchmarks/repair/timing).

## Replay the checkout

To replay the actual recorded check on both versions without AI, follow the [benchmark instructions](../../benchmarks/REGRESSION.md#reproduce). The standalone shell example below checks the original simple checkout twice and saves screenshots.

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

Install the [Bloodshot prerequisites](https://github.com/anomalyco/bloodshot/blob/78f6e10e2c320f35d72c009ae653b6b06370bcb8/docs/setup.md) and FFmpeg with libx264. The archive includes the raw recording, cut list, command timestamps, capture script, graphics and Blood source. Bloodshot renders 16 seconds of titles and results and generates the full 40-second stereo score using Blood 0.0.23 pkg/audio. FFmpeg inserts 24 seconds of live action at normal speed with waiting removed. No external music, narration or sound samples are used.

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

The render uses live.mp4 from the archive. The original segments are repair/first.mp4 and repair/second.mp4. Running python3 cut.py in repair/ reconstructs live.mp4 from logged event times. The capture scripts are included for inspection. They use Linux X11, Tk, Pillow, FFmpeg, Retina, Python and a dedicated local llama.cpp server. See the [agent run notes](../../benchmarks/REGRESSION.md) for setup and limitations.

## Why a checkout?

The [agent-browser skills](https://agent-browser.dev/skills) cover exploratory testing, reproducing issues and saving evidence. [One developer](https://news.ycombinator.com/item?id=50602456) describes making screenshots and video part of a completion check. [Another](https://news.ycombinator.com/item?id=50385555) tests both new and returning users. [This X demo](https://x.com/lahfir/status/2088109763783700827) shows the broader workflow of an agent operating across apps. These are individual examples, without frequency estimates.

A checkout lets the viewer grade the result independently. The browser can accept a click and still charge the wrong price. The check reads the displayed total before reporting success.
