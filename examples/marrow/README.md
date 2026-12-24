# Reproduce the local demo

From the repo root, serve the fictional sample catalog in a separate terminal.

```sh
python3 -m http.server 18372 --bind 127.0.0.1 --directory examples/marrow
```

With a dedicated Chromium running as in the main README, try the following commands. Verify the references in the snapshot before using them.

```sh
export RETINA_SESSION=$(./retina start)
./retina open http://127.0.0.1:18372
./retina wait --text "Save sample"
./retina snapshot -i
./retina fill @e1 RBC-42
./retina screenshot before.png
./retina click @e2
./retina wait --text Saved
./retina screenshot after.png
./retina get text
./retina close
```

The page changes a button and a status label in memory. It never uploads or persists data. [Platelet](https://github.com/isaacadams/platelet/tree/main/examples/marrow) can isolate those changes.
