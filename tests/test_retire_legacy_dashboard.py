"""Offline migration proves exact-only deletion and no recreation."""
import asyncio
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("retire", ROOT / "scripts/retire_legacy_dashboard.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
FIXTURE = ROOT / "tests/fixtures/legacy_frontend_setup.txt"


class RetireTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Path(self.temp.name)
        self.storage = self.config / ".storage"
        self.storage.mkdir()
        self.frontend = self.config / "custom_components/saj_h2_safe/frontend_setup.py"
        self.frontend.parent.mkdir(parents=True)
        self.frontend.write_bytes(FIXTURE.read_bytes())
        self.init = self.frontend.with_name("__init__.py")
        self.init.write_text("from .frontend_setup import async_ensure_dashboard\n")
        self.sensor = self.frontend.with_name("sensor.py")
        self.sensor.write_text("# preserve grid totals")
        self.other = self.storage / "core.entity_registry"
        self.other.write_text("keep entities exactly")
        self.history = self.config / "home-assistant_v2.db"
        self.history.write_bytes(b"history remains")
        self.forecast = self.storage / "saj_forecast"
        self.forecast.write_bytes(b"forecast learning remains")
        self.index = self.storage / "lovelace_dashboards"
        self.old = self.storage / "lovelace.saj_safe_monitor"
        self.tou = self.storage / "lovelace.saj_tou_control"
        self.records = [
            dict(id="other", url_path="unrelated", title="My dashboard"),
            dict(id="saj_safe_monitor", url_path=module.PATH, title="SAJ Energy",
                 icon="mdi:solar-power", show_in_sidebar=True, mode="storage", require_admin=False),
            dict(id="saj_tou_control", url_path=module.TOU, title="SAJ TOU Control", mode="storage"),
        ]
        self.write(self.index, {"items": self.records})
        self.write(self.old, {"config": module.EXPECTED})
        self.write(self.tou, {"config": {"title": "My TOU", "views": [{"cards": [{"type": "custom:saj-h2-control-v0529"}]}]}})

    def write(self, path, data):
        path.write_text(json.dumps({"key": path.name, "version": 1, "minor_version": 1, "data": data}))

    def files(self):
        return {p: p.read_bytes() for p in (self.index, self.old, self.tou, self.frontend,
                                             self.init, self.sensor, self.other, self.history, self.forecast)}

    def test_exact_removal_backup_and_idempotence(self):
        before = self.files()
        backup = module.retire(self.config)
        self.assertEqual(json.loads(self.index.read_text())["data"]["items"],
                         [self.records[0], self.records[2]])
        for path in before:
            if path not in (self.index, self.frontend):
                self.assertEqual(path.read_bytes(), before[path])
        for path in (self.index, self.frontend, self.old):
            self.assertEqual((backup / path.relative_to(self.config)).read_bytes(), before[path])

        # Invoke the actual replacement function in isolation on every restart/reload.
        import ast
        tree = ast.parse(self.frontend.read_text())
        fn = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef)
                  and n.name == "async_ensure_dashboard")
        namespace = {}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "<migration>", "exec"), namespace)
        for _ in range(3):
            self.assertIsNone(asyncio.run(namespace["async_ensure_dashboard"](object())))
        after = self.files()
        self.assertIsNone(module.retire(self.config))
        self.assertEqual(after, self.files())

    def test_crlf_legacy_function_remains_exactly_recognized(self):
        source = FIXTURE.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        self.frontend.write_bytes(source)
        replacement = module.patch_monitor(self.frontend)
        self.assertIn(b'Retired by SAJ H2 Control Enhanced', replacement)
        self.assertEqual(self.frontend.read_bytes(), source)

    def test_customized_dashboard_untouched(self):
        self.write(self.old, {"config": {"title": "My custom dashboard"}})
        before = self.files()
        with self.assertRaisesRegex(ValueError, "customized"):
            module.retire(self.config)
        self.assertEqual(before, self.files())

    def test_unknown_monitor_code_untouched(self):
        self.frontend.write_text(self.frontend.read_text().replace("Create once only", "Custom"))
        before = self.files()
        with self.assertRaisesRegex(ValueError, "Unknown/custom"):
            module.retire(self.config)
        self.assertEqual(before, self.files())

    def test_missing_tou_refuses(self):
        self.write(self.index, {"items": self.records[:2]})
        before = self.files()
        with self.assertRaisesRegex(ValueError, "TOU dashboard not confirmed"):
            module.retire(self.config)
        self.assertEqual(before, self.files())

    def test_bundled_monitor_no_frontend(self):
        self.frontend.unlink()
        self.init.write_text("# read-only monitor")
        module.retire(self.config)
        self.assertFalse(self.frontend.exists())
        self.assertEqual(json.loads(self.index.read_text())["data"]["items"], [self.records[0], self.records[2]])

    def test_old_dashboard_absent_prevents_recreation(self):
        self.write(self.index, {"items": [self.records[0], self.records[2]]})
        before = self.index.read_bytes()
        self.assertIsNotNone(module.retire(self.config))
        self.assertEqual(self.index.read_bytes(), before)
        self.assertIsNone(module.retire(self.config))


if __name__ == "__main__":
    unittest.main()
