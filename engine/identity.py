"""Set product identity before configure. Operate only on a build-owned source tree."""
from pathlib import Path

VERSION = "0.1.0"
BASE = "162.0.2"
REPO = "https://github.com/S-I-L-S/Shallette"


def replace_once(path, original, replacement):
    text = path.read_text(encoding="utf-8")
    if original not in text and text.count(replacement) == 1:
        return
    if text.count(original) != 1:
        raise ValueError(f"Unexpected source in {path}: {original!r}")
    path.write_text(text.replace(original, replacement), encoding="utf-8")


def configure(tree):
    if (tree / "config/milestone.txt").read_text().strip().splitlines()[-1] != BASE:
        raise ValueError("Unrecognized Gecko milestone")
    if not (tree / "zen/ZenComponents.manifest").is_file():
        raise ValueError("Missing the expected desktop UI source")
    replace_once(tree / "browser/moz.configure", 'imply_option("MOZ_APP_VENDOR", "Mozilla")',
                 'imply_option("MOZ_APP_VENDOR", "SILS")')
    toolkit = tree / "toolkit/moz.configure"
    replace_once(toolkit, 'default="Zen Team",', 'default="SILS",')
    replace_once(toolkit, 'default="zen",', 'default="shallette",')
    replace_once(toolkit, 'return "zen"', 'return "shallette"')
    script = tree / "browser/branding/release/configure.sh"
    replace_once(script, 'MOZ_APP_DISPLAYNAME="Zen"', 'MOZ_APP_DISPLAYNAME="Shallette"')
    replace_once(script, 'MOZ_MACBUNDLE_ID="zen"', 'MOZ_MACBUNDLE_ID="org.sils.shallette"')
    replace_once(tree / "browser/config/version_display.txt", BASE, VERSION)


if __name__ == "__main__":
    import sys
    configure(Path(sys.argv[1]))
