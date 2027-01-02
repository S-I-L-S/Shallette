# Upstream software and artwork

Shallette is an independent project. It uses Gecko and the desktop interface maintained by the Zen Browser project. The names of upstream projects identify the source of those components. No endorsement or affiliation is implied.

The [desktop source for 1.28b](https://github.com/zen-browser/desktop/releases/download/1.28b/zen.source.tar.zst) contains the Gecko tree and upstream UI. See the [upstream repository](https://github.com/zen-browser/desktop/tree/1.28b), the [pinned inputs](engine/inputs.json) and the [build instructions](docs/build.md). For each experimental compatibility port, use the matching tag from the [port table](docs/platforms.md) and that distribution’s Gecko source package, including its patches.

The [Mozilla Public License 2.0](LICENSES/MPL-2.0.txt) applies to covered upstream files and their modifications. Keep existing source headers, copyright notices, and the license information available through `about:license`. The [source overlay](engine/apply.py) incorporates the [session changes](src/session) into that tree. Third-party components in the upstream source retain their individual terms. This notice makes no blanket license grant for separate artwork or other original files.

The application icon is built from the Shallette drawings in this repository. Upstream trademark artwork, distributor signing keys, browser profiles and third-party executables are not included in this repository. Development previews use a separate copy of the supplied runtime. Its internal file names, signatures, technical identifiers and license information can identify the supplier.

Before distributing a binary, make the exact corresponding covered sources, modifications, notices and build instructions available to recipients. Review the terms for every component and the rights to the artwork. No upstream update channel is provided to Shallette builds.
