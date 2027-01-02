"""Apply the same identity at the source level before the Gecko build."""
import argparse
from pathlib import Path
import re
from .brand import ICONS, REPO, UI_FILES, logos, localize, patch_ui
from .identity import configure
from .session import install_native


def write(path, value):
    data = value if isinstance(value, bytes) else value.encode()
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def apply(tree):
    configure(tree)
    install_native(tree, write)
    brand = tree / "browser/branding/release"
    for path in (brand / "locales/en-US").glob("brand.*"):
        write(path, localize(path.read_text(encoding="utf8")))
    for path in (tree / "browser/locales").glob("*/browser/branding/official/brand.ftl"):
        # Gecko falls back to the official locale when repacking some languages.
        # Preserve the source's attribution and trademark notices.
        text = path.read_text(encoding="utf8")
        text = re.sub(r"(?m)^(-brand-(?:shorter|short|full|shortcut|product)-name)\s*=.*$", r"\1 = Shallette", text)
        text = re.sub(r"(?m)^-vendor-short-name\s*=.*$", "-vendor-short-name = SILS", text)
        write(path, text)
    for path in (tree / "browser/locales").glob("*/**/zen-*.ftl"):
        locale = path.relative_to(tree / "browser/locales").parts[0]
        write(path, localize(path.read_text(encoding="utf8"), locale))
    for path in [*list((tree / "zen").rglob("*")),
                 tree / "browser/base/content/browser.xhtml",
                 tree / "toolkit/content/widgets/moz-page-nav/moz-page-nav.mjs",
                 tree / "browser/components/preferences/zen-settings.js",
                 brand / "pref/firefox-branding.js"]:
        if path.name in UI_FILES and "tests" not in path.parts:
            write(path, patch_ui(path.name, path.read_text(encoding="utf8")))

    for name, image in logos().items():
        path = brand / "content" / name
        if path.is_file():
            write(path, image)
    write(brand / "content/about-logo-private.svg", logos()["about-logo.svg"])
    for path in brand.glob("*.png"):
        match = re.fullmatch(r"(?:logo|default|VisualElements_|PrivateBrowsing_)(\d*)", path.stem)
        if match:
            px = int(match[1] or "1024")
            write(path, (ICONS / f"default{px}.png").read_bytes())
    for path in brand.glob("*.ico"):
        write(path, (ICONS / "shallette.ico").read_bytes())
    for path in brand.glob("*.icns"):
        write(path, (ICONS / "shallette.icns").read_bytes())
    write(brand / "logo-mac.png", (ICONS / "default1024.png").read_bytes())

    nsis = brand / "branding.nsi"
    text = nsis.read_text(encoding="utf8")
    text = text.replace("Zen Browser", "Shallette").replace("Zen OSS Team", "SILS")
    for key, url in {"URLInfoAbout": REPO, "URLUpdateInfo": REPO+"/releases",
                     "HelpLink": REPO+"/issues", "URLManualDownload": REPO+"/releases"}.items():
        text = re.sub('(?m)^!define ' + key + ' +".*"$', f'!define {key} "{url}"', text)
    write(nsis, text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    apply(parser.parse_args().source.resolve())
