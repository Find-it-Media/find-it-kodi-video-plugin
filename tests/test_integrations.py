"""Curated third-party integration catalogue and Kodi handoff tests."""

import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

from resources.lib.integrations import find_integration, install_or_configure, load_integrations


class IntegrationTests(unittest.TestCase):
    def test_catalogue_has_expected_provenance(self):
        integrations = {item.addon_id: item for item in load_integrations()}
        self.assertEqual(
            {"pvr.iptvsimple", "script.trakt", "service.tvtunes", "plugin.video.tidb"},
            set(integrations),
        )
        self.assertEqual("kodi_official", integrations["pvr.iptvsimple"].install_source)
        self.assertEqual("kodi_official", integrations["script.trakt"].install_source)
        self.assertEqual("findit_mirror", integrations["service.tvtunes"].install_source)
        self.assertEqual("findit_mirror", integrations["plugin.video.tidb"].install_source)
        for integration in integrations.values():
            self.assertEqual("21", integration.verified_kodi)
            self.assertTrue(integration.source_url.startswith("https://"))

    def test_catalogue_rejects_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "integrations.json"
            item = {
                "addon_id": "script.example",
                "name": "Example",
                "kind": "test",
                "summary": "Example",
                "install_source": "kodi_official",
                "verified_kodi": "21",
                "verified_version": "1.0.0",
                "source_url": "https://example.invalid/source",
            }
            path.write_text(json.dumps({"schema": 1, "integrations": [item, item]}))
            with self.assertRaises(ValueError):
                load_integrations(path)

    def test_unknown_addon_is_not_installable(self):
        with self.assertRaises(KeyError):
            find_integration("plugin.video.not-approved")

    def test_kodi_handoff_installs_or_opens_settings(self):
        calls = []
        versions = {}

        class FakeAddon:
            def __init__(self, addon_id):
                if addon_id not in versions:
                    raise RuntimeError("missing")
                self.addon_id = addon_id

            def getAddonInfo(self, key):
                return versions[self.addon_id] if key == "version" else ""

        original = {name: sys.modules.get(name) for name in ("xbmc", "xbmcaddon")}
        enabled = set()
        sys.modules["xbmc"] = types.SimpleNamespace(
            executebuiltin=lambda command, *args: calls.append((command, args)),
            getCondVisibility=lambda condition: any(addon_id in condition for addon_id in enabled),
        )
        sys.modules["xbmcaddon"] = types.SimpleNamespace(Addon=FakeAddon)
        try:
            self.assertEqual("install", install_or_configure("script.trakt"))
            self.assertEqual("InstallAddon(script.trakt)", calls[-1][0])
            versions["script.trakt"] = "3.9.0"
            self.assertEqual("install", install_or_configure("script.trakt"))
            enabled.add("script.trakt")
            self.assertEqual("settings", install_or_configure("script.trakt"))
            self.assertEqual("Addon.OpenSettings(script.trakt)", calls[-1][0])
        finally:
            for name, module in original.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module


if __name__ == "__main__":
    unittest.main()
