#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
rustc --edition=2021 --test src/session/select.rs -o build/test-select
build/test-select
rustc --edition=2021 --crate-type cdylib src/session/select.rs -o build/libselect.so
python3 tests/session.py
