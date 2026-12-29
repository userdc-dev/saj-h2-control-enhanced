import asyncio
from datetime import datetime,timezone
import json
from pathlib import Path
import tempfile
import unittest

from test_solar_export_pilot import Device,Journal
import importlib.util,sys
_spec=importlib.util.spec_from_file_location('app_generation_trial',Path(__file__).resolve().parents[1]/'tools/commissioning/app_generation_trial.py')
_module=importlib.util.module_from_spec(_spec);sys.modules[_spec.name]=_module;_spec.loader.exec_module(_module)
from app_generation_trial import AppGenerationTrial
from solar_export_pilot import PilotError
from types import SimpleNamespace

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name);self.journal=Journal(root)
        self.capture=root/'capture';self.capture.mkdir();self.device=Device();self.tick=0
        async def snapshot(_):return ((tuple([0]*23),tuple([0]*21),SimpleNamespace(mode=0,fallback=1)),1,(91,9900,0),(5042,2018,65535,2100,1001,1001))
        async def sleep(_):self.tick+=60
        self.trial=AppGenerationTrial(self.journal,lambda *a,**k:self.device,snapshot,sleep,lambda:self.tick)
    async def prepare(self):
        guards=await self.trial.guards(self.device)
        words=await self.trial.read(self.device,0x3644,57)
        full={k:v for k,v in guards.items() if k not in ('soc_protection','power_protection','other_limit')}
        (self.capture/'baseline.json').write_text(json.dumps({'export_raw':[1100,0,0],'full_snapshot':full,'settings_words':words,
            'telemetry':{'pv_w':10000,'soc':100}}))
        (self.capture/'observations.jsonl').write_text(json.dumps({'at':datetime.now(timezone.utc).isoformat(),'export_raw':[505,0,1]})+'\n')
        self.device.words.update({0x365A:505,0x365C:1,0x3FFF:2})
        await self.trial.adopt('inverter',502,self.capture)
        (self.journal.directory/'watchdog-alive').touch()
    def test_adopts_existing_setting_without_activation_then_restores_only_two_words(self):
        async def run():
            await self.prepare();self.assertEqual(self.device.writes,[])
            result=await self.trial.watch()
            self.assertEqual(self.device.writes,[(0x365C,0),(0x365A,1100)])
            self.assertTrue(result['normal_operation_recovered'])
            self.assertEqual(self.device.words[0x3FFF],2)
        asyncio.run(run())
    def test_first_standby_stops_trial_without_repeated_trips(self):
        async def run():
            await self.prepare();self.device.words[0x4004]=0
            original=self.device.write_register
            async def write(address,value,device_id):
                result=await original(address,value,device_id)
                if address==0x365C and value==0:self.device.words[0x4004]=2
                return result
            self.device.write_register=write
            result=await self.trial.watch()
            self.assertEqual(result['early_stop_reason'],'inverter_left_running_state')
            self.assertEqual(len([v for k,v in self.journal.events if k=='sample' and v['phase']=='app_generation_limit']),1)
            self.assertEqual(self.device.writes,[(0x365C,0),(0x365A,1100)])
        asyncio.run(run())
    def test_app_adoption_never_authorizes_activation_or_unknown_target(self):
        async def run():
            await self.prepare()
            with self.assertRaises(PilotError):await self.trial.write(self.device,self.journal.load(),0x365C,1)
            record=self.journal.load();record['source']='different_source'
            with self.assertRaises(PilotError):await self.trial.write(self.device,record,0x365C,0,restoring=True)
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())
    def test_watchdog_recovers_adopted_trial_even_if_worker_never_started(self):
        async def run():
            await self.prepare();record=self.journal.load();record['restore_due']=0;self.journal.save(record)
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(self.device.writes,[(0x365C,0),(0x365A,1100)])
        asyncio.run(run())
    def test_foreign_export_edit_is_not_overwritten(self):
        async def run():
            await self.prepare();self.device.words[0x365A]=606
            with self.assertRaises(PilotError):await self.trial.watch()
            self.assertEqual(self.device.words[0x365A],606);self.assertEqual(self.device.writes,[])
        asyncio.run(run())

if __name__=='__main__':unittest.main()
