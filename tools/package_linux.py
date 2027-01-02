#!/usr/bin/env python3
"""Package an unpacked, native Shallette build without installing it on the host."""
import argparse
from configparser import ConfigParser
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.identity import BASE, REPO, VERSION

NAME = "shallette"
SUMMARY = "Gecko web browser with vertical tabs and workspaces"
LICENSE = "MPL-2.0 AND LicenseRef-Shallette-Artwork"
# ELF e_machine maps to the nFPM, Debian and RPM / XBPS architectures.
ARCHES = {62: ("amd64", "amd64", "x86_64"), 183: ("arm64", "arm64", "aarch64")}
# AppImage/type2-runtime, commit fedfad51acc2860b2916a1eef32ba4a500ff31ef
RUNTIMES = {
    "x86_64": "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46",
    "aarch64": "9a72a744d221576c9347ec074243acc5c3c7568896b12714e0e82e9f0bf47900",
}
DEPS = {
    "deb": ["libgtk-3-0 | libgtk-3-0t64", "libasound2 | libasound2t64", "libdbus-1-3",
            "libx11-xcb1", "libxcb-shm0", "libstdc++6", "libxt6 | libxt6t64",
            "libxcomposite1", "libxdamage1", "libxfixes3", "libxrandr2", "libxi6"],
    "rpm": ["gtk3", "alsa-lib", "dbus-libs", "libX11-xcb", "libxcb", "libstdc++",
            "libXt", "libXcomposite", "libXdamage", "libXfixes", "libXrandr", "libXi"],
    "archlinux": ["gtk3", "alsa-lib", "dbus", "libx11", "libxcb", "gcc-libs",
                  "libxt", "libxcomposite", "libxdamage", "libxfixes", "libxrandr", "libxi"],
    "xbps": ["gtk+3", "alsa-lib", "dbus-libs", "libX11", "libxcb", "libstdc++",
             "libXt", "libXcomposite", "libXdamage", "libXfixes", "libXrandr", "libXi"],
}


def architecture(app):
    """Reject a preview wrapper, wrong Gecko milestone or a mixed-architecture tree."""
    cfg = ConfigParser(interpolation=None)
    cfg.read(app / "application.ini")
    if (cfg.get("App", "Name", fallback=""), cfg.get("App", "Version", fallback="")) != (
            "Shallette", BASE):
        raise ValueError("Expected the pinned, unpacked native Shallette directory")
    machines = set()
    for item in ("shallette", "shallette-bin", "libxul.so"):
        with (app / item).open("rb") as f:
            header = f.read(20)
        if header[:6] != b"\x7fELF\x02\x01" or len(header) != 20:
            raise ValueError(f"Not a 64-bit little-endian ELF file: {item}")
        machines.add(struct.unpack_from("<H", header, 18)[0])
    if len(machines) != 1 or not machines.issubset(ARCHES):
        raise ValueError("Incompatible ELF architectures")
    return ARCHES[machines.pop()]


def stage(app, root):
    """A private file tree shared by all package managers."""
    if any(entry.is_symlink() for entry in app.rglob("*")):
        raise ValueError("Unpack the mach package first. Build-tree symlinks are unsafe here.")
    install = root / "opt/shallette"
    shutil.copytree(app, install)
    usr = root / "usr"
    (usr / "bin").mkdir(parents=True)
    (usr / "bin/shallette").symlink_to("../../opt/shallette/shallette")
    files = {
        "applications/shallette.desktop": "platform/linux/shallette.desktop",
        "icons/hicolor/scalable/apps/shallette.svg": "assets/logo/shallette.svg",
        "doc/shallette/THIRD_PARTY_NOTICES.md": "THIRD_PARTY_NOTICES.md",
        "licenses/shallette/MPL-2.0.txt": "LICENSES/MPL-2.0.txt",
    }
    for size in (16, 22, 24, 32, 48, 64, 128, 256, 512):
        files[f"icons/hicolor/{size}x{size}/apps/shallette.png"] = f"assets/icons/default{size}.png"
    for target, src in files.items():
        dest = usr / "share" / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / src, dest)
    for path in root.rglob("*"):
        if not path.is_symlink():
            path.chmod(0o755 if path.is_dir() or path.stat().st_mode & 0o111 else 0o644)


