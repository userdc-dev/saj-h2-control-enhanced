import asyncio
from contextlib import nullcontext
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import sys
import time
from types import SimpleNamespace
import unittest

_spec=importlib.util.spec_from_file_location('solar_export_pilot',
    Path(__file__).resolve().parents[1]/'tools/commissioning/solar_export_pilot.py')
_pilot=importlib.util.module_from_spec(_spec)
sys.modules[_spec.name]=_pilot
_spec.loader.exec_module(_pilot)
from solar_export_pilot import Pilot, PilotError, CONFIRM, CONFIRM_SIX, CONFIRM_THREE, CONFIRM_THREE_FC16, BASE_EXPORT, validate_sun


class Journal:
    def __init__(self,directory):
        self.directory=Path(directory);self.path=self.directory/'journal.json'
        self.record=None;self.events=[]
    def lock(self):return nullcontext()
    def save(self,record):
        self.record=copy.deepcopy(record);self.path.write_text(json.dumps(record))
    def load(self):return copy.deepcopy(self.record)
    def log(self,kind,**values):self.events.append((kind,values))


class Device:
    def __init__(self):
        self.words={0x365A:1100,0x365B:0,0x365C:0,0x4004:2,0x406F:10000}
        self.writes=[];self.fc16_calls=[];self.fail=None;self.apply_failed=True;self.change_guards=False
    async def connect(self):return True
    def close(self):pass
    async def read_holding_registers(self,address,count,device_id):
        if address==0x4071:
            values=[0,0,2000 if self.words[0x365C]==1 else 10000,0,0,0,0,0,0]
        elif address==0x40A0:
            values=[2000]+[0]*12+[0 if self.words[0x365C]==1 else 65536-8000]
        else:values=[self.words.get(i,0) for i in range(address,address+count)]
        return SimpleNamespace(registers=values,isError=lambda:False)
    async def write_register(self,address,value,device_id):
        self.writes.append((address,value))
        if self.fail==(address,value):
            self.fail=None
            if self.apply_failed:self.words[address]=value
            raise TimeoutError('ACK lost')
        self.words[address]=value
        if self.change_guards and address==0x365A and value==0:self.words[0x3644]=20
        return SimpleNamespace(isError=lambda:False)
    async def write_registers(self,address,values,device_id):
        assert len(values)==1
        self.fc16_calls.append((address,list(values)))
        return await self.write_register(address,values[0],device_id)


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.journal=Journal(self.temp.name);self.device=Device();self.tick=0
        async def snapshot(client):
            return ((tuple([0]*23),tuple([0]*21),SimpleNamespace(mode=0,fallback=1)),
                    1,(91,9900,0),(5042,2018,65535,2100,1001,1001))
        async def sleep(_):self.tick+=60
        self.pilot=Pilot(self.journal,lambda *a,**k:self.device,snapshot,sleep,lambda:self.tick)
    async def prepare(self):
        await self.pilot.prepare('inverter',502)
        (self.journal.directory/'watchdog-alive').touch()
    def run_async(self,coro):return asyncio.run(coro)
    def test_full_trial_restores_two_words_in_safe_order(self):
        async def run():
            await self.prepare();await self.pilot.run(CONFIRM)
            self.assertEqual(self.device.writes,[(0x365A,0),(0x365C,1),(0x365C,0),(0x365A,1100)])
            self.assertEqual(self.journal.record['status'],'restored')
            self.assertTrue(self.journal.record['guards_unchanged'])
        self.run_async(run())
    def test_no_watchdog_blocks_without_writes(self):
        async def run():
            await self.pilot.prepare('inverter',502)
            with self.assertRaisesRegex(PilotError,'watchdog'):await self.pilot.run(CONFIRM)
            self.assertEqual(self.device.writes,[])
        self.run_async(run())
    def test_three_kw_candidate_is_separate_bounded_target_and_exact_restore(self):
        async def run():
            await self.pilot.prepare('inverter',502,target_raw=303)
            (self.journal.directory/'watchdog-alive').touch()
            with self.assertRaises(PilotError):await self.pilot.run(CONFIRM_SIX,duration=360)
            self.assertEqual(self.device.writes,[])
            await self.pilot.run(CONFIRM_THREE,duration=360)
            self.assertEqual(self.device.writes,[(0x365A,303),(0x365C,1),(0x365C,0),(0x365A,1100)])
            self.assertEqual(self.journal.record['status'],'restored')
        self.run_async(run())
    def test_six_minute_trial_is_bounded_and_requires_its_specific_authorization(self):
        async def run():
            await self.prepare()
            with self.assertRaises(PilotError):await self.pilot.run(CONFIRM,duration=360)
            with self.assertRaises(PilotError):await self.pilot.run(CONFIRM_SIX,duration=600)
            self.assertEqual(self.device.writes,[])
            await self.pilot.run(CONFIRM_SIX,duration=360)
            self.assertEqual(self.journal.record['status'],'restored')
            self.assertEqual(len([v for k,v in self.journal.events if k=='sample' and v['phase']=='limited']),6)
        self.run_async(run())
    def test_fc16_comparison_writes_one_word_only_with_matching_confirmation(self):
        async def run():
            await self.pilot.prepare('inverter',502,target_raw=303,function_code=16)
            (self.journal.directory/'watchdog-alive').touch()
            with self.assertRaises(PilotError):await self.pilot.run(CONFIRM_THREE,duration=360)
            self.assertEqual(self.device.writes,[])
            await self.pilot.run(CONFIRM_THREE_FC16,duration=360)
            self.assertEqual(self.device.fc16_calls,[(0x365A,[303]),(0x365C,[1]),(0x365C,[0]),(0x365A,[1100])])
            self.assertEqual(self.journal.record['status'],'restored')
        self.run_async(run())
    def test_activation_ack_loss_applied_is_restored_without_retry(self):
        async def run():
            await self.prepare();self.device.fail=(0x365C,1)
            with self.assertRaises(TimeoutError):await self.pilot.run(CONFIRM)
            self.assertEqual(self.device.writes,[(0x365A,0),(0x365C,1),(0x365C,0),(0x365A,1100)])
            self.assertEqual(self.journal.record['status'],'restored')
        self.run_async(run())
    def test_pre_activation_ack_loss_restores_only_if_applied(self):
        async def run():
            await self.prepare();self.device.fail=(0x365A,0)
            with self.assertRaises(TimeoutError):await self.pilot.run(CONFIRM)
            self.assertEqual(self.device.writes,[(0x365A,0),(0x365A,1100)])
            self.assertEqual(self.journal.record['status'],'restored')
        self.run_async(run())
    def test_unapplied_lost_ack_is_not_resent(self):
        async def run():
            await self.prepare();self.device.fail=(0x365A,0);self.device.apply_failed=False
            with self.assertRaises(TimeoutError):await self.pilot.run(CONFIRM)
            self.assertEqual(self.device.writes,[(0x365A,0)])
            self.assertEqual(self.journal.record['status'],'restored')
        self.run_async(run())
    def test_foreign_export_settings_preserved(self):
        async def run():
            await self.prepare();record=self.journal.load();record['status']='running';record['current']=[0,0,1]
            self.device.words.update({0x365A:500,0x365C:1})
            with self.assertRaisesRegex(PilotError,'External'):await self.pilot.cleanup(record)
            self.assertEqual(self.device.writes,[])
            self.assertEqual(self.device.words[0x365A],500)
        self.run_async(run())
    def test_other_settings_changed_abort_before_enabling_and_are_preserved(self):
        async def run():
            await self.prepare();self.device.change_guards=True
            with self.assertRaisesRegex(PilotError,'Concurrent'):await self.pilot.run(CONFIRM)
            self.assertEqual(self.device.writes,[(0x365A,0),(0x365A,1100)])
            self.assertEqual(self.device.words[0x3644],20)
            self.assertFalse(self.journal.record['guards_unchanged'])
        self.run_async(run())
    def test_watchdog_restores_expired_worker(self):
        async def run():
            await self.prepare();record=self.journal.load();record.update(status='running',current=[0,0,1],restore_due=0,last_heartbeat=0)
            self.journal.save(record);self.device.words.update({0x365A:0,0x365C:1})
            self.assertEqual(await self.pilot.recover(),0)
            self.assertEqual(self.device.writes,[(0x365C,0),(0x365A,1100)])
            self.assertEqual(await self.pilot.recover(),0)
            self.assertEqual(len(self.device.writes),2)
        self.run_async(run())
    def test_lost_restore_ack_applied_recovers_by_read_without_resend(self):
        async def run():
            await self.prepare();record=self.journal.load();record.update(status='running',current=[0,0,1],restore_due=0)
            self.journal.save(record);self.device.words.update({0x365A:0,0x365C:1});self.device.fail=(0x365C,0)
            self.assertEqual(await self.pilot.recover(),20)
            self.assertEqual(await self.pilot.recover(),0)
            self.assertEqual(self.device.writes,[(0x365C,0),(0x365A,1100)])
        self.run_async(run())
    def test_unapplied_restore_ack_failure_never_resends(self):
        async def run():
            await self.prepare();record=self.journal.load();record.update(status='running',current=[0,0,1],restore_due=0)
            self.journal.save(record);self.device.words.update({0x365A:0,0x365C:1});self.device.fail=(0x365C,0);self.device.apply_failed=False
            self.assertEqual(await self.pilot.recover(),20)
            self.assertEqual(await self.pilot.recover(),20)
            self.assertEqual(self.device.writes,[(0x365C,0)])
        self.run_async(run())
    def test_no_arbitrary_values_or_protection_writes(self):
        async def run():
            await self.prepare()
            for address,value in ((0x3644,10),(0x365A,50),(0x365C,2)):
                with self.assertRaises(PilotError):await self.pilot.write(self.device,self.journal.load(),address,value)
            self.assertEqual(self.device.writes,[])
        self.run_async(run())
    def test_healthy_surplus_guard_rejects_charge_import_low_soc_and_faults(self):
        good={'run_mode':2,'faults':[0]*8,'soc':100,'pv_w':10000,'grid_w':-8000,'battery_w':0,'load_w':2000}
        validate_sun(good)
        for key,value in (('run_mode',5),('faults',[1]),('soc',50),('pv_w',0),('grid_w',1000),('battery_w',2000)):
            with self.assertRaises(PilotError):validate_sun({**good,key:value})


if __name__=='__main__':unittest.main()
