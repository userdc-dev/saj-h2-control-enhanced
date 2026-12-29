import asyncio
import importlib.util
import tempfile
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest

from test_solar_export_pilot import Device, Journal
for _name in ('production_ceiling_trial','stanus_export_trial','production_fc16_trial','production_long_trial'):
    if _name not in sys.modules:
        _spec=importlib.util.spec_from_file_location(_name,Path(__file__).resolve().parents[1]/'tools/commissioning'/(_name+'.py'))
        _module=importlib.util.module_from_spec(_spec)
        sys.modules[_name]=_module
        _spec.loader.exec_module(_module)
from production_long_trial import LongProductionTrial, CONFIRM, DURATION
from solar_export_pilot import PilotError

class DelayedDevice(Device):
    def __init__(self, clock):
        super().__init__()
        self.clock=clock
        self.active_at=None
        self.words[0x3650]=1100
        self.delay=420
        self.force_import=False
    def pv(self):
        if self.words[0x3650]==303 and self.clock()-self.active_at >= self.delay:
            return 3000
        return 5000 if self.clock()>=DURATION else 6000
    async def read_holding_registers(self,address,count,device_id):
        if address==0x4071:
            return SimpleNamespace(registers=[0,0,self.pv(),0,0,0,0,0,0],isError=lambda:False)
        if address==0x40A0:
            home=7000 if self.force_import and self.words[0x3650]==303 else 1000
            return SimpleNamespace(registers=[home]+[0]*12+[(home-self.pv())%65536],isError=lambda:False)
        if address==0x4049:
            return SimpleNamespace(registers=[self.pv()],isError=lambda:False)
        return await super().read_holding_registers(address,count,device_id)
    async def write_register(self,address,value,device_id):
        raise AssertionError('Expected FC16 only')
    async def write_registers(self,address,values,device_id):
        assert address==0x3650 and len(values)==1
        self.fc16_calls.append((address,list(values)))
        if values[0]==303:self.active_at=self.clock()
        return await Device.write_register(self,address,values[0],device_id)

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.journal=Journal(self.temp.name)
        self.tick=0.
        self.device=DelayedDevice(lambda:self.tick)
        async def snapshot(_):
            return ((tuple([0]*23),tuple([0]*21),SimpleNamespace(mode=0,fallback=1)),
                1,(91,9900,0),(5042,2018,65535,2100,1001,1001))
        async def sleep(seconds):self.tick+=seconds
        self.trial=LongProductionTrial(self.journal,lambda *a,**k:self.device,snapshot,sleep,lambda:self.tick)
    async def prepare(self):
        await self.trial.prepare('inverter',502)
        (Path(self.temp.name)/'watchdog-alive').touch()
    def test_full_twenty_minutes_survives_delayed_response_and_restores(self):
        async def run():
            await self.prepare()
            result=await self.trial.run(CONFIRM)
            active=[e for k,e in self.journal.events if k=='sample' and e['phase']=='long_ceiling']
            self.assertTrue(any(e['elapsed_seconds']>360 and e['pv_w']==3000 for e in active))
            self.assertEqual(result['observation_elapsed_seconds'],1200)
            self.assertTrue(result['full_window_observed'])
            self.assertEqual(self.device.fc16_calls,[(0x3650,[303]),(0x3650,[1100])])
            self.assertTrue(result['generation_recovered'])
            self.assertTrue(result['final_guards_unchanged'])
        asyncio.run(run())
    def test_short_window_confirmation_cannot_start_long_test(self):
        async def run():
            await self.prepare()
            with self.assertRaises(PilotError):await self.trial.run('TEST SINGLE WORD FC16 GRID PORT OUTPUT LIMIT AND RESTORE')
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())
    def test_import_budget_ends_early_and_restores(self):
        async def run():
            await self.prepare()
            self.device.force_import=True
            result=await self.trial.run(CONFIRM)
            self.assertFalse(result['full_window_observed'])
            self.assertEqual(result['early_stop_reason'],'small_import_energy_cutoff')
            self.assertEqual(self.device.words[0x3650],1100)
        asyncio.run(run())
    def test_lost_write_ack_does_not_repeat_and_restores(self):
        async def run():
            await self.prepare()
            self.device.fail=(0x3650,303)
            with self.assertRaises(TimeoutError):await self.trial.run(CONFIRM)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[303]),(0x3650,[1100])])
            self.assertEqual(self.journal.record['status'],'restored')
        asyncio.run(run())

if __name__=='__main__':unittest.main()
