#!/bin/sh
# Run with an isolated tab, as this fixture replaces the current document.
set -eu
cd "$(dirname "$0")/.."
r() { ./retina "$@"; }
expect() {
    want=$1; shift
    got=$(r "$@")
    test "$got" = "$want" || { echo "$* returned '$got', expected '$want'" >&2; exit 1; }
}
reject() { if r "$@" >/dev/null 2>&1; then echo "Accepted invalid $*" >&2; exit 1; fi; }
r open about:blank >/dev/null
r wait --load load
r eval --stdin <<'JS' >/dev/null
document.body.innerHTML = `
<label>City <input id="city" placeholder="Your city" data-testid="city"></label>
<button id="go" title="Submit" onclick="this.dataset.hit=event.isTrusted">Save</button>
<button disabled>Blocked</button>
<input id="box" type="checkbox">
<select multiple><option value="x">One</option><option value="y">Two</option></select>
<input type="file"><input type="date"><input type="radio" checked><span hidden>Secret</span>
<div style="height:2000px"></div>`
JS
expect 2 get count button
expect Save get text '#go'
expect Submit get attr '#go' title
expect true is visible '#go'
expect false is visible span
expect false is enabled 'button:disabled'
expect false is checked '#box'
r check '#box'
expect true is checked '#box'
r uncheck '#box'
expect false is checked '#box'
r find label City fill 'New "Town"'
expect 'New "Town"' get value '#city'
r focus '#city'
r press Control+a
r keyboard type Austin
r keyboard inserttext ' TX'
expect 'Austin TX' get value '#city'
r type '#city' --clear 'North'
expect North get value '#city'
r keydown Control
r press a
r keyup Control
r keydown Shift
r press a
r keyup Shift
expect A get value '#city'
r find role button --name Save --exact click
expect true get attr '#go' data-hit
expect Save find nth 0 button text
expect Blocked find last button text
expect Save find title Submit text
r select select --by label One Two
expect 2 get count 'option:checked'
r upload 'input[type=file]' tests/actions.sh
expect actions.sh eval 'document.querySelector("[type=file]").files[0].name'
expect 0 get count '[data-retina-upload]'
r fill 'input[type=date]' 2025-01-01
expect 2025-01-01 get value 'input[type=date]'
reject fill 'input[type=date]' bad
reject uncheck 'input[type=radio]'
r wait --url 'about:*'
r wait --text Save
r wait --fn 'document.getElementById("box").checked===false'
r wait span --state hidden
r wait '#go' --state visible
r wait 'section' --state detached
r wait --load domcontentloaded
reject wait 'section' --timeout 100
reject click button
reject click 'button:disabled'
reject click span
reject fill select abc
reject press InvalidKey
reject wait --fn true --state hidden
reject wait --text
reject wait --timeout 1 --timeout 2 span
reject click --button none "#go"
reject click --button left --button left "#go"
reject find text Save --name typo click
reject mouse down none
r scroll down 120 >/dev/null
expect true eval 'window.scrollY > 0'
r scrollintoview '#city'
r mouse move 12 12
r mouse down
r mouse up
r highlight '#go'
expect 4 eval --base64 Misy
echo 'Browser action checks passed'
