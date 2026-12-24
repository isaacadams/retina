# Retina

A browser CLI for agents written in Blood. Turn a page into a compact list of controls, act on a reference, and capture the result. Retina talks directly to Chromium over the Chrome DevTools Protocol (CDP).

[![Watch the Retina demo](docs/demo.gif)](https://raw.githubusercontent.com/isaacadams/retina/main/docs/demo.mp4)

[Watch with sound · 18 seconds · 1080p](https://raw.githubusercontent.com/isaacadams/retina/main/docs/demo.mp4) · [Run the browser demo](examples/marrow/)

## Try it on Linux

Build with Blood 0.0.22 and Clang 19. The first build fetches the pinned Blood HTTP package. The executable needs a running Chromium browser. It uses no ChromeDriver, curl or Node runtime.

```sh
blood pkg fetch
blood check
blood test
blood build --release -o retina
```

Run a dedicated Chromium with an empty profile in a separate terminal. Keep this unauthenticated debugging port on loopback in a trusted environment. Anyone who can connect can control this browser.

```sh
chromium --headless --remote-debugging-address=127.0.0.1 --remote-debugging-port=9222 --user-data-dir="$(mktemp -d)" about:blank
```

In your working shell, create a tab and use the built-in test fixture. The test requires Python 3 and file. It starts a local web server on port 18272.

```sh
RETINA_SESSION=$(./retina start) || exit 1
export RETINA_SESSION
./tests/smoke.sh
./retina close
unset RETINA_SESSION
```

## Command example

Serve the sample page with `python3 -m http.server 8000 --bind 127.0.0.1 --directory tests` in another terminal. Use RETINA_PORT for a different Chromium debugging port.

```sh
export RETINA_SESSION=$(./retina start)
./retina open http://127.0.0.1:8000/
./retina wait --text City
./retina snapshot -i
# @e1 "textbox" "City"
# @e2 "button" "Save"
./retina fill @e1 "Austin"
./retina click @e2
./retina get text
./retina get title
./retina get url
./retina screenshot page.png
./retina pdf page.pdf
./retina reload
./retina close
```

## Boundaries

Start and close manage one tab in your existing browser. Open and reload initiate navigation. Wait for desired text before interacting. Snapshots cover common main-document controls. Blood sends small JavaScript expressions to Chromium for DOM inspection and synthetic interactions. Some sites require trusted input events. Each snapshot replaces the page's current references. Disconnected nodes fail lookup, but the page can change the list or the meaning of controls. Treat page content as untrusted, avoid secrets, and use disposable profiles. Captures replace the output path. WebSocket messages are limited to 32 MiB.

[Compatibility plan](PARITY.md) · [Source](main.blood)
