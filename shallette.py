#!/usr/bin/env python3
"""Build an isolated Shallette developer preview without touching an installation."""
import argparse
import configparser
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

from engine import macos, ports
from engine.brand import ICONS, ROOT, transform
from engine.identity import BASE, VERSION
from engine.omni import open_omni

# DesktopActorRegistry uses this ID to register desktop-only browser actors.
# Profile paths, remoting, application name and window classes remain separate.
DESKTOP_ID = "{ec8030f7-c20a-464f-9b0e-13a3a9e97384}"
SKIP = {
    "firefox", "Firefox", "firefox-bin", "firefox-esr", "firefox153",
    "Assets.car", "document.icns", "firefox.icns",
    "AppRun", "usr", ".DirIcon", "zen.desktop", "zen.png", "zen", "zen-bin",
    "application.ini", "browser", "omni.ja", "icons", "precomplete", "removed-files",
    "maintenanceservice.exe", "maintenanceservice_installer.exe", "updater.exe",
    "updater", "update-settings.ini", "updater.ini", "uninstall", "distribution",
    "firefox.VisualElementsManifest.xml", "private_browsing.VisualElementsManifest.xml",
    "private_browsing.exe", "default-browser-agent.exe",
}


def read_ini(file):
    config = configparser.ConfigParser(interpolation=None)
    config.read(file, encoding="utf-8-sig")
    return config


def platform_info(runtime):
    info = read_ini(runtime / "platform.ini")["Build"]
    version = info["Milestone"]
    build = info["BuildID"]
    if not re.fullmatch(r"\d+[.\w-]*", version) or not build.isdigit():
        raise ValueError("Unexpected runtime metadata")
    return version, build


def write_ini(browser, platform, build_id, app_version):
    (browser / "application.ini").write_text(f"""[App]
Vendor=SILS
Name=Shallette
RemotingName=shallette
Profile=shallette
Version={app_version}
BuildID={build_id}
ID={DESKTOP_ID}

[Gecko]
MinVersion={platform}
MaxVersion={platform}

[XRE]
EnableProfileMigrator=1
""", encoding="utf8")


def rewrite(source, output, patch=transform):
    with open_omni(source) as original, zipfile.ZipFile(output, "w") as target:
        for info in original.infolist():
            name = info.filename
            content = patch(name, original.read(info))
            target.writestr(zipfile.ZipInfo(name, date_time=info.date_time), content)


def copy_runtime(runtime, target):
    target.mkdir()
    for path in runtime.iterdir():
        if path.name in SKIP:
            continue
        if path.is_dir():
            shutil.copytree(path, target / path.name)
        else:
            shutil.copy2(path, target / path.name)
    browser = target / "browser"
    browser.mkdir()
    for sub in ("components", "features", "extensions"):
        if (runtime / "browser" / sub).is_dir():
            shutil.copytree(runtime / "browser" / sub, browser / sub)
    icons = browser / "chrome/icons/default"
    icons.mkdir(parents=True)
    shutil.copyfile(ICONS / "shallette.ico", icons / "default.ico")
    for icon in ICONS.glob("default*.png"):
        shutil.copyfile(icon, icons / icon.name)
    return browser


def build(runtime, out, windows_exe=None, frontend=None, mac_launcher=None):
    bundle = runtime if (runtime / "Contents/MacOS/zen").is_file() else None
    if bundle:
        if not mac_launcher or frontend or windows_exe:
            raise ValueError("Supply only --mac-launcher for a macOS app bundle")
        runtime = bundle / "Contents/Resources"
    platform, build_id = platform_info(runtime)
    info = read_ini(runtime / "application.ini")["App"]
    if frontend:
        if info["Name"].lower() not in {"firefox", "firefox esr"}:
            raise ValueError("Expected the native Firefox package for this port")
        release = read_ini(frontend / "application.ini")["App"]
        if release["Name"] != "Zen":
            raise ValueError("Unexpected UI source")
        ports.check(platform, release["Version"], platform_info(frontend))
    elif (platform != BASE or info["Name"] != "Zen" or info["Version"] != "1.28b"
            or build_id != "20261222114315"):
        raise ValueError("This preview requires the pinned desktop release (Gecko " + BASE + ")")
    with open_omni((frontend or runtime) / "browser/omni.ja") as original:
        if "chrome/browser/content/browser/ZenStartup.mjs" not in original.namelist():
            raise ValueError("Upstream UI missing")
    windows = (runtime / "zen.exe").is_file()
    if windows and not windows_exe:
        raise ValueError("Provide the Windows launcher compiled from platform/windows")
    if bundle:
        lib = macos.bundle(bundle, out, mac_launcher)
    else:
        lib = out / ("runtime" if windows else "lib")
    browser = copy_runtime(runtime, lib)
    if bundle:
        macos.icons(lib)
    elif windows:
        shutil.copy2(windows_exe, out / "Shallette.exe")
        tiles = browser / "VisualElements"
        tiles.mkdir()
        for icon in ("PrivateBrowsing", "VisualElements"):
            for px in (70, 150):
                shutil.copyfile(ICONS / f"default{px}.png",
                                tiles / f"{icon}_{px}.png")
    else:
        candidates = ("firefox", "Firefox", "firefox-bin", "firefox153", "firefox-esr") if frontend else ("zen",)
        exe = next((runtime / name for name in candidates if (runtime / name).is_file()), None)
        if not exe:
            raise ValueError("Cannot find the native runtime executable")
        shutil.copy2(exe, lib / "shallette-bin")
        shutil.copy2(ROOT / "platform/unix/shallette", out / "shallette")
    write_ini(browser, platform, build_id, platform)
    if frontend:
        ports.assemble(runtime, frontend, lib, platform)
    else:
        rewrite(runtime / "omni.ja", lib / "omni.ja")
        rewrite(runtime / "browser/omni.ja", browser / "omni.ja")
    if not bundle:
        shutil.copyfile(ICONS / "default256.png", out / "shallette.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--windows-launcher", type=Path)
    parser.add_argument("--mac-launcher", type=Path)
    parser.add_argument("--frontend", type=Path, help="Use matching desktop archives with a local native Gecko runtime")
    args = parser.parse_args()
    out = args.build.resolve()
    if out.exists():
        parser.error("Use a new output directory, existing builds are never overwritten.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "package"
        stage.mkdir()
        build(args.runtime.resolve(), stage, args.windows_launcher, args.frontend, args.mac_launcher)
        stage.rename(out)
    print(out)


if __name__ == "__main__":
    main()
