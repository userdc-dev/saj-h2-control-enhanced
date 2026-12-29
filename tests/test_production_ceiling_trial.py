import asyncio,tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from test_solar_export_pilot import Device,Journal
import importlib.util,sys
_spec=importlib.util.spec_from_file_location('production_ceiling_trial',Path(__file__).resolve().parents[1]/'tools/commissioning/production_ceiling_trial.py')
_module=importlib.util.module_from_spec(_spec);sys.modules[_spec.name]=_module;_spec.loader.exec_module(_module)
from production_ceiling_trial import ProductionCeilingTrial,CONFIRM
from solar_export_pilot import PilotError

class CeilingDevice(Device):
    def __init__(self):super().__init__();self.words[0x3650]=1100
    async def read_holding_registers(self,address,count,device_id):
        pv=3000 if self.words[0x3650]==303 else 10000
        if address==0x4071:return SimpleNamespace(registers=[0,0,pv,0,0,0,0,0,0],isError=lambda:False)
        if address==0x40A0:return SimpleNamespace(registers=[6000]+[0]*12+[(6000-pv)%65536],isError=lambda:False)
        return await super().read_holding_registers(address,count,device_id)

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.journal=Journal(self.temp.name);self.device=CeilingDevice();self.tick=0
        async def snapshot(_):return ((tuple([0]*23),tuple([0]*21),SimpleNamespace(mode=0,fallback=1)),1,(91,9900,0),(5042,2018,65535,2100,1001,1001))
        async def sleep(_):self.tick+=5
        self.trial=ProductionCeilingTrial(self.journal,lambda *a,**k:self.device,snapshot,sleep,lambda:self.tick)
    async def prepare(self):
        await self.trial.prepare('inverter',502);(self.journal.directory/'watchdog-alive').touch()
    def test_only_lowered_ceiling_and_exact_restore_with_early_end(self):
        async def run():
            await self.prepare();result=await self.trial.run(CONFIRM)
            self.assertEqual(self.device.writes,[(0x3650,303),(0x3650,1100)])
            self.assertTrue(result['generation_recovered']);self.assertTrue(result['final_guards_unchanged'])
            self.assertLess(result['measured_import_kwh'],.03)
            self.assertEqual(self.device.words[0x365C],0)
        asyncio.run(run())
    def test_lost_activation_ack_is_undone_without_resend(self):
        async def run():
            await self.prepare();self.device.fail=(0x3650,303)
            with self.assertRaises(TimeoutError):await self.trial.run(CONFIRM)
            self.assertEqual(self.device.writes,[(0x3650,303),(0x3650,1100)])
            self.assertEqual(self.journal.record['status'],'restored')
        asyncio.run(run())
    def test_foreign_ceiling_edit_is_preserved(self):
        async def run():
            await self.prepare();record=self.journal.load();record['status']='running';record['current_cap']=303
            self.device.words[0x3650]=606
            with self.assertRaises(PilotError):await self.trial.cleanup(record)
            self.assertEqual(self.device.writes,[]);self.assertEqual(self.device.words[0x3650],606)
        asyncio.run(run())
    def test_expired_worker_watchdog_restores_ceiling(self):
        async def run():
            await self.prepare();record=self.journal.load();record.update(status='running',current_cap=303,restore_due=0)
            self.journal.save(record);self.device.words[0x3650]=303
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(self.device.writes,[(0x3650,1100)])
            self.assertEqual(await self.trial.recover(),0)
        asyncio.run(run())
    def test_other_power_word_change_blocks_activation(self):
        async def run():
            await self.prepare();self.device.words[0x364D]=500
            with self.assertRaises(PilotError):await self.trial.run(CONFIRM)
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())
    def test_arbitrary_ceiling_value_is_blocked(self):
        async def run():
            await self.prepare()
            with self.assertRaises(PilotError):await self.trial.write_cap(self.device,self.journal.load(),750)
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())

if __name__=='__main__':unittest.main()
