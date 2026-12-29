"""Provider-neutral discovery, stable identifiers and sensors; no HA/network."""
import ast
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import unittest

from test_schedule_transaction import load

api = load('automation_interface')
protocol = load('tou_protocol')


class CoordinatorBase:
    def __init__(self, coordinator): self.coordinator = coordinator


class SensorBase: pass


class AutomationInterfaceTests(unittest.TestCase):
    def setUp(self):
        self.action = dict(status='completed', direction='discharge', duration_minutes=5,
            delay_minutes=0, start_local='2026-12-26T23:10:00+10:30',
            end_local='2026-12-26T23:15:00+10:30', exact_restoration=True)
        config = protocol.decode_config(tuple([0, 1]+[0]*21),
            tuple([(20<<8)|15,(20<<8)|20,(16<<8)|100]+[0]*18), 0, 1)
        self.coordinator = SimpleNamespace(entry=SimpleNamespace(entry_id='stable-entry'),
            last_update_success=True, data=dict(config=config, timestamp=datetime.now(timezone.utc),
                tou_export_permission=1),
            vpp_dispatch=SimpleNamespace(trusted=True,status=lambda:dict(self.action)))

    def sensor(self, role):
        tree=ast.parse(Path('custom_components/saj_h2_control_enhanced/sensor.py').read_text())
        node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SajAutomationSensor')
        scope={name:getattr(api,name) for name in ('DOMAIN','API_VERSION','AUTOMATION_ENTITIES',
            'automation_unique_id','action_snapshot','settings_snapshot','restoration_state','planned_timestamp','export_control_snapshot')}
        scope.update(CoordinatorEntity=CoordinatorBase,SensorEntity=SensorBase,
            SensorDeviceClass=SimpleNamespace(TIMESTAMP='timestamp'))
        exec(compile(ast.Module(body=[node],type_ignores=[]),'sensor.py','exec'),scope)
        return scope['SajAutomationSensor'](self.coordinator,role)

    def test_identifiers_are_versioned_separately_from_user_names(self):
        self.assertEqual(api.API_VERSION,1)
        self.assertEqual(api.automation_unique_id('stable-entry','action_status'),
                         'stable-entry_automation_action_status')
        self.assertEqual(len({api.automation_unique_id('stable-entry',r) for r in api.AUTOMATION_ENTITIES}),10)
        with self.assertRaises(ValueError):api.automation_unique_id('stable-entry','unknown')

    def test_discovery_uses_actual_registry_ids_and_missing_ids_stay_none(self):
        calls=[]
        def lookup(domain,platform,unique):
            calls.append((domain,platform,unique))
            return 'sensor.my_renamed_action' if unique.endswith('_automation_action_status') else None
        contract=api.interface_contract(self.coordinator,lookup)
        self.assertEqual(contract['entities']['automation']['action_status'],'sensor.my_renamed_action')
        self.assertIsNone(contract['entities']['telemetry']['battery_power'])
        self.assertTrue(all(domain=='sensor' and platform==api.DOMAIN for domain,platform,_ in calls))
        self.assertIs(contract['write_sent'],False)
        self.assertFalse(contract['capabilities']['automatic_price_dispatch_enabled'])
        self.assertTrue(contract['capabilities']['noninteractive_service_calls'])
        self.assertFalse(contract['capabilities']['site_export_limit_control'])
        self.assertFalse(contract['capabilities']['pv_curtailment_control'])
        self.assertEqual(contract['last_export_inspection']['status'],'not_verified')
        self.assertEqual(self.sensor('export_control').native_value,'not_verified')
        self.coordinator.export_control_inspection={'status':'readable_unverified','raw':{'mode_0x365c':0}}
        copied=api.export_control_snapshot(self.coordinator)
        copied['raw']['mode_0x365c']=3
        self.assertEqual(self.coordinator.export_control_inspection['raw']['mode_0x365c'],0)

    def test_all_fourteen_settings_include_enabled_flags_and_numbers(self):
        settings=api.settings_snapshot(self.coordinator)
        self.assertEqual(len(settings['charge']['slots']),7)
        self.assertEqual(len(settings['discharge']['slots']),7)
        slot=settings['discharge']['slots'][0]
        self.assertIs(slot['enabled'],True)
        self.assertEqual(slot['power_percent_raw'],100)
        self.assertEqual(slot['power_watts_saj_display'],9900)
        self.assertFalse(settings['charge']['slots'][0]['enabled'])

    def test_failed_read_never_presents_cached_settings_as_current(self):
        self.coordinator.last_update_success=False
        self.assertIsNone(api.settings_snapshot(self.coordinator))
        self.assertFalse(self.sensor('tou_settings').available)
        sensor=self.sensor('action_status')
        self.assertTrue(sensor.available)
        self.assertEqual(sensor.native_value,'completed')
        self.assertIs(sensor.extra_state_attributes['readback_available'],False)

    def test_sensor_types_and_unique_ids(self):
        self.assertEqual(self.sensor('interface').native_value,'v1')
        self.assertEqual(self.sensor('action_duration').native_value,5)
        self.assertEqual(self.sensor('action_duration')._attr_native_unit_of_measurement,'min')
        timestamp=self.sensor('action_start')
        self.assertEqual(timestamp._attr_device_class,'timestamp')
        self.assertEqual(timestamp.native_value.tzinfo,timezone.utc)
        self.assertEqual(timestamp._attr_unique_id,'stable-entry_automation_action_start')
        self.assertEqual(self.sensor('tou_settings').native_value,1)

    def test_untrusted_journal_is_not_reported_as_normal_completion(self):
        self.coordinator.vpp_dispatch.trusted=False
        self.assertEqual(api.action_snapshot(self.coordinator)['status'],'review')
        self.assertEqual(self.sensor('restoration_status').native_value,'needs_attention')

    def test_restoration_does_not_invent_verification_for_legacy_results(self):
        self.assertEqual(api.restoration_state(self.action),'restored')
        self.assertEqual(api.restoration_state(dict(status='completed')),'completed_recorded')
        self.assertEqual(api.restoration_state(dict(status='running')),'pending')
        self.assertEqual(api.restoration_state(dict(status='waiting')),'not_started')
        self.assertEqual(api.restoration_state(dict(status='stopped_with_changes')),'external_changes_kept')

    def test_timestamps_require_timezone(self):
        for invalid in (None,'not-a-date','2026-12-26T14:00:00'):
            self.assertIsNone(api.planned_timestamp(invalid))
        self.assertEqual(api.planned_timestamp('2026-12-26T23:10:00+10:30').hour,12)

    def test_signed_price_conversion_preserves_basis_and_units(self):
        self.assertAlmostEqual(api.normalize_price(-100,'AUD/MWh'),-.1)
        self.assertAlmostEqual(api.normalize_price(-10,'c/kWh'),-.1)
        self.assertAlmostEqual(api.normalize_price(.25,'AUD/kWh'),.25)
        for value,unit in ((True,'AUD/kWh'),('-.1','AUD/kWh'),(float('nan'),'AUD/kWh'),
                           (float('inf'),'AUD/kWh'),(10**1000,'AUD/kWh'),(5,'unknown')):
            with self.assertRaises(ValueError):api.normalize_price(value,unit)

    def test_discovery_action_has_no_refresh_or_write_path(self):
        tree=ast.parse(Path('custom_components/saj_h2_control_enhanced/__init__.py').read_text())
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.AsyncFunctionDef) and n.name=='get_automation_interface')
        self.assertFalse(any(isinstance(n,ast.Await) for n in ast.walk(node)))
        self.assertNotIn('write_register',ast.unparse(node))
        self.assertNotIn('async_refresh',ast.unparse(node))


if __name__=='__main__':unittest.main()
