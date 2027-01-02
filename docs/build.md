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

## Linux packages

Package the unpacked native build from the previous section. The default formats are Debian, RPM, Arch, and XBPS. The packager detects the ELF architecture and writes the package files to dist/linux.

    python3 tools/package_linux.py build/obj-zen/dist/bin

For an AppImage, supply the type-2 runtime file for the same architecture. Its SHA-256 is pinned in the packager and checked before it is embedded.

    python3 tools/package_linux.py build/obj-zen/dist/bin --formats appimage --appimage-runtime build/deps/type2-runtime

The Debian, RPM, and Arch outputs use nfpm. XBPS output requires xbps-create. AppImage output requires mksquashfs. These package formats cover the main Linux package families; they do not represent native installers for every distribution-specific manager.

## Windows native build

Use a separate Gecko object directory and the cross-toolchain settings in engine/mozconfig.win. The source tree must already have the Shallette overlay applied as in the native Linux instructions.

    export MOZCONFIG="$PWD/engine/mozconfig.win"
    export MOZBUILD_STATE_PATH="$PWD/build/mozbuild-win"
    rustup target add x86_64-pc-windows-gnullvm
    (
      cd build/engine/source
      ./mach build -j4
      ./mach package
    )

The native Windows package is in build/obj-win/dist/bin. This is an unsigned development build. The separate launcher in platform/windows is for wrapping an unpacked runtime; it is not required for the native Gecko executable.

## macOS universal bundle

Start with an unpacked universal Gecko application bundle whose main executable and XUL framework contain both x86_64 and arm64 slices. Build the Shallette launcher with Zig 0.14.1 on Linux or macOS, then assemble and locally sign the new app on macOS:

    sh platform/macos/build.sh
    python3 shallette.py --runtime "$MAC_RUNTIME" --mac-launcher build/macos/shallette --build build/macos/Shallette.app
    sh platform/macos/sign-local.sh build/macos/Shallette.app

Set MAC_RUNTIME to the path of the unpacked source bundle. Local signing is ad-hoc, so this is a development preview and is not notarized. The launcher targets macOS 11.0 or newer.

## Haiku desktop entry

After staging a native Gecko runtime under $HOME/config/non-packaged/apps/Shallette/lib, with browser/application.ini and a real shallette-bin executable, run the Haiku integration script on Haiku. It assigns the application signature and icon and adds a Deskbar Applications link. The Haiku build host needs its development headers and icon2icon.

    sh platform/haiku/install.sh

## Testing changes

```sh
python3 -m unittest discover -s tests
sh tools/session.sh
node tests/session.mjs
```

The browser test creates a disposable profile and a loopback HTTP server. It uses Marionette in headless mode, verifies workspaces, vertical tabs, the settings rail and a real HTTP navigation, then closes and reopens the browser to check pin restoration. Set `SHALLETTE_SCREENSHOT` to an output PNG path for a capture. Automation access is confined to that test process.

Use `sh tools/icons.sh` to regenerate app icons with librsvg and Zig 0.14.1. The compiled icon assets are already present for hosts without either tool.
