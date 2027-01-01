"""The identity layer shared by source builds and packaged XRE development builds."""
from functools import lru_cache
from pathlib import Path
import re

from .identity import REPO, VERSION
from .session import patch_manager

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "assets/icons"
BRANDING = "chrome/browser/content/branding/"
PREFS = {
    "startup.homepage_override_url": "",
    "startup.homepage_welcome_url": "",
    "startup.homepage_welcome_url.additional": "",
    "app.update.url.manual": REPO + "/releases",
    "app.update.url.details": REPO + "/releases",
    "app.releaseNotesURL": REPO + "/releases",
    "app.releaseNotesURL.aboutDialog": REPO + "/releases",
    "app.releaseNotesURL.prompt": REPO + "/releases",
}
# Match English product names also when adjacent to non-Latin letters. Preserve
# unrelated words such as the German "Zentriert", and all Fluent term IDs.
PRODUCT = re.compile(r"(?<![A-Za-z])Zen(?: Browser|ist|is|ie|i)?(?![a-z])")
PROJECT_LINKS = {
    "zen-about-donate", "zen-settings-window-link-donate",
    "library-footer-donate-button", "zen-sidebar-notification-donate-label",
    "zen-sidebar-notification-donate-tooltip",
}
LABELS = {
    "zen-little-window-title": "Shallette",
    "-library-space-routing-little-window-name": "Shallette",
    "zen-welcome-title-line2": "Shallette",
    "-zen-engine-name": "Gecko",
    "zen-about-community": '<a data-l10n-name="github-link">S-I-L-S</a> · Shallette',

}
# Official first-run support links would send visitors to the upstream product.
LINKS = {
    "https://github.com/zen-browser/desktop": REPO,
    "https://www.zen-browser.app/donate": REPO,
    "https://www.zen-browser.app/privacy-policy/": "about:preferences#privacy",
    "https://links.zen-browser.app/integration-feedback": REPO + "/issues",
    "https://docs.zen-browser.app/user-manual/window-sync": REPO + "#sessions",
}
UI_FILES = {
    "ZenSessionManager.sys.mjs",
    "ZenSettingsWindow.mjs", "ZenLibrary.mjs", "ZenLibrarySpaceRoutingSection.mjs",
    "ZenUIMigration.sys.mjs", "ZenIntegrationsUI.sys.mjs", "ZenUpdates.mjs",
    "zen-about.inc.xhtml", "zen-about.xhtml", "zen-about.js", "zen-settings.js",
    "ZenActorsManager.sys.mjs", "firefox-branding.js", "AppConstants.sys.mjs",
    "browser.xhtml", "moz-page-nav.mjs", "zen-settings-window.xhtml", "zen-settings-window.inc.xhtml",
    "zen-boost-editor.xhtml", "zen-boost-editor.inc.xhtml",
}
LOCALE_ABOUT = {
    "ru": ("О Shallette", "Версия", "На основе", "Что нового", "Сообщить об ошибке",
           "Лицензия", "Права", "Приватность", "Проект"),
    "uk": ("Про Shallette", "Версія", "На основі", "Що нового", "Повідомити про помилку",
           "Ліцензія", "Права", "Приватність", "Проєкт"),
}


@lru_cache(maxsize=1)
def logos():
    icons = {f"icon{s}.png": (ICONS / f"default{s}.png").read_bytes()
             for s in (16, 32, 48, 64, 128)}
    for kind in ("about-logo", "about-logo-private"):
        icons[kind + ".png"] = (ICONS / "default128.png").read_bytes()
        icons[kind + "@2x.png"] = (ICONS / "default256.png").read_bytes()
    icons["about.png"] = (ICONS / "default256.png").read_bytes()
    icons["document.ico"] = (ICONS / "shallette.ico").read_bytes()
    icons["about-logo.svg"] = (ROOT / "assets/logo/shallette.svg").read_bytes()
    for wordmark in ("about-wordmark.svg", "firefox-wordmark.svg"):
        icons[wordmark] = (
            b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 56">'
            b'<text x="2" y="43" font-family="sans-serif" font-weight="bold" '
            b'font-size="43" fill="white">Shallette</text></svg>'
        )
    return icons


