#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build assets/icons
for size in 16 22 24 32 48 64 70 128 150 192 256 384 512 1024; do
    if [ "$size" -le 32 ]; then art=shallette-small; else art=shallette; fi
    rsvg-convert -w "$size" -h "$size" -o "assets/icons/default$size.png" "assets/logo/$art.svg"
done
zig build-exe tools/icons.zig -O ReleaseSafe -femit-bin=build/icons
cd assets/icons
../../build/icons
