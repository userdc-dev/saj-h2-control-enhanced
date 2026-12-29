import asyncio
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

from test_solar_export_pilot import Device, Journal
_spec=importlib.util.spec_from_file_location('stanus_export_trial',Path(__file__).resolve().parents[1]/'tools/commissioning/stanus_export_trial.py')
_module=importlib.util.module_from_spec(_spec)
sys.modules[_spec.name]=_module
_spec.loader.exec_module(_module)
from stanus_export_trial import StanusExportTrial, ReadRetryClient, load_upstream, COMMIT, PINNED_HASHES, CONFIRM, validate_zero_comparison
from solar_export_pilot import PilotError

UPSTREAM = Path(__file__).resolve().parents[1] / 'tools/commissioning/upstream/stanus-407f2497'

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        (base/'upstream').mkdir()
        for name in PINNED_HASHES:
            shutil.copyfile(UPSTREAM/name, base/'upstream'/name)
        (base/'upstream/provenance.json').write_text(json.dumps({'commit': COMMIT, 'sha256': PINNED_HASHES}))
        stubs = {name: ModuleType(name) for name in ('homeassistant','homeassistant.core',
            'homeassistant.config_entries','homeassistant.helpers','homeassistant.helpers.event')}
        stubs['homeassistant.core'].HomeAssistant = object
        stubs['homeassistant.core'].callback = lambda function: function
        stubs['homeassistant.config_entries'].ConfigEntry = object
        stubs['homeassistant.helpers.event'].async_call_later = lambda *args: None
        with patch.dict('sys.modules', stubs):
            self.upstream = load_upstream(base)
        self.device = Device()
        self.device.words[0x3647] = 0
        self.journal = Journal(base)
        self.tick = 0
        async def snapshot(client):
            return ((tuple([0]*23), tuple([0]*21), SimpleNamespace(mode=client.words[0x3647],fallback=1)),
                    1,(91,9900,0),(5042,2018,65535,2100,1001,1001))
        async def sleep(_): self.tick += 60
        self.trial = StanusExportTrial(self.journal, lambda *a,**k:self.device, snapshot, sleep, lambda:self.tick)

    async def prepare(self):
        await self.trial.prepare('inverter',502)
        (self.journal.directory/'watchdog-alive').touch()

    def test_actual_upstream_handler_in_tou_and_exact_restore_order(self):
        async def run():
            await self.prepare()
            result = await self.trial.run(CONFIRM, self.upstream)
            self.assertEqual(self.device.writes, [(0x3647,1),(0x365A,0),(0x365C,1),
                (0x365C,0),(0x365A,1100),(0x3647,0)])
            self.assertTrue(result['normal_operation_recovered'])
            self.assertTrue(result['final_guards_unchanged'])
            events = [v for k,v in self.journal.events if k=='upstream_handler_completed']
            self.assertEqual(events[0]['cache'],{'AntiRefluxPowerLimit':0})
        asyncio.run(run())

    def test_upstream_lost_target_ack_not_retried_and_mode_restored(self):
        async def run():
            await self.prepare()
            self.device.fail = (0x365A,0)
            with self.assertRaises(PilotError): await self.trial.run(CONFIRM,self.upstream)
            self.assertEqual(self.device.writes,[(0x3647,1),(0x365A,0),(0x365A,1100),(0x3647,0)])
            self.assertEqual(self.journal.record['status'],'restored')
        asyncio.run(run())

    def test_applied_mode_ack_loss_restores_without_retry(self):
        async def run():
            await self.prepare()
            self.device.fail=(0x3647,1)
            with self.assertRaises(TimeoutError): await self.trial.run(CONFIRM,self.upstream)
            self.assertEqual(self.device.writes,[(0x3647,1),(0x3647,0)])
            self.assertEqual(self.journal.record['status'],'restored')
        asyncio.run(run())

    def test_watchdog_restores_export_before_mode_and_is_idempotent(self):
        async def run():
            await self.prepare()
            record=self.journal.load()
            record.update(status='running',mode_current=1,current=[0,0,1],restore_due=0)
            self.journal.save(record)
            self.device.words.update({0x3647:1,0x365A:0,0x365C:1})
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(self.device.writes,[(0x365C,0),(0x365A,1100),(0x3647,0)])
            self.assertEqual(await self.trial.recover(),0)
            self.assertEqual(len(self.device.writes),3)
        asyncio.run(run())

    def test_foreign_mode_preserved_and_not_marked_restored(self):
        async def run():
            await self.prepare()
            record=self.journal.load()
            record.update(status='running',mode_current=1)
            self.device.words[0x3647]=2
            with self.assertRaises(PilotError): await self.trial.cleanup(record)
            self.assertEqual(self.device.words[0x3647],2)
            self.assertNotEqual(self.journal.record['status'],'restored')
        asyncio.run(run())

    def test_missing_watchdog_sends_no_command(self):
        async def run():
            await self.trial.prepare('inverter',502)
            with self.assertRaises(PilotError): await self.trial.run(CONFIRM,self.upstream)
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())

    def test_modified_upstream_source_refused(self):
        (self.journal.directory/'upstream/charge_control.py').write_text('changed')
        with self.assertRaises(PilotError): load_upstream(self.journal.directory)

    def test_zero_export_binding_with_afternoon_surplus_and_balance_check(self):
        sample={'run_mode':2,'faults':[0]*8,'soc':100,'pv_w':7000,
                'battery_w':0,'load_w':5500,'grid_w':-1500}
        validate_zero_comparison(sample)
        for changes in ({'grid_w':100}, {'soc':70}, {'load_w':1000}):
            with self.assertRaises(PilotError): validate_zero_comparison({**sample,**changes})

    def test_standby_stops_first_cycle_and_restores_before_recovery(self):
        original = self.device.read_holding_registers
        async def read(address,count,device_id):
            result=await original(address,count,device_id)
            if address==0x4004 and self.device.words[0x365C]==1:
                result.registers[0]=1
            return result
        self.device.read_holding_registers=read
        async def run():
            await self.prepare()
            result=await self.trial.run(CONFIRM,self.upstream)
            active=[e for k,e in self.journal.events if k=='sample' and e['phase']=='upstream_idle_tou']
            self.assertEqual(len(active),1)
            self.assertTrue(result['normal_operation_recovered'])
            self.assertEqual(self.device.writes[-3:],[(0x365C,0),(0x365A,1100),(0x3647,0)])
        asyncio.run(run())

    def test_upstream_alone_writes_only_target_and_does_not_enable_limit(self):
        async def run():
            writes=[]
            class Hub:
                inverter_data={}
                _data_lock=asyncio.Lock()
                async def _write_register(_,address,value):
                    writes.append((address,value))
                    return True
            handler=self.upstream.ChargeSettingHandler(Hub())
            handler._schedule_flush=lambda:None
            await handler._execute_command(self.upstream.Command(self.upstream.CommandType.SIMPLE_SETTING,
                {'key':'export_limit','value':0}))
            self.assertEqual(writes,[(0x365A,0)])
        asyncio.run(run())

    def test_transient_read_retries_once_without_any_write(self):
        original=self.device.read_holding_registers
        attempts=[]
        reconnects=[]
        self.device.close=lambda:reconnects.append('close')
        async def connect():
            reconnects.append('connect')
            return True
        self.device.connect=connect
        async def read(address,count,device_id):
            attempts.append(address)
            if len(attempts)==1: raise TimeoutError('read timeout')
            return await original(address,count,device_id)
        self.device.read_holding_registers=read
        proxy=ReadRetryClient(self.device,self.journal,self.trial.sleep)
        result=asyncio.run(self.trial.read(proxy,0x365A,3))
        self.assertEqual(result,[1100,0,0])
        self.assertEqual(attempts,[0x365A,0x365A])
        self.assertEqual(reconnects,['close','connect'])
        self.assertEqual(self.device.writes,[])

    def test_second_read_timeout_stops_after_two_read_attempts(self):
        attempts=[]
        async def read(address,count,device_id):
            attempts.append(address)
            raise TimeoutError('read timeout')
        self.device.read_holding_registers=read
        proxy=ReadRetryClient(self.device,self.journal,self.trial.sleep)
        with self.assertRaises(TimeoutError): asyncio.run(self.trial.read(proxy,0x365A,3))
        self.assertEqual(len(attempts),2)
        self.assertEqual(self.device.writes,[])

    def test_snapshot_reader_uses_same_bounded_read_retry_transport(self):
        original=self.device.read_holding_registers
        attempts=[]
        async def read(address,count,device_id):
            attempts.append(address)
            if len(attempts)==1: raise TimeoutError('snapshot timeout')
            return await original(address,count,device_id)
        self.device.read_holding_registers=read
        async def run():
            client=await self.trial.connect({'host':'inverter','port':502})
            # Installed snapshot functions call client.read_holding_registers
            # directly, rather than Pilot.read; both must use this same proxy.
            result=await client.read_holding_registers(address=0x3604,count=2,device_id=1)
            self.assertEqual(result.registers,[0,0])
        asyncio.run(run())
        self.assertEqual(attempts,[0x3604,0x3604])
        self.assertEqual(self.device.writes,[])

if __name__ == '__main__': unittest.main()
