"""Run the desktop UI with a matching, locally packaged Gecko on Unix ports."""
import re
import zipfile

from .brand import transform
from .omni import open_omni

# Frontends are tied to the native engine's major version. Distribution
# security backports stay in the local libraries. These are development ports.
FRONTENDS = {
    "1.28b": ("162.0.2", "20261222114315"),
    "1.27b": ("162.0.1", "20261217071957"),
    "1.23b": ("157.0", "20261002114451"),
    "1.21.9b": ("153.0", "20260725024203"),
}


def check(platform, frontend_version, metadata):
    if FRONTENDS.get(frontend_version) != metadata:
        raise ValueError("Unknown frontend release or build ID")
    if platform.split(".")[0] != metadata[0].split(".")[0]:
        raise ValueError(f"Gecko {platform} and frontend {metadata[0]} differ in major version")


def native_constants(data, version):
    text = data.decode()
    if "ZEN_FIREFOX_VERSION:" not in text:
        text, n = re.subn(r"(?m)^  MOZ_APP_NAME:", f'  ZEN_FIREFOX_VERSION: "{version}",\n  MOZ_APP_NAME:', text)
        if n != 1:
            raise ValueError("Unsupported native AppConstants layout")
    return text.encode()


def native_features(data):
    text = data.decode()
    service = "@mozilla.org/zen/boosts-backend;1"
    if service in text:
        # Some adaptations lack the C++ backend. Leave persisted preferences
        # intact, and never evaluate a site modification in a substitute context.
        for method in ("#syncAllBoostsToBackend()", "#syncBoostToBackend(domain)",
                       "#syncWorkspaceAccents()"):
            key = f"  {method} {{"
            if text.count(key) != 1:
                raise ValueError("Unknown native boost integration")
            text = text.replace(key, key + f'\n    if (!Cc["{service}"]) {{\n      return;\n    }}')
    return text.encode()


def assemble(native_root, frontend, lib, version):
    for archive in ("omni.ja", "browser/omni.ja"):
        with open_omni(native_root / archive) as native, open_omni(frontend / archive) as ui, \
                zipfile.ZipFile(lib / archive, "w") as out:
            for info in ui.infolist():
                name = info.filename
                if name == "modules/AppConstants.sys.mjs":
                    data = native_constants(native.read(name), version)
                elif name.endswith("/ZenBoostsManager.sys.mjs"):
                    data = native_features(ui.read(info))
                else:
                    data = ui.read(info)
                out.writestr(zipfile.ZipInfo(name, info.date_time), transform(name, data))
            for item in native.infolist():
                name = item.filename
                if name.endswith(("/browser-development-helpers.js", "/browser-data-submission-info-bar.js")) \
                        and name not in ui.NameToInfo:
                    out.writestr(zipfile.ZipInfo(name, item.date_time), native.read(item))
