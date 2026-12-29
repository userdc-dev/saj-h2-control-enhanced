"""Offline SajEditableForecast runtime smoke with fake HA, no network/inverter."""
from __future__ import annotations

import ast
import asyncio
from datetime import datetime, timedelta, timezone
import importlib.util
import logging
from pathlib import Path
from types import SimpleNamespace
import unittest
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]/"custom_components"/"saj_h2_control_enhanced"
spec=importlib.util.spec_from_file_location("calibration_mock",ROOT/"forecast_calibration.py")
CAL=importlib.util.module_from_spec(spec)
spec.loader.exec_module(CAL)
SRC=(ROOT/"forecast.py").read_text()


class FakeCoordinator:
    def __init__(self,hass,logger,name,update_interval=None):
        self.hass=hass
        self.data={}
        self.last_update_success=True
    def async_set_updated_data(self,value):
        self.data=value
    def async_update_listeners(self):
        self.listener_updates=getattr(self,'listener_updates',0)+1


class FakeStore:
    saved={}
    def __init__(self,hass,version,key):
        self.key=key
    async def async_load(self):
        return self.saved.get(self.key)
    async def async_save(self,value):
        import copy
        self.saved[self.key]=copy.deepcopy(value)


def forecast_scope():
    parsed=ast.parse(SRC)
    nodes=[n for n in parsed.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))]
    scope={
        "__name__":"forecast_fake",
        "DataUpdateCoordinator":FakeCoordinator,
        "Store":FakeStore,
        "asyncio":asyncio,"UpdateFailed":RuntimeError,"async_get_clientsession":lambda _:None,
        "_LOGGER":logging.getLogger("forecast_fake"),
        "datetime":datetime,"timedelta":timedelta,"timezone":timezone,
        "ZoneInfo":ZoneInfo,
        "DEFAULT_GROUPS":[
            {"count":10,"watts":400,"azimuth":0,"tilt":25}],
        "DEFAULT_EFFICIENCY":100,
        "DEFAULT_AC_LIMIT":10.0,
        "HISTORY_LOOKBACK_DAYS":180,
        "HISTORY_AUTO_RECHECK_DAYS":7,
        "eligible_samples":CAL.eligible_samples,
        "score_history":CAL.score_history,
        "evaluate_issued_forecasts":CAL.evaluate_issued_forecasts,
        "stats_by_hour":CAL.stats_by_hour,
        "factor_for":CAL.factor_for,
        "season":CAL.season,
        "finite":CAL.finite,
        "timestamp":CAL.timestamp,
    }
    exec(compile(ast.fix_missing_locations(ast.Module(nodes,[])),
                 "forecast.py","exec"),scope)
    return scope


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        FakeStore.saved.clear()
        self.scope=forecast_scope()
        group={"count":10,"watts":400,"azimuth":0,"tilt":25}
        entry=SimpleNamespace(entry_id="test_001",options={
            "forecast_groups":[group],
            "forecast_efficiency":100,
            "forecast_ac_limit_kw":10,
            "forecast_configured":True
        })
        self.entry=entry
        self.hass=SimpleNamespace(
            config=SimpleNamespace(time_zone="Australia/Adelaide",
                                   latitude=-34.8,longitude=138.5),
            async_create_task=lambda coro:coro.close()
        )
        self.forecast=self.scope["SajEditableForecast"](self.hass,entry)

    def _good_rows(self):
        anchor=int(datetime(2026,6,1,tzinfo=timezone.utc).timestamp())
        stamps=[anchor+day*86400+hour*3600
                for day in range(20) for hour in (0,1,2,3)]
        pv=[{"start":t,"mean":3400} for t in stamps]
        soc=[{"start":t,"max":70} for t in stamps]
        archive=[{t:(1000,10) for t in stamps}]
        return pv,soc,archive

    def test_backfill_persists_only_if_holdout_improves(self):
        async def run():
            pv,soc,weather=self._good_rows()
            async def stats(_days):
                return pv,soc,"sensor.saj_h2_safe_monitor_total_solar_power"
            async def archives(_start,_end,_groups):
                return weather
            self.forecast._recorder_stats=stats
            self.forecast._archive_weather=archives
            result=await self.forecast.async_backfill_history(180,force=True)
            self.assertTrue(result["approved"])
            self.assertGreater(result["eligible_hours"],28)
            self.assertTrue(self.forecast.seasonal_factors)
            self.assertGreater(
                self.forecast._hour_factor(pv[0]["start"]),.65)
            self.assertLess(
                self.forecast._hour_factor(pv[0]["start"]),1)
            self.assertIn("seasonal_factors",next(iter(FakeStore.saved.values())))
            skipped=await self.forecast.async_backfill_history(180,force=False)
            self.assertEqual(skipped["status"],"Recently scanned")
            fresh=self.scope["SajEditableForecast"](self.hass,self.entry)
            await fresh.async_load_learning()
            self.assertEqual(fresh.seasonal_factors,self.forecast.seasonal_factors)
            self.assertTrue(fresh.history_calibration["approved"])
        asyncio.run(run())

    def test_lacking_soc_history_does_not_activate_bias(self):
        async def run():
            pv,soc,weather=self._good_rows()
            async def stats(_days):
                return pv,[],"sensor.test_solar"
            self.forecast._recorder_stats=stats
            self.forecast._archive_weather=lambda *args:None
            result=await self.forecast.async_backfill_history(180,force=True)
            self.assertFalse(result["approved"])
            self.assertEqual(self.forecast.seasonal_factors,{})
            self.assertEqual(self.forecast.history_calibration["soc_stat_hours"],0)
            self.assertEqual(self.forecast._hour_factor(pv[0]["start"]),1.0)
        asyncio.run(run())

    def test_bad_days_rejected_without_forecast_or_modbus_changes(self):
        async def run():
            with self.assertRaises(ValueError):
                await self.forecast.async_backfill_history(400,force=True)
            self.assertNotIn("write_register",SRC)
            self.assertNotIn("AsyncModbusTcpClient",SRC)
        asyncio.run(run())

    def test_weather_failure_keeps_learning_and_publishes_it_without_fake_forecast(self):
        async def run():
            settings=self.scope['settings_for'](self.entry)
            groups,eff,limit=self.scope['validate_settings'](settings['groups'],settings['efficiency'],settings['ac_limit_kw'])
            self.forecast._learning_settings_key=str((str(groups),eff,limit))
            self.forecast.learned_hours=51
            self.forecast.factors={'7':.9};self.forecast.seasonal_factors={'summer:7':.81}
            self.forecast.history_calibration={'approved':True,'status':'Validated calibration applied'}
            self.forecast.issued_predictions=[{'target_date':'2026-12-28'}]
            self.forecast.issued_scores={'days_scored':35,'mae_kwh':8.97}
            async def offline(*args):raise OSError('Could not contact DNS servers')
            self.forecast._group_weather=offline
            with self.assertRaisesRegex(RuntimeError,'DNS'):
                await self.forecast._async_update_data()
            self.forecast.last_update_success=False
            self.forecast._publish_learning()
            learning=self.forecast.learning_snapshot()
            self.assertEqual(learning['clear_sky_hours'],51)
            self.assertTrue(learning['historical']['approved'])
            self.assertEqual(learning['issued_forecast_accuracy']['days_scored'],35)
            self.assertEqual(self.forecast.issued_predictions,[{'target_date':'2026-12-28'}])
            self.assertEqual(self.forecast.data,{})
            self.assertFalse(self.forecast.last_update_success)
            self.assertEqual(self.forecast.listener_updates,1)
            self.assertIn('DNS',self.forecast.weather_error)
        asyncio.run(run())

    def test_failed_or_incomplete_rescan_does_not_erase_validated_model(self):
        async def run():
            self.forecast.history_calibration={'approved':True,'status':'Validated calibration applied','improvement_percent':22.3}
            self.forecast.seasonal_factors={'summer:7':.81}
            self.forecast.learned_hours=51;self.forecast.issued_scores={'days_scored':35}
            self.forecast.history_last_run='2026-12-19T00:00:00+00:00'
            pv,soc,weather=self._good_rows()
            async def stats(_):return pv,soc,'sensor.test'
            async def no_weather(*_):raise OSError('Archive DNS unavailable')
            self.forecast._recorder_stats=stats;self.forecast._archive_weather=no_weather
            result=await self.forecast.async_backfill_history(180,force=True)
            self.assertEqual(result['status'],'History scan unavailable')
            self.assertEqual(self.forecast.seasonal_factors,{'summer:7':.81})
            self.assertEqual(self.forecast.issued_scores,{'days_scored':35})
            self.assertEqual(self.forecast.history_calibration['improvement_percent'],22.3)
            async def empty_stats(_):return [],[],'Recorder not ready'
            self.forecast._recorder_stats=empty_stats
            result=await self.forecast.async_backfill_history(180,force=True)
            self.assertTrue(result['retained_previous'])
            self.assertEqual(self.forecast.seasonal_factors,{'summer:7':.81})
            self.assertEqual(self.forecast.learned_hours,51)
            self.assertEqual(self.forecast.history_last_run,'2026-12-19T00:00:00+00:00')
        asyncio.run(run())

    def test_sensor_keeps_discovery_and_saved_learning_visible_when_weather_fails(self):
        # HA's Entity.__async_calculate_state publishes extra attributes ONLY
        # when entity.available is true. Test that boundary, not just the
        # coordinator snapshot (which missed the actual v0.5.46 regression).
        tree=ast.parse((ROOT/'sensor.py').read_text())
        node=next(n for n in tree.body if isinstance(n,ast.ClassDef)
                  and n.name=='SajEditableForecastSensor')
        class CoordinatorEntity:
            def __init__(self,coordinator):self.coordinator=coordinator
            @property
            def available(self):return self.coordinator.last_update_success
        scope={'CoordinatorEntity':CoordinatorEntity,'SensorEntity':type('SensorEntity',(),{}),
               'DOMAIN':'saj_h2_control_enhanced'}
        # Resolve the local settings import without importing Home Assistant.
        for child in ast.walk(node):
            if isinstance(child,ast.FunctionDef):
                child.body=[n for n in child.body if not isinstance(n,ast.ImportFrom)]
        scope['settings_for']=self.scope['settings_for']
        exec(compile(ast.fix_missing_locations(ast.Module([node],[])),'sensor.py','exec'),scope)
        self.forecast.last_update_success=False
        self.forecast.weather_error='DNS unavailable'
        self.forecast.learned_hours=51
        self.forecast.history_calibration={'approved':True,'status':'Validated calibration applied'}
        sensor=scope['SajEditableForecastSensor'](self.forecast)
        published=sensor.extra_state_attributes if sensor.available else {}
        self.assertTrue(sensor.available)
        self.assertIsNone(sensor.native_value)
        self.assertEqual(published['saj_tou_role'],'editable_forecast')
        self.assertEqual(published['learning']['clear_sky_hours'],51)
        self.assertTrue(published['learning']['historical']['approved'])
        self.assertFalse(published['weather_available'])
        self.assertFalse(published['forecast_data_available'])
        self.assertTrue(published['settings']['configured'])


if __name__=="__main__":
    unittest.main()
