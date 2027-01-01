from pathlib import Path
import tempfile
import unittest
import zipfile

from engine.brand import localize, patch_ui, transform
from engine.ports import check, native_constants
from engine.session import patch_manager
from engine.omni import open_omni
from shallette import rewrite


class Overlay(unittest.TestCase):
    def test_settings_scope(self):
        original = 'html`<div class="logo"></div><h1>Settings</h1>`'
        result = patch_ui("moz-page-nav.mjs", original)
        self.assertEqual(patch_ui("moz-page-nav.mjs", result), result)
        self.assertIn('"about:preferences"', result)
        self.assertIn('<div class="logo"></div>', result)
        self.assertIn('<h1>Settings</h1>', result)
        with self.assertRaises(ValueError):
            patch_ui("moz-page-nav.mjs", "<div/>")

    def test_preserve_terms_and_word_boundaries(self):
        src = ("# Zen Team\nzen-help = Zen Browser und Zentriert\n"
               "zen-preferences-open-zen-settings = Zen Settings\n")
        out = localize(src, "ru")
        self.assertEqual(localize(out, "ru"), out)
        self.assertEqual(out, "# Zen Team\nzen-help = Shallette und Zentriert\n"
                              "zen-preferences-open-zen-settings = Настройки Shallette\n")

    def test_donor_match(self):
        check("162.0.3", "1.28b", ("162.0.2", "20261222114315"))
        with self.assertRaises(ValueError):
            check("161.0", "1.28b", ("162.0.2", "20261222114315"))
        with self.assertRaises(ValueError):
            check("162.0.2", "1.28b", ("162.0.2", "0"))

    def test_host_constants(self):
        data = b'  MOZILLA_OFFICIAL: false,\n  MOZ_APP_NAME: "firefox",\n  MOZ_UPDATER: true,\n'
        output = transform("modules/AppConstants.sys.mjs", native_constants(data, "162.0.3"))
        self.assertIn(b'MOZILLA_OFFICIAL: false', output)
        self.assertIn(b'MOZ_APP_NAME: "shallette"', output)
        self.assertIn(b'ZEN_FIREFOX_VERSION: "162.0.3"', output)
        self.assertIn(b'MOZ_UPDATER: false', output)

    def test_session_patch_fails_on_unknown_layout(self):
        with self.assertRaises(ValueError):
            patch_manager("const lazy = {};")

    def test_no_browser_style_rewrite(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.ja"
            output = Path(temp) / "output.ja"
            with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("chrome/browser/skin/zen-layout.css", b"/* Zen */html{color:red}")
                z.writestr("localization/en-US/browser/zen-ui.ftl", "name = Zen Browser\n")
            rewrite(source, output)
            with open_omni(output) as result:
                self.assertEqual(result.read("chrome/browser/skin/zen-layout.css"), b"/* Zen */html{color:red}")
                self.assertEqual(result.read("localization/en-US/browser/zen-ui.ftl"), b"name = Shallette\n")


if __name__ == "__main__":
    unittest.main()
