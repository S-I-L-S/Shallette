"""Install the same tab collector in both source trees and XRE builds."""
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src/session"
START = "// Shallette session collector"
END = "// End Shallette session collector"
METHOD = """  #collectUsedTabsFromWindows(aStateWindows) {
    return ShalletteSession.collect(aStateWindows);
  }"""


def module():
    return (SOURCE / "collect.sys.mjs").read_text(encoding="utf-8")


def install_native(tree, write):
    """Make the Rust implementation available only to Gecko system code."""
    crate = tree / "toolkit/library/rust/shared"
    write(crate / "shallette_select.rs", (SOURCE / "select.rs").read_bytes())
    lib = crate / "lib.rs"
    code = lib.read_text(encoding="utf-8")
    if "mod shallette_select;" not in code:
        write(lib, code + "\nmod shallette_select;\n")
    for rel, marker in [
        ("dom/base/ChromeUtils.cpp", "namespace mozilla::dom {"),
        ("dom/base/ChromeUtils.h", "class ChromeUtils {"),
        ("dom/chrome-webidl/ChromeUtils.webidl", "namespace ChromeUtils {"),
    ]:
        path = tree / rel
        text = path.read_text(encoding="utf-8")
        block = (SOURCE / (path.name + ".inc")).read_text(encoding="utf-8")
        if rel.endswith(".h"):
            block = " public:\n" + block
        start, end = "// Shallette tab selection", "// End Shallette tab selection"
        if start in text:
            i = text.index(start)
            j = text.index(end, i) + len(end)
        else:
            if text.count("\n" + marker) != 1:
                raise ValueError(f"Unexpected declaration in {rel}")
            i = j = text.index("\n" + marker) + len(marker) + 1
            start = "\n" + start
        write(path, text[:i] + start + "\n" + block + end + text[j:])


def patch_manager(text):
    block = START + "\n" + module() + END
    if START in text:
        i = text.index(START)
        j = text.index(END, i) + len(END)
        return text[:i] + block + text[j:]
    method = "  #collectUsedTabsFromWindows(aStateWindows) {"
    guard = "  #isWindowSaveable(aWinData) {"
    for marker in (method, guard, "  #shouldCollectTab(tabData) {", "const lazy = {};"):
        if text.count(marker) != 1:
            raise ValueError(f"Session store layout changed near {marker}")
    i = text.rindex("  /**", 0, text.index("  #shouldCollectTab(tabData) {"))
    j = text.index("\n  }", text.index(method)) + len("\n  }")
    text = text[:i] + METHOD + text[j:]
    text = text.replace(guard, guard + "\n    if (!aWinData || aWinData.isPrivate) {\n      return false;\n    }")
    return text.replace("const lazy = {};", block + "\n\nconst lazy = {};")
