"""Assemble an unsigned universal application for local macOS testing."""
import plistlib
from pathlib import Path
import re
import shutil
import struct

from .brand import ICONS
from .identity import VERSION


def architectures(binary):
    with Path(binary).open("rb") as f:
        magic, count = struct.unpack(">II", f.read(8))
        if magic not in (0xCAFEBABE, 0xCAFEBABF) or not 0 < count <= 16:
            raise ValueError(f"Expected a universal Mach-O executable at {binary}")
        entry = ">IIIII" if magic == 0xCAFEBABE else ">IIQQII"
        arches = set()
        for _ in range(count):
            cpu, _, offset, length, *_ = struct.unpack(entry, f.read(struct.calcsize(entry)))
            position = f.tell()
            f.seek(offset)
            if length < 32 or f.read(8) != struct.pack("<II", 0xFEEDFACF, cpu):
                raise ValueError(f"Invalid Mach-O slice at {offset}")
            f.seek(position)
            arches.add(cpu)
    return arches


def bundle(original, dest, launcher):
    source = original / "Contents"
    for binary in (launcher, source / "MacOS/zen", source / "MacOS/XUL"):
        if architectures(binary) != {0x01000007, 0x0100000C}:
            raise ValueError("Both arm64 and x86_64 slices are required")
    contents = dest / "Contents"
    contents.mkdir()
    # Leave embedded helper executables intact. The outer app is newly built,
    # has no old provisioning profile, privileged updater or old bundle seal.
    shutil.copytree(source / "MacOS", contents / "MacOS", symlinks=True,
                    ignore=shutil.ignore_patterns("updater.app"))
    shutil.copytree(source / "Frameworks", contents / "Frameworks", symlinks=True)
    shutil.copy2(launcher, contents / "MacOS/shallette")
    (contents / "MacOS/shallette").chmod(0o755)
    shutil.copy2(source / "PkgInfo", contents / "PkgInfo")
    info = plistlib.loads((source / "Info.plist").read_bytes())
    for key in ("SMPrivilegedExecutables", "CFBundleIconName"):
        info.pop(key, None)
    for key, value in info.items():
        if key.endswith("UsageDescription"):
            info[key] = re.sub(r"\bZen\b", "Shallette", value)
    info.update(CFBundleExecutable="shallette", CFBundleIdentifier="org.sils.shallette",
                CFBundleName="Shallette", CFBundleDisplayName="Shallette",
                CFBundleVersion=VERSION, CFBundleShortVersionString=VERSION,
                CFBundleGetInfoString=f"Shallette {VERSION}", CFBundleIconFile="Shallette.icns")
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    return contents / "Resources"


def icons(resources):
    for name in ("Shallette.icns", "document.icns"):
        shutil.copyfile(ICONS / "shallette.icns", resources / name)
    for path in resources.glob("*.lproj/InfoPlist.strings"):
        text = path.read_text(encoding="utf-16")
        path.write_text(re.sub(r"\bZen\b", "Shallette", text), encoding="utf-16")