def localize(text, locale="en-US"):
    current = ""
    output = []
    labels = dict(LABELS)
    if locale in LOCALE_ABOUT:
        title, version, engine, changes, issue, license_name, rights, privacy, project = LOCALE_ABOUT[locale]
        labels.update({
            "zen-about-version": version + " { $version } ({ $arch })",
            "zen-about-firefox-version": engine + " { -zen-engine-name } { $firefoxVersion }",
            "zen-about-release-notes": changes, "zen-about-report-issue": issue,
            "zen-about-license": license_name, "zen-about-rights": rights, "zen-about-privacy": privacy,
            "zen-about-community": project + ' <a data-l10n-name="github-link">S-I-L-S</a>',
            "zen-settings-window-link-about": title,
            "zen-preferences-open-zen-settings": (
                "Настройки Shallette" if locale == "ru" else "Налаштування Shallette"
            ),
        })
    for line in text.splitlines(keepends=True):
        if not line.strip() or line.lstrip().startswith(("#", "<!--")):
            output.append(line)
            continue
        key = re.match(r"^([-\w]+)\s*=", line)
        if key:
            current = key[1]
        line = line.replace("Zen OSS Team", "SILS").replace("Zen Team", "SILS")
        line = line.replace("Little Zen", "Shallette").replace("Zen Mods", "Shallette Mods")
        line = PRODUCT.sub("Shallette", line)
        if key and current in labels:
            line = current + " = " + labels[current] + "\n"
        if current == "zen-about-dialog-title" and locale in LOCALE_ABOUT and ".title =" in line:
            line = "    .title = " + title + "\n"
        if key and current == "zen-welcome-title-line1" and locale in ("ru", "uk"):
            line = current + " = " + {"ru": "Добро пожаловать в", "uk": "Вітаємо в"}[locale] + "\n"
        if current in PROJECT_LINKS and "=" in line:
            prefix, _, value = line.partition("=")
            if value.strip():
                line = prefix + "= GitHub\n"
        output.append(line)
    return "".join(output)


def patch_ui(filename, text):
    if filename == "ZenSessionManager.sys.mjs":
        return patch_manager(text)
    if filename == "moz-page-nav.mjs":
        # Omit the mark on the settings rail only. Use the existing layout and
        # leave the shared widget alone in Firefox View and other documents.
        marker = '<div class="logo"></div>'
        if "/* shallette-settings */" in text:
            return text
        if text.count(marker) != 1:
            raise ValueError("Unexpected page navigation component")
        return text.replace(marker, '${/* shallette-settings */ ["about:preferences", "about:settings"].includes(this.ownerDocument.documentURI.split(/[?#]/, 1)[0]) ? "" : html`<div class="logo"></div>`}')
    if filename.endswith(".xhtml"):
        # Gecko resolves "default" through browser/chrome/icons/default.
        # No layout, style or command binding is changed.
        text = re.sub(r'(<(?:html|window)\s+)(?!icon="default")(?=[^>]*windowtype=)',
                      r'\1icon="default" ', text, count=1)
    if filename == "firefox-branding.js":
        for k, v in PREFS.items():
            text = re.sub(r'(?m)^pref\("' + re.escape(k) + r'", "[^"]*"\);',
                          f'pref("{k}", "{v}");', text)
        return text
    if filename == "AppConstants.sys.mjs":
        # The signed runtime keeps its own platform version and provenance.
        # This build never requests upstream executable updates.
        for name, value in {
            "MOZ_APP_NAME": '"shallette"', "MOZ_APP_BASENAME": '"Shallette"',
            "MOZ_APP_DISPLAYNAME_DO_NOT_USE": '"Shallette"',
            "MOZ_APP_VERSION_DISPLAY": f'"{VERSION}"', "MOZ_UPDATER": "false",
        }.items():
            text = re.sub(r"(?m)^(  " + name + r": )[^,]+,", r"\g<1>" + value + ",", text)
        return text
    if filename == "ZenActorsManager.sys.mjs":
        # Keep the native preferences actor. Do not expose it to any website.
        return re.sub(r'(?m)^\s*\.\.\.Services.prefs.getStringPref\("zen.injections.match-urls"\).split\(","\),', "", text)
    if filename == "ZenLibrarySpaceRoutingSection.mjs":
        text = text.replace(r"zen-browser\\.app", r"example\\.org").replace("zen-browser.app", "example.org")
    if filename == "zen-about.js":
        text = text.replace("Firefox ${lazy.AppConstants.ZEN_FIREFOX_VERSION}", "Gecko ${lazy.AppConstants.ZEN_FIREFOX_VERSION}")
    for old, new in LINKS.items():
        text = text.replace('"' + old + '"', '"' + new + '"')
        text = text.replace('"' + old + '/issues"', '"' + new + '/issues"')
    return text.replace('"Export Zen Mods"', '"Export Shallette Mods"')


def transform(name, data):
    if name.startswith(BRANDING):
        return logos().get(name[len(BRANDING):], data)
    filename = name.rsplit("/", 1)[-1]
    if filename in UI_FILES:
        return patch_ui(filename, data.decode()).encode()
    if filename in ("brand.properties", "brand.ftl", "brand.dtd") or (
        filename.startswith("zen-") and filename.endswith(".ftl")
    ):
        return localize(data.decode(), name.split("/")[1]).encode()
    return data
