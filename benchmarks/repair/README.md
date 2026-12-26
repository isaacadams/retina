# How the agent repaired the checkout

The film is an edited demonstration of a constrained agent. It combines two recordings of the same local Chromium checkout and omits waiting and failed retries. It is not a single uninterrupted autonomous attempt. The faulty fixture starts with [before.js](before.js). No fixed build is loaded during the recording.

## Evidence

1. [First recording log](first.log) and [control selection](../checkout-agent.json). The browser reports the coupon and the incorrect total. The agent reads the source and sends it with the observed discrepancy to Qwen.
2. [Diagnosis](diagnosis.json). Qwen identifies the division by two in the total function without a supplied line number or replacement. The response hit its generation limit before giving a complete patch. The first capture stops here.
3. [Final edit request and response](edit.json). After unsuccessful attempts, the operator restored the original faulty source, reran the browser actions to reproduce $90 and limited the edit to a binary expression. Qwen chose each operand independently from price or savings and selected one of four arithmetic operators. The grammar permits 16 combinations. The [continuation script](continue.py) reads the earlier diagnosis, matches the original line and writes the model's expression. [Diff](fix.diff) · [resulting file](pricing.js).
4. [Second recording log](second.log) and [verification call](verify.json). Chromium reloads the same URL. The model selects fresh controls, the harness verifies the price, saves the check, shuts down the dedicated model server and verifies the port closed. The replay runs immediately afterward. Log timestamps restart at each recording. [Additional browser checks](extra.json) ran after capture.

## Retries

During prompt development one edit targeted a [closing brace](rejected.json), and another changed the [wrong function](wrong.json). A subsequent diagnostic call timed out. After the recorded diagnosis one response [repeated the original expression](nochange.json). A [second proposal](overcorrect.json) produced a negative price and [failed browser verification](retry.log). A long generation was interrupted before the final constrained retry. The short film shows the successful path. No measure of autonomous repair reliability follows from it.

## Reproduction notes

The archived scripts are the monitors used in each recording. They assume a dedicated display and model process as described in [the benchmark notes](../REGRESSION.md). Use a fresh working copy and keep the evidence files separate. The first script saves the model's diagnosis as edit.json. For the second capture it was preserved as diagnosis.json. The continuation assumes the original bug has been reproduced, the original source is restored and the recorded diagnosis is present. It includes feedback from a failed attempt. Only pass MODEL_PID for your own disposable server. Both scripts stop that server on successful verification. The scripted benchmark needs neither capture script nor a model.

The archived film source includes first.mp4 and second.mp4. The cut script uses the MARK times in first.log and second.log. They refer to separate clocks. All footage is taken from full-speed actions in these captures.
