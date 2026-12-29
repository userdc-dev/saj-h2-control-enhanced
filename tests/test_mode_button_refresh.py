"""A mode click must await a real coordinator scan before showing live state."""
import ast
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import unittest

FILE=Path(__file__).resolve().parents[1]/'custom_components/saj_h2_control_enhanced/__init__.py'
tree=ast.parse(FILE.read_text())
setup=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='async_setup')
handler=next(n for n in setup.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='preview_mode_change')


class ModeButtonRefreshTests(unittest.TestCase):
    def test_click_awaits_scan_and_failed_scan_never_accepts_cached_state(self):
        async def run():
            lock=asyncio.Lock()
            class Coordinator:
                last_update_success=True
                data=None
                fail=False
                scans=0
                async def async_request_refresh(self):
                    raise AssertionError('Debounced refresh must not be used')
                async def async_refresh(self):
                    self.scans+=1
                    self.assert_locked=lock.locked()
                    self.last_update_success=not self.fail
                    self.data={'timestamp':datetime.now(timezone.utc),'tou_export_permission':0,
                        'config':SimpleNamespace(mode=0,fallback=1,charge_mask=0,discharge_mask=1,
                            charge_slots=[SimpleNamespace(enabled=False)]*7,
                            discharge_slots=[SimpleNamespace(enabled=True)]+[SimpleNamespace(enabled=False)]*6)}
            coordinator=Coordinator()
            entry=SimpleNamespace(entry_id='h2',runtime_data=coordinator)
            scope={'hass':SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda domain:[entry])),
                   'pilot_lock':lock,'vol':SimpleNamespace(Invalid=ValueError),'DOMAIN':'test'}
            exec(compile(ast.fix_missing_locations(ast.Module(body=[handler],type_ignores=[])),str(FILE),'exec'),scope)
            call=SimpleNamespace(data={'target_mode':'time_of_use','entry_id':'h2'})
            result=await scope['preview_mode_change'](call)
            self.assertEqual(coordinator.scans,1)
            self.assertTrue(coordinator.assert_locked)
            self.assertFalse(lock.locked())
            self.assertEqual(result['inverter_mode_raw'],0)
            self.assertTrue(result['change_needed'])
            self.assertIs(result['write_sent'],False)
            self.assertEqual(result['tou_export_permission_raw'],0)
            coordinator.fail=True
            with self.assertRaisesRegex(ValueError,'failed'):
                await scope['preview_mode_change'](call)
            self.assertEqual(coordinator.scans,2)
        asyncio.run(run())
