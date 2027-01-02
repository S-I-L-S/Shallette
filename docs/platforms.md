# Desktop platforms

Shallette is a development project, not a release. A passing Gecko row covers a clean profile, workspaces, vertical tabs, settings without the upstream badge, a local HTTP page, and restoring a pinned tab after restart. Launch-only rows have not passed that full check.

| Host | Engine or package | Result |
| --- | --- | --- |
| Void Linux x86-64 | Native Gecko 162.0.2 | Browser checks passed on the host |
| FreeBSD 15.2 amd64 | System Gecko 162.0.3 | Browser checks passed in the main VM |
| NetBSD 10.2 amd64 | System Gecko 153.9.0 | Browser checks passed in the main VM |
| OpenBSD 7.9 amd64 | System Gecko 157.0 | Browser checks passed in the main VM |
| DragonFly BSD 6.4.2 | Desktop configured | Gecko runtime integration is pending |
| Haiku R1 beta6 | System Gecko 162.0.1 | Headed browser checks passed; Deskbar integration is pending |
| Windows 10 22H2 x64 | Native Gecko 162.0.2 | Shallette opened in the main VM; full browser checks are pending |
| macOS Monterey 12 | Universal app | Shallette opened in the main VM; full browser checks are pending |

The Windows and macOS app bundles are development builds. They are not signed for public distribution. The macOS launcher targets 11.0 or newer; Mojave is not supported by this build.

## Linux packages

The x86-64 native build has packages for the main Linux package families. Package files were unpacked and the browser checks were run from those contents. Installing through each distribution's package manager has not been verified.

| Family | Format |
| --- | --- |
| Debian and Ubuntu | .deb |
| Fedora, RHEL and openSUSE | .rpm |
| Arch Linux and derivatives | .pkg.tar.zst |
| Void Linux | .xbps |
| General Linux | AppImage and portable tar.xz |

The AppImage uses a pinned type-2 runtime. The packaging tool checks its SHA-256 before embedding it. AArch64 Linux is a portable preview only; a native Gecko build for that architecture is still pending.

## Unix runtime ports

Keep the system Gecko package installed and updated. Shallette builds a private UI tree with a separate profile. Rebuild it when the distribution publishes a security update. Use UI files from a matching Gecko major version. The native engine and system libraries come from the target package; only the desktop UI archives and version metadata come from the Linux UI release.

| Engine in the test environment | UI release | Example runtime directory |
| --- | --- | --- |
| 162.0.2 on Void | 1.28b | /usr/lib/firefox |
| 162.0.3 on FreeBSD | 1.28b | /usr/local/lib/firefox |
| 153.9.0 on NetBSD | 1.21.9b | /usr/pkg/lib/firefox153 |
| 157.0 on OpenBSD | 1.23b | /usr/local/lib/firefox |
| 162.0.1 on Haiku | 1.27b | /boot/system/apps/Firefox |

Example for FreeBSD, using Python 3.12 and bsdtar from the system. Run as an unprivileged user on the target. Change the tag and directory according to the table.

    tag=1.28b
    runtime=/usr/local/lib/firefox
    python3 tools/fetch.py --tag "$tag" zen.linux-x86_64.tar.xz
    mkdir build/ui
    tar xf "build/downloads/$tag/zen.linux-x86_64.tar.xz" -C build/ui --strip-components 1 \
      zen/application.ini zen/platform.ini zen/omni.ja zen/browser/omni.ja
    python3 shallette.py --runtime "$runtime" --frontend build/ui --build build/port
    python3 tests/browser.py build/port

System Gecko builds keep the host sandbox. They may lack native Shallette-only integrations, so site modifications that need the compiled backend are unavailable there. The JavaScript session collector follows the same tab rules as the Rust implementation used in native builds.
