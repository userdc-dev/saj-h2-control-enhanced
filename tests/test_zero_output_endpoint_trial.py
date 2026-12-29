import asyncio
import importlib.util
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest

from test_solar_export_pilot import Device, Journal

for name in ('stanus_export_trial','zero_output_endpoint_trial'):
    if name not in sys.modules:
        spec=importlib.util.spec_from_file_location(name,Path(__file__).resolve().parents[1]/'tools/commissioning'/(name+'.py'))
        module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
from zero_output_endpoint_trial import ZeroOutputEndpointTrial,CONFIRM,PilotError

class EndpointDevice(Device):
    def __init__(self):
        super().__init__()
        self.words.update({0x3650:1100,0x365A:0,0x365C:1,0x3644:15,0x3645:10,0x3646:100,
            0x364D:1100,0x364E:1100,0x364F:1100,0x3676:200})
        self.foreign_cap=False
    async def read_holding_registers(self,address,count,device_id):
        pv=200 if self.words[0x3650]==0 else 2200
        if address==0x4071:values=[0,0,pv,0,0,0,0,0,0]
        elif address==0x40A0:
            if self.foreign_cap and self.words[0x3650]==0:self.words[0x3650]=303
            values=[800]+[0]*12+[(800-pv)%65536]
        elif address==0x4049:values=[pv]
        else:return await super().read_holding_registers(address,count,device_id)
        return SimpleNamespace(registers=values,isError=lambda:False)

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.journal=Journal(self.temp.name);self.device=EndpointDevice();self.tick=0
        async def snapshot(_):
            return ((tuple([0]*23),tuple([0]*21),SimpleNamespace(mode=0,fallback=1)),
                1,(91,9900,0),(5042,2018,65535,2100,1001,1001))
        async def sleep(seconds):self.tick+=seconds
        self.trial=ZeroOutputEndpointTrial(self.journal,lambda *a,**k:self.device,snapshot,sleep,lambda:self.tick)
    async def prepare(self,watchdog=True):
        await self.trial.prepare('inverter',502)
        if watchdog:(self.journal.directory/'watchdog-alive').touch()
    def test_zero_endpoint_restores_only_output_and_keeps_owner_export_enabled(self):
        async def run():
            await self.prepare();record=await self.trial.run(CONFIRM)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[0]),(0x3650,[1100])])
            self.assertEqual(self.device.words[0x365A],0);self.assertEqual(self.device.words[0x365C],1)
            self.assertEqual(record['status'],'restored')
            self.assertTrue(record['final_guards_unchanged']);self.assertTrue(record['final_export_unchanged'])
            self.assertLess(record['measured_import_kwh'],.02)
            self.assertEqual(len([v for k,v in self.journal.events if k=='sample' and v['phase']=='zero_output']),12)
        asyncio.run(run())
    def test_lost_activation_ack_is_not_repeated_and_owned_output_is_restored(self):
        async def run():
            await self.prepare();self.device.fail=(0x3650,0)
            with self.assertRaises(TimeoutError):await self.trial.run(CONFIRM)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[0]),(0x3650,[1100])])
            self.assertEqual(self.journal.load()['status'],'restored')
        asyncio.run(run())
    def test_owner_output_edit_is_terminal_and_never_overwritten_by_recovery(self):
        async def run():
            await self.prepare();self.device.foreign_cap=True
            with self.assertRaises(PilotError):await self.trial.run(CONFIRM)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[0])])
            self.assertEqual(self.device.words[0x3650],303)
            self.assertEqual(self.journal.load()['status'],'external_change_preserved')
            self.device.words[0x3650]=0
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[0])])
        asyncio.run(run())
    def test_watchdog_restores_when_deadline_passed(self):
        async def run():
            await self.prepare();record=self.journal.load()
            record.update(status='arming',restore_due=0,last_heartbeat=0)
            await self.trial.write_exact(self.device,record,0)
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[0]),(0x3650,[1100])])
        asyncio.run(run())
    def test_missing_watchdog_and_wrong_confirmation_cannot_activate(self):
        async def run():
            await self.prepare(False)
            with self.assertRaises(PilotError):await self.trial.run(CONFIRM)
            with self.assertRaises(PilotError):await self.trial.run('different test')
            self.assertEqual(self.device.fc16_calls,[])
        asyncio.run(run())
    def test_foreign_export_configuration_blocks_before_any_write(self):
        async def run():
            await self.prepare();self.device.words[0x365A]=50
            with self.assertRaises(PilotError):await self.trial.run(CONFIRM)
            self.assertEqual(self.device.fc16_calls,[])
        asyncio.run(run())

if __name__=='__main__':unittest.main()
