"""Kodi package validation and archive layout."""

import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.build_zip import PACKAGE_NAME, build, validate


class PackagingTests(unittest.TestCase):
    def test_metadata_and_assets_validate(self) -> None:
        self.assertTrue(validate())

    def test_manifest_url_setting_allows_an_empty_default(self) -> None:
        from xml.etree import ElementTree

        settings = ElementTree.parse(
            Path(__file__).resolve().parents[1] / "resources" / "settings.xml"
        )
        setting = settings.find(".//setting[@id='manifest_url']")
        self.assertIsNotNone(setting)
        self.assertIsNotNone(setting.find("default"))
        self.assertEqual(setting.findtext("constraints/allowempty"), "true")
        for setting_id in ("manifest_url_2", "manifest_url_3"):
            optional = settings.find(".//setting[@id='{}']".format(setting_id))
            self.assertIsNotNone(optional)
            self.assertIsNotNone(optional.find("default"))
            self.assertEqual(optional.findtext("constraints/allowempty"), "true")
            self.assertTrue(optional.attrib.get("label"))
        for setting_id in ("playback_ack_1", "playback_ack_2", "playback_ack_3"):
            acknowledgement = settings.find(".//setting[@id='{}']".format(setting_id))
            self.assertIsNotNone(acknowledgement)
            self.assertEqual(acknowledgement.findtext("default"), "false")

    def test_zip_has_one_correct_top_level_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = build(Path(directory))
            with zipfile.ZipFile(output) as archive:
                names = archive.namelist()
            self.assertIn("{}/addon.xml".format(PACKAGE_NAME), names)
            self.assertIn("{}/addon.py".format(PACKAGE_NAME), names)
            self.assertIn("{}/service.py".format(PACKAGE_NAME), names)
            self.assertIn("{}/resources/lib/trakt/client.py".format(PACKAGE_NAME), names)
            self.assertIn("{}/resources/lib/library/exporter.py".format(PACKAGE_NAME), names)
            self.assertIn("{}/resources/media/icon.png".format(PACKAGE_NAME), names)
            self.assertIn("{}/resources/media/genres/action.jpg".format(PACKAGE_NAME), names)
            self.assertIn("{}/resources/media/genres/other.jpg".format(PACKAGE_NAME), names)
            self.assertIn("{}/resources/media/navigation/smart-picks.jpg".format(PACKAGE_NAME), names)
            self.assertIn("{}/resources/media/navigation/settings.jpg".format(PACKAGE_NAME), names)
            self.assertFalse(any("/tests/" in name for name in names))
            self.assertFalse(any("/.github/" in name for name in names))
            self.assertEqual({name.split("/", 1)[0] for name in names}, {PACKAGE_NAME})