def build(fmt, arch, root, out):
    cpu, deb, rpm = arch
    filenames = {
        "deb": f"{NAME}_{VERSION}-1_{deb}.deb",
        "rpm": f"{NAME}-{VERSION}-1.{rpm}.rpm",
        "archlinux": f"{NAME}-{VERSION}-1-{rpm}.pkg.tar.zst",
        "xbps": f"{NAME}-{VERSION}_1.{rpm}.xbps",
    }
    path = out / filenames[fmt]
    if fmt == "xbps":
        deps = " ".join(dep + ">=0" for dep in DEPS[fmt])
        subprocess.run(["xbps-create", "-q", "-A", rpm, "-n", f"{NAME}-{VERSION}_1",
                        "-D", deps, "-s", SUMMARY, "-H", REPO, "-l", LICENSE, str(root)],
                       cwd=out, check=True)
    else:
        config = {"name": NAME, "arch": cpu, "platform": "linux", "version": VERSION,
                  "release": "1", "section": "web", "priority": "optional",
                  "description": SUMMARY, "maintainer": "Shallette contributors",
                  "homepage": REPO, "license": LICENSE, "depends": DEPS[fmt],
                  "contents": [{"src": str(root), "dst": "/", "type": "tree"}]}
        meta = root.parent / "package.json"
        meta.write_text(json.dumps(config), encoding="utf-8")
        subprocess.run(["nfpm", "package", "-f", meta, "-p", fmt, "-t", path], check=True,
                       env={**os.environ, "GOMAXPROCS": os.environ.get("GOMAXPROCS", "2")})
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"Packager did not produce {path}")
    return path


def appimage(arch, root, out, runtime):
    """Assemble a type 2 AppImage from the very same opt/ tree."""
    prefix = runtime.read_bytes()
    if hashlib.sha256(prefix).hexdigest() != RUNTIMES[arch]:
        raise ValueError(f"Unexpected AppImage runtime for {arch}")
    (root / "AppRun").symlink_to("opt/shallette/shallette")
    (root / "shallette.desktop").symlink_to("usr/share/applications/shallette.desktop")
    (root / "shallette.png").symlink_to("usr/share/icons/hicolor/256x256/apps/shallette.png")
    (root / ".DirIcon").symlink_to("shallette.png")
    path = out / f"shallette-{VERSION}-{arch}.AppImage"
    subprocess.run(["mksquashfs", root, path, "-offset", str(len(prefix)), "-noappend",
                    "-all-root", "-no-progress", "-quiet", "-processors", "2",
                    "-comp", "zstd", "-Xcompression-level", "12"], check=True)
    with path.open("r+b") as f:
        f.seek(len(prefix))
        if f.read(4) != b"hsqs":
            raise ValueError("Malformed AppImage or embedded filesystem")
        f.seek(0)
        f.write(prefix)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path, help="Unpacked directory containing libxul.so")
    parser.add_argument("--out", type=Path, default=ROOT / "dist/linux")
    parser.add_argument("--formats", choices=(*DEPS, "appimage"), nargs="+", default=list(DEPS))
    parser.add_argument("--appimage-runtime", type=Path, help="Pinned type 2 runtime for the target")
    args = parser.parse_args()
    app, out = args.app.resolve(strict=True), args.out.resolve()
    if out == app or app in out.parents:
        parser.error("Choose an output directory outside the browser tree")
    arch = architecture(app)
    if "appimage" in args.formats and not args.appimage_runtime:
        parser.error("AppImage requires --appimage-runtime")
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        root = Path(temp) / "root"
        stage(app, root)
        # AppImage adds mount-root links which do not belong in system packages.
        for fmt in (*DEPS, "appimage"):
            if fmt not in args.formats:
                continue
            if fmt == "appimage":
                pkg = appimage(arch[-1], root, Path(temp), args.appimage_runtime)
            else:
                pkg = build(fmt, arch, root, Path(temp))
            with pkg.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            pkg.chmod(0o755 if fmt == "appimage" else 0o644)
            pkg.replace(out / pkg.name)
            print(f"{digest}  {pkg.name}", flush=True)


if __name__ == "__main__":
    main()
