# Desktop platforms

These are development results. A pass covers a clean profile, workspaces and vertical tabs, a settings page with no badge, navigation to an HTTP test page, pinning a new tab and recovering it after a restart. It does not establish release readiness. All tests use Gecko.

| Host | Engine | Result |
| --- | --- | --- |
| Void Linux x86-64 | System Gecko 162.0.2 | Passed |
| FreeBSD 15.2 amd64 | System Gecko 162.0.3 | Passed in QEMU |
| NetBSD 10.2 amd64 | System Gecko 153.9.0 | Passed in QEMU |
| OpenBSD | Local package required | Pending |
| DragonFly BSD | Local package required | Pending |
| Haiku | Local package required | Pending |
| Windows x64 | Desktop runtime | Preliminary launch in a Windows PE VM |
| macOS | Universal | Pending |

## Unix runtime ports

Keep the system browser installed and updated. Shallette builds a private copy with its own launch profile. Rebuild that copy when the distribution publishes a security update. Choose a UI archive from the same Gecko major version. The native engine and system libraries come from the target package. Only the two UI archives and version metadata are read from the Linux distribution of the UI.

| Engine in the test environment | UI release | Example runtime directory |
| --- | --- | --- |
| 162.0.2 on Void | 1.28b | `/usr/lib/firefox` |
| 162.0.3 on FreeBSD | 1.28b | `/usr/local/lib/firefox` |
| 153.9.0 on NetBSD | 1.21.9b | `/usr/pkg/lib/firefox153` |
| 157.0 on OpenBSD | 1.23b | `/usr/local/lib/firefox` |
| 162.0.1 on Haiku | 1.27b | `/boot/system/apps/Firefox` |

Example for FreeBSD, using Python 3.12 and bsdtar from the system. Run as an unprivileged user on the target. Change the tag and directory according to the table.

```sh
tag=1.28b
runtime=/usr/local/lib/firefox
python3 tools/fetch.py --tag "$tag" zen.linux-x86_64.tar.xz
mkdir build/ui
tar xf "build/downloads/$tag/zen.linux-x86_64.tar.xz" -C build/ui --strip-components 1 \
  zen/application.ini zen/platform.ini zen/omni.ja zen/browser/omni.ja
python3 shallette.py --runtime "$runtime" --frontend build/ui --build build/port
python3 tests/browser.py build/port
```

A system Gecko does not provide every vendor-specific integration. The desktop interface comes from the matching release, so older ports can show an earlier settings layout. Native site modifications that need the Boosts backend are unavailable if the engine lacks that component. The JavaScript collector implements the same tab rules as the compiled Rust component. These builds retain the host sandbox policy.
