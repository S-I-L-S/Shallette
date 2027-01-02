#!/bin/sh
# Cross-compile the launcher with the Zig 0.14.1 headers and LLVM's Darwin linker.
set -eu
cd "$(dirname "$0")/../.."
mkdir -p build/macos
libs=$(zig env | python3 -c 'import json,sys; print(json.load(sys.stdin)["lib_dir"])')
for cpu in x86_64 aarch64; do
    case $cpu in
        x86_64) apple=x86_64 ;;
        aarch64) apple=arm64 ;;
    esac
    zig cc -Wall -Wextra -Werror -Os -target "$cpu-macos.11.0" -c \
        platform/macos/launcher.c -o "build/macos/$cpu.o"
    "${LD64:-ld64.lld}" -arch "$apple" -platform_version macos 11.0 13.0 \
        -o "build/macos/$cpu" "build/macos/$cpu.o" -L"$libs/libc/darwin" -lSystem
done
"${LIPO:-llvm-lipo}" -create build/macos/x86_64 build/macos/aarch64 -output build/macos/shallette
chmod 755 build/macos/shallette
"${LIPO:-llvm-lipo}" build/macos/shallette -verify_arch x86_64 arm64
