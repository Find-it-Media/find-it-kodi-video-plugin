"""Repository scaffold contract tests."""

import unittest
from pathlib import Path
from xml.etree import ElementTree


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ScaffoldTests(unittest.TestCase):
    def test_addon_identity_and_entry_point(self) -> None:
        root = ElementTree.parse(PROJECT_ROOT / "addon.xml").getroot()

        self.assertEqual(root.attrib["id"], "plugin.video.findit")
        self.assertEqual(root.attrib["name"], "Find It")

        extension = root.find("./extension[@point='xbmc.python.pluginsource']")
        self.assertIsNotNone(extension)
        self.assertEqual(extension.attrib["library"], "addon.py")

    def test_required_foundation_files_exist(self) -> None:
        required = (
            "README.md",
            "CONTRIBUTING.md",
            "addon.py",
            "resources/settings.xml",
            "resources/lib/router.py",
            "resources/lib/stremio/transport.py",
            "resources/lib/models/media.py",
            "resources/lib/kodi/navigation.py",
            "docs/ARCHITECTURE.md",
            "docs/DEVELOPMENT.md",
        )

        for relative_path in required:
            with self.subTest(path=relative_path):
                self.assertTrue((PROJECT_ROOT / relative_path).is_file())


if __name__ == "__main__":
    unittest.main()
