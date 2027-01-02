#!/bin/sh
# Run from this checkout in Haiku, after building the private runtime.
set -eu
test "$(uname)" = Haiku
root=$(CDPATH='' cd "$(dirname "$0")/../.." && pwd)
app=$HOME/config/non-packaged/apps/Shallette
test -f "$app/lib/browser/application.ini"
test -x "$app/lib/shallette-bin"
test ! -L "$app/lib/shallette-bin"
work=$(mktemp -d)
icon2icon "$root/assets/logo/shallette-small.svg" "$work/icon.hvif"
g++ -std=c++17 -Wall -O2 "$root/platform/haiku/identity.cpp" -o "$work/identity" -lbe
"$work/identity" "$app/lib/shallette-bin" "$work/icon.hvif"
menu=$(finddir B_USER_DESKBAR_DIRECTORY)/Applications
mkdir -p "$menu"
# Tracker resolves symbolic links, so the shell launcher can locate its runtime.
if [ ! -e "$menu/Shallette" ]; then
    ln -s "$app/shallette" "$menu/Shallette"
fi
