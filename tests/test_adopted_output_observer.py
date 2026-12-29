import asyncio,json,tempfile,time
import importlib.util,sys
from datetime import datetime,timezone
from pathlib import Path
from types import SimpleNamespace
import unittest

from test_solar_export_pilot import Device,Journal
for _name in ('production_ceiling_trial','stanus_export_trial','production_fc16_trial','adopted_output_observer'):
    if _name not in sys.modules:
        _spec=importlib.util.spec_from_file_location(_name,Path(__file__).resolve().parents[1]/'tools/commissioning'/(_name+'.py'))
        _module=importlib.util.module_from_spec(_spec);sys.modules[_name]=_module;_spec.loader.exec_module(_module)
from adopted_output_observer import AdoptedOutputObserver,CONFIRM
from solar_export_pilot import PilotError

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        (self.base/'trial').mkdir();(self.base/'original').mkdir()
        self.journal=Journal(self.base/'trial')
        self.device=Device();self.device.words[0x3650]=1100
        self.tick=0.
        self.saved_epoch=time.time()-600
        async def snapshot(_):
            return ((tuple([0]*23),tuple([0]*21),SimpleNamespace(mode=0,fallback=1)),
                    1,(91,9900,0),(5042,2018,65535,2100,1001,1001))
        async def sleep(seconds):self.tick+=seconds
        self.trial=AdoptedOutputObserver(self.journal,lambda *a,**k:self.device,snapshot,
            sleep,lambda:self.tick,wall_time=lambda:self.saved_epoch+600+self.tick)
    async def adopt(self):
        baseline=await self.trial.guards(self.device)
        (self.base/'original/journal.json').write_text(json.dumps({'baseline':baseline}))
        self.device.words[0x3650]=303
        saved=datetime.fromtimestamp(self.saved_epoch,timezone.utc).isoformat()
        await self.trial.adopt('inverter',502,self.base/'original',saved)
        (self.journal.directory/'watchdog-alive').touch()
    def test_observes_to_owner_save_deadline_without_activation_and_restores_once(self):
        async def run():
            await self.adopt()
            self.assertEqual(self.device.writes,[])
            result=await self.trial.watch(CONFIRM)
            self.assertTrue(result['save_based_deadline_reached'])
            self.assertEqual(self.device.fc16_calls,[(0x3650,[1100])])
            self.assertFalse(result['activation_attempted'])
            self.assertTrue(result['normal_operation_recovered'])
        asyncio.run(run())
    def test_any_activation_write_is_blocked(self):
        async def run():
            await self.adopt()
            with self.assertRaises(PilotError):await self.trial.write_cap(self.device,self.journal.load(),303)
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())
    def test_watchdog_restores_owner_setting_once(self):
        async def run():
            await self.adopt()
            record=self.journal.load();record['restore_due']=0;self.journal.save(record)
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[1100])])
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(len(self.device.fc16_calls),1)
        asyncio.run(run())
    def test_foreign_output_edit_is_preserved(self):
        async def run():
            await self.adopt();self.device.words[0x3650]=500
            with self.assertRaises(PilotError):await self.trial.cleanup(self.journal.load())
            self.assertEqual(self.device.words[0x3650],500)
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())
    def test_released_owner_control_cannot_be_recovered_into_a_restore(self):
        async def run():
            await self.adopt()
            record=self.journal.load();record['status']='external_change_preserved';self.journal.save(record)
            self.device.words[0x3650]=303
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())

if __name__=='__main__':unittest.main()
