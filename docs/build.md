# Building Shallette

Build on a case-sensitive filesystem. Install Python 3.11 or newer, GNU make, a supported Rust toolchain, the Gecko build dependencies for your host, and bsdtar with Zstandard support. The development machine uses Rust 1.95.0. Never put a real user profile inside a source checkout.

## Native Linux build

Run from the project root. The source archive contains the complete desktop tree. The overlay changes files in that tree, so use a new directory. The build uses `build/obj-zen` when the tree lives at the path below.

```sh
python3 tools/fetch.py zen.source.tar.zst
mkdir -p build/engine
mkdir build/engine/source
bsdtar xf build/downloads/1.28b/zen.source.tar.zst -C build/engine/source
python3 -m engine.apply build/engine/source
export MOZCONFIG="$PWD/engine/mozconfig"
export MOZBUILD_STATE_PATH="$PWD/build/mozbuild"
rustup target add wasm32-unknown-unknown
(
  cd build/engine/source
  ./mach build -j4
  ./mach package
)
python3 tests/browser.py build/obj-zen/dist/bin/shallette
```

The native build compiles the session collector into Gecko’s Rust library. A C++ binding exposes only the integer selection operation through the privileged ChromeUtils interface. The package retains the platform version for web compatibility. Its user-visible version is set by the Shallette overlay. Updates and crash submission to the upstream product are disabled.

## Linux development preview

This is the quickest way to test the interface. The tool verifies the archive’s SHA-256 before extraction. It never changes an existing installation. Use a fresh output directory for every build.

```sh
python3 tools/fetch.py zen.linux-x86_64.tar.xz
mkdir build/runtime
bsdtar xf build/downloads/1.28b/zen.linux-x86_64.tar.xz -C build/runtime --strip-components 1
python3 shallette.py --runtime build/runtime --build build/preview
python3 tests/browser.py build/preview
SHALLETTE_PROFILE="$PWD/build/preview-profile" build/preview/shallette -no-remote
```

For a 64-bit ARM Linux runtime, substitute `zen.linux-aarch64.tar.xz` in both commands. Run the result on the matching architecture. The preview uses an existing XRE and the JavaScript session implementation. A prebuilt runtime does not acquire native Shallette functions.

## Testing changes

```sh
python3 -m unittest discover -s tests
sh tools/session.sh
node tests/session.mjs
```

The browser test creates a disposable profile and a loopback HTTP server. It uses Marionette in headless mode, verifies workspaces, vertical tabs, the settings rail and a real HTTP navigation, then closes and reopens the browser to check pin restoration. Set `SHALLETTE_SCREENSHOT` to an output PNG path for a capture. Automation access is confined to that test process.

Use `sh tools/icons.sh` to regenerate app icons with librsvg and Zig 0.14.1. The compiled icon assets are already present for hosts without either tool.
