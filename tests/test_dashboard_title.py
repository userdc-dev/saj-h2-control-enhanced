"""Offline non-destructive migration tests for Home Assistant view title."""
import importlib.util
import json
from copy import deepcopy
from pathlib import Path
import unittest


FILE = Path("custom_components/saj_h2_control_enhanced/dashboard_title.py")
spec = importlib.util.spec_from_file_location("dashboard_title", FILE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def old_dashboard():
    return {
        "title": "SAJ TOU Control",
        "views": [{
            "title": "Time of Use",
            "path": "tou",
            "icon": "mdi:clock-outline",
            "type": "panel",
            "cards": [{"type": "custom:saj-tou-dynamic-card"}],
        }],
    }


class TitleMigrationTest(unittest.TestCase):
    def test_updates_only_view_title_and_preserves_original(self):
        old = old_dashboard()
        updated = module.migrate_generated_view_title(old)
        self.assertEqual(updated["views"][0]["title"], "SAJ H2 Control")
        self.assertEqual(updated["title"], "SAJ TOU Control")
        self.assertEqual(updated["views"][0]["path"], "tou")
        self.assertEqual(updated["views"][0]["icon"], "mdi:clock-outline")
        self.assertEqual(updated["views"][0]["cards"], old["views"][0]["cards"])
        self.assertEqual(old["views"][0]["title"], "Time of Use")

    def test_never_replace_user_modified_or_other_dashboards(self):
        edits = (
            lambda x: x.update(title="My solar dashboard"),
            lambda x: x["views"][0].update(title="My preferred view title"),
            lambda x: x["views"][0].update(type="sections"),
            lambda x: x["views"][0].update(cards=[{"type":"entities","entities":[]}]),
            lambda x: x["views"].append({"title":"Second","cards":[]}),
            lambda x: x["views"][0].update(path="some-other-view"),
        )
        for edit in edits:
            config = old_dashboard()
            edit(config)
            with self.subTest(config=config):
                self.assertIsNone(module.migrate_generated_view_title(config))

    def test_migration_is_idempotent(self):
        updated = module.migrate_generated_view_title(old_dashboard())
        self.assertIsNone(module.migrate_generated_view_title(updated))

    def test_generated_layout_uses_current_build_once(self):
        version = json.loads(FILE.with_name("manifest.json").read_text())["version"]
        current = "custom:saj-h2-control-v" + version.replace(".", "")
        for title in ("Time of Use", "SAJ H2 Control"):
            config = old_dashboard()
            config["views"][0]["title"] = title
            original = deepcopy(config)
            updated = module.migrate_generated_dashboard(config)
            self.assertEqual(config, original)
            self.assertEqual(updated, module.generated_dashboard())
            self.assertEqual(updated["views"][0]["cards"], [{"type": current}])
            self.assertEqual(updated["views"][0]["title"], "SAJ H2 Control")
            self.assertIsNone(module.migrate_generated_dashboard(updated))

    def test_previous_versioned_default_migrates_without_customizations(self):
        for version in ("0547", "0546", "0545", "0544", "0543", "0542", "0541", "0540", "0539", "0538", "0537", "0536", "0535", "0534", "0533", "0532", "0531", "0530", "0529", "0528"):
            with self.subTest(version=version):
                old = module.generated_dashboard()
                old["views"][0]["cards"] = [{"type": "custom:saj-h2-control-v" + version}]
                original = deepcopy(old)
                self.assertEqual(module.migrate_generated_dashboard(old), module.generated_dashboard())
                self.assertEqual(old, original)
                old["views"][0]["cards"][0]["name"] = "Custom"
                self.assertIsNone(module.migrate_generated_dashboard(old))

    def test_card_upgrade_skips_every_customization(self):
        for edit in (
            lambda x: x.update(background="blue"),
            lambda x: x["views"][0].update(icon="mdi:solar-power"),
            lambda x: x["views"][0].update(title="Personal energy"),
            lambda x: x["views"][0]["cards"][0].update(name="Custom"),
            lambda x: x["views"].append({"title": "Another view"}),
        ):
            for title in ("SAJ H2 Control", "Time of Use"):
                config = old_dashboard()
                config["views"][0]["title"] = title
                edit(config)
                original = deepcopy(config)
                self.assertIsNone(module.migrate_generated_dashboard(config))
                self.assertEqual(config, original)

    def test_malformed_configs_are_skipped(self):
        for data in (None, [], {}, {"title":"SAJ TOU Control"}, {"views":None}):
            with self.subTest(data=data):
                self.assertIsNone(module.migrate_generated_view_title(data))


if __name__ == "__main__":
    unittest.main()
