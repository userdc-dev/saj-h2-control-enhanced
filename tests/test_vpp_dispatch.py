"""Temporary actions: real engine, fake inverter and storage, no network."""
import asyncio
import copy
from datetime import datetime,timedelta,timezone
from pathlib import Path
from types import ModuleType,SimpleNamespace
import unittest
from zoneinfo import ZoneInfo

from test_schedule_transaction import Reply,load,no_wait,PACKAGE
from test_tou_export_control import Inverter
from test_vpp_safety_supervisor import MemoryStore

load('vpp_soc_readback')
module=ModuleType(PACKAGE+'.vpp_dispatch')
module.__package__=PACKAGE
source=(Path('custom_components/saj_h2_control_enhanced/vpp_dispatch.py')).read_text()
exec(compile(source.replace('from homeassistant.helpers.storage import Store','Store = None'),'vpp_dispatch.py','exec'),module.__dict__)
TZ=ZoneInfo('Australia/Adelaide')


class Device(Inverter):
    def __init__(self,now,mode=0):
        super().__init__(permission=1,mode=mode)
        self.registers[0x406F]=5000
        values=[now.year,now.month<<8|now.day,now.hour<<8|now.minute,now.second<<8,0,0,0,0,0,0,0]
        self.registers.update({0x4000+i:v for i,v in enumerate(values)})
        self.lose_ack=False
    async def write_register(self,address,value,device_id=1):
        answer=await super().write_register(address,value,device_id)
        if self.lose_ack:self.lose_ack=False;return None
        return answer


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,26,14,0,10,tzinfo=TZ)
        self.clock=[self.now.astimezone(timezone.utc)]
        self.entry=SimpleNamespace(entry_id='vpp-test')
        self.store=MemoryStore()
        self.device=Device(self.now)
        self.engine=self.new()
    def new(self):
        return module.VPPDispatch(None,self.entry,store=self.store,clock=lambda:self.clock[0],
            transport=lambda *a,**k:self.device,sleep=no_wait)
    def args(self,**updates):
        return dict(host='127.0.0.1',port=502,direction='discharge',duration_minutes=5,
                    delay_minutes=5,confirmation=module.CONFIRM,local_now=self.now)|updates
    def test_both_directions_all_lengths_restore_exact_raw_bytes_and_mode(self):
        async def run():
            for mode in (0,1):
                for direction in ('charge','discharge'):
                    for duration in (5,10,60):
                        self.device=Device(self.now,mode);self.store=MemoryStore();self.engine=self.new()
                        before=dict(self.device.registers)
                        report=await self.engine.start(**self.args(direction=direction,duration_minutes=duration))
                        self.assertEqual(report['status'],'scheduled')
                        self.assertEqual(report['slot'],2)
                        self.assertNotIn('baseline',report)
                        begin=datetime.fromisoformat(report['start_local']);end=datetime.fromisoformat(report['end_local'])
                        self.assertGreaterEqual((begin-self.now).total_seconds(),300)
                        self.assertEqual((end-begin).total_seconds(),duration*60)
                        self.clock[0]=begin.astimezone(timezone.utc)
                        self.assertEqual((await self.engine.tick(host='127.0.0.1',port=502))['status'],'running')
                        self.clock[0]=end.astimezone(timezone.utc)
                        done=await self.engine.tick(host='127.0.0.1',port=502)
                        self.assertEqual(done['status'],'completed')
                        self.assertEqual(self.device.registers,before,'restore disabled words as well as active schedules')
                        self.assertTrue(all(a==0x3647 or 0x3604<=a<=0x362F for a,v in self.device.writes))
                        self.assertFalse(self.device.connected)
                        self.clock[0]=self.now.astimezone(timezone.utc)
        asyncio.run(run())
    def test_stop_before_start_and_restart_never_resume_action(self):
        async def run():
            before=dict(self.device.registers)
            await self.engine.start(**self.args())
            fresh=self.new();await fresh.load()
            self.assertEqual(fresh.record['status'],'recovering')
            report=await fresh.tick(host='127.0.0.1',port=502)
            self.assertEqual(report['status'],'stopped')
            self.assertEqual(self.device.registers,before)
            self.assertEqual((await fresh.stop(host='127.0.0.1',port=502))['status'],'stopped')
        asyncio.run(run())
    def test_uncertain_write_is_not_retried_stop_reconciles_known_state(self):
        async def run():
            before=dict(self.device.registers)
            self.device.lose_ack=True
            with self.assertRaisesRegex(module.DispatchError,'did not confirm'):
                await self.engine.start(**self.args())
            self.assertEqual(len(self.device.writes),1)
            self.assertEqual(self.engine.record['status'],'review')
            await self.engine.tick(host='127.0.0.1',port=502)
            self.assertEqual(len(self.device.writes),1)
            result=await self.engine.stop(host='127.0.0.1',port=502)
            self.assertEqual(result['status'],'stopped')
            self.assertEqual(self.device.registers,before)
        asyncio.run(run())
    def test_external_edit_is_not_overwritten(self):
        async def run():
            for change in ({0x362F:1},{0x365F:0},{0x3660:0},{0x3647:0}):
                self.device=Device(self.now);self.store=MemoryStore();self.engine=self.new()
                await self.engine.start(**self.args())
                baseline=copy.deepcopy(self.engine.record['baseline'])
                count=len(self.device.writes)
                self.device.registers.update(change)
                external=dict(self.device.registers)
                report=await self.engine.stop(host='127.0.0.1',port=502)
                self.assertEqual(report['status'],'stopped_with_changes')
                self.assertEqual(self.device.registers,external|{0x3647:0})
                self.assertTrue(all(a==0x3647 and v==0 for a,v in self.device.writes[count:]))
                self.assertFalse(report['exact_restoration'])
                self.assertTrue(report['external_changes_preserved'])
                self.assertFalse(self.engine.busy)
                self.assertEqual(self.store.data['baseline'],baseline)
                fresh=self.new();await fresh.load()
                self.assertTrue(fresh.trusted)
                self.assertEqual(fresh.record['status'],'stopped_with_changes')
        asyncio.run(run())

    def test_external_stop_lost_ack_never_restores_over_other_app_changes(self):
        async def run():
            await self.engine.start(**self.args())
            self.device.registers[0x362F]=1234
            external=dict(self.device.registers)
            self.device.lose_ack=True
            count=len(self.device.writes)
            with self.assertRaisesRegex(module.DispatchError,'did not confirm'):
                await self.engine.stop(host='127.0.0.1',port=502)
            self.assertEqual(self.engine.record['status'],'review')
            self.assertTrue(self.engine.record['preserve_external'])
            self.assertEqual(self.device.writes[count:],[(0x3647,0)])
            fresh=self.new();await fresh.load()
            await fresh.tick(host='127.0.0.1',port=502)
            self.assertEqual(len(self.device.writes),count+1,'uncertain commands must not retry')
            result=await fresh.stop(host='127.0.0.1',port=502)
            self.assertEqual(result['status'],'stopped_with_changes')
            self.assertEqual(len(self.device.writes),count+1)
            self.assertEqual(self.device.registers,external|{0x3647:0})
        asyncio.run(run())

    def test_external_stop_requires_persistence_and_stable_readback(self):
        async def run():
            await self.engine.start(**self.args())
            self.device.registers[0x362F]=1234
            count=len(self.device.writes)
            self.store.fail_next_save=True
            with self.assertRaises(OSError):
                await self.engine.stop(host='127.0.0.1',port=502)
            self.assertEqual(len(self.device.writes),count)
            real_read=self.engine.read
            reads=0
            async def competing_read(client):
                nonlocal reads
                state=await real_read(client);reads+=1
                if reads==1:self.device.registers[0x362E]+=1
                return state
            self.engine.read=competing_read
            with self.assertRaisesRegex(module.DispatchError,'changed elsewhere'):
                await self.engine.stop(host='127.0.0.1',port=502)
            self.assertEqual(len(self.device.writes),count)
            self.assertEqual(self.engine.record['status'],'review')
        asyncio.run(run())

    def test_foreign_unsupported_mode_does_not_trigger_a_mode_command(self):
        async def run():
            await self.engine.start(**self.args())
            self.device.registers[0x3647]=3
            count=len(self.device.writes)
            with self.assertRaises(Exception):await self.engine.stop(host='127.0.0.1',port=502)
            self.assertEqual(len(self.device.writes),count)
            self.assertEqual(self.device.registers[0x3647],3)
        asyncio.run(run())

    def test_service_minutes_never_truncate_fractions(self):
        for value,wanted in ((5,5),(0,0),(5.0,5),('5',5),('005',5)):
            self.assertEqual(module.parse_minutes(value),wanted)
        for value in (True,False,1.5,'1.5',float('nan'),float('inf'),None,'now'):
            with self.subTest(value=value),self.assertRaises(module.DispatchError):module.parse_minutes(value)

    def test_one_minute_inside_midnight_pause_is_explained_before_writes(self):
        async def run():
            self.now=self.now.replace(hour=23,minute=57)
            self.clock[0]=self.now.astimezone(timezone.utc)
            self.device=Device(self.now);self.engine=self.new()
            with self.assertRaisesRegex(module.DispatchError,'midnight pause'):
                await self.engine.start(**self.args(delay_minutes=1,duration_minutes=1))
            self.assertEqual(self.device.writes,[])
        asyncio.run(run())
    def test_failed_initial_save_sends_no_command_and_retains_idle(self):
        async def run():
            self.store.fail_next_save=True
            with self.assertRaises(OSError):await self.engine.start(**self.args())
            self.assertEqual(self.device.writes,[])
            self.assertEqual(self.engine.record['status'],'idle')
        asyncio.run(run())
    def test_stale_clock_fault_soc_permission_profile_and_full_slots_block(self):
        async def run():
            cases=[{0x4000:2025},{0x4005:1},{0x406F:500},{0x3660:0},
                   {0x8F17:9999},{0x365F:0}]
            for changes in cases:
                self.device=Device(self.now);self.device.registers.update(changes)
                self.store=MemoryStore();self.engine=self.new()
                with self.subTest(changes=changes),self.assertRaises(Exception):
                    await self.engine.start(**self.args())
                self.assertEqual(self.device.writes,[])
            self.device=Device(self.now);self.device.registers[0x406F]=9600
            with self.assertRaisesRegex(module.DispatchError,'nearly full'):
                await self.engine.start(**self.args(direction='charge'))
        asyncio.run(run())
    def test_overlap_midnight_bad_confirmation_and_second_start_block(self):
        async def run():
            for update in ({'confirmation':'yes'},{'duration_minutes':0},{'delay_minutes':-1},
                           {'local_now':self.now.replace(hour=23,minute=55)}):
                with self.assertRaises(module.DispatchError):await self.engine.start(**self.args(**update))
            self.assertEqual(self.device.writes,[])
            await self.engine.start(**self.args())
            count=len(self.device.writes)
            with self.assertRaisesRegex(module.DispatchError,'Stop'):
                await self.engine.start(**self.args())
            self.assertEqual(len(self.device.writes),count)
        asyncio.run(run())

    def test_overnight_borrows_two_slots_when_all_seven_both_sides_full(self):
        async def run():
            self.now=self.now.replace(hour=23,minute=55)
            self.clock[0]=self.now.astimezone(timezone.utc)
            self.device=Device(self.now)
            self.device.registers.update({0x3604:127,0x3605:127})
            for base in (0x3606,0x361B):
                for i in range(7):
                    for j,value in enumerate(((8<<8)+i*6,(8<<8)+i*6+5,(1<<8)|50)):
                        self.device.registers[base+i*3+j]=value
            before=dict(self.device.registers)
            self.engine=self.new()
            report=await self.engine.start(**self.args(delay_minutes=0))
            self.assertEqual(report['slots'],[1,2])
            self.assertTrue(report['midnight_pause'])
            self.assertEqual(self.device.registers[0x3604],0)
            self.assertEqual(self.device.registers[0x3605],3)
            self.assertEqual(self.device.registers[0x361D],(32<<8)|100)
            self.assertEqual(self.device.registers[0x3620],(64<<8)|100)
            self.clock[0]=datetime.fromisoformat(report['end_local']).astimezone(timezone.utc)
            result=await self.engine.tick(host='127.0.0.1',port=502)
            self.assertEqual(result['status'],'completed')
            self.assertEqual(self.device.registers,before)
        asyncio.run(run())

    def test_days_delay_changes_nothing_then_uses_fresh_baseline(self):
        async def run():
            self.engine.record.update(active_utc='2020-01-01T00:00:00+00:00',cleanup_utc='2020-01-01T00:05:00+00:00')
            report=await self.engine.start(**self.args(delay_minutes=1440,duration_minutes=1440))
            self.assertEqual(report['status'],'waiting')
            self.assertIsNone(report['active_utc'])
            self.assertIsNone(report['cleanup_utc'])
            self.assertEqual(self.device.writes,[])
            self.assertFalse(self.engine.owns_settings)
            fresh=self.new();await fresh.load()
            self.assertEqual(fresh.record['status'],'waiting')
            # A legitimate edit made during the wait must be retained at arming.
            self.device.registers[0x362F]=1234
            begin=datetime.fromisoformat(report['start_local'])
            due=begin-timedelta(seconds=100)
            self.clock[0]=due.astimezone(timezone.utc)
            self.device.registers.update({0x4000:due.year,0x4001:due.month<<8|due.day,
                0x4002:due.hour<<8|due.minute,0x4003:due.second<<8})
            before=dict(self.device.registers)
            report=await fresh.tick(host='127.0.0.1',port=502)
            self.assertEqual(report['status'],'scheduled')
            self.assertTrue(fresh.owns_settings)
            self.assertTrue(report['midnight_pause'])
            await fresh.stop(host='127.0.0.1',port=502)
            self.assertEqual(self.device.registers,before)
        asyncio.run(run())

    def test_waiting_cancel_and_missed_start_send_no_command(self):
        async def run():
            for cancel in (True,False):
                self.store=MemoryStore();self.engine=self.new()
                report=await self.engine.start(**self.args(delay_minutes=1440))
                if cancel:result=await self.engine.stop(host='127.0.0.1',port=502)
                else:
                    self.clock[0]=datetime.fromisoformat(report['start_local']).astimezone(timezone.utc)+timedelta(seconds=1)
                    result=await self.engine.tick(host='127.0.0.1',port=502)
                self.assertEqual(result['status'],'stopped')
                self.assertEqual(self.device.writes,[])
                self.clock[0]=self.now.astimezone(timezone.utc)
        asyncio.run(run())

    def test_full_week_uses_at_most_three_valid_nonoverlapping_rows(self):
        for minutes in (1,5,60,1440,2880,10080):
            begin=self.now.replace(hour=23,minute=58)
            rows=module.windows(begin,begin+timedelta(minutes=minutes))
            self.assertLessEqual(len(rows),3)
            for row in rows:
                self.assertLess(row['start'],row['end'])
            for i,a in enumerate(rows):
                for b in rows[i+1:]:
                    if set(a['days'])&set(b['days']):
                        self.assertFalse(a['start']<b['end'] and b['start']<a['end'])

    def test_inverter_clock_offset_does_not_cut_the_run_short(self):
        async def run():
            behind=self.now-timedelta(seconds=20)
            self.device.registers.update({0x4002:behind.hour<<8|behind.minute,0x4003:behind.second<<8})
            report=await self.engine.start(**self.args())
            end=datetime.fromisoformat(report['end_local']).astimezone(timezone.utc)
            self.clock[0]=end
            self.assertEqual((await self.engine.tick(host='127.0.0.1',port=502))['status'],'running')
            self.clock[0]=end+timedelta(seconds=20)
            self.assertEqual((await self.engine.tick(host='127.0.0.1',port=502))['status'],'completed')
        asyncio.run(run())
    def test_corrupt_journal_preserved_and_cannot_write(self):
        async def run():
            await self.engine.start(**self.args())
            self.store.data['baseline']['discharge'][0]+=1
            evidence=copy.deepcopy(self.store.data);count=len(self.device.writes)
            fresh=self.new();await fresh.load()
            self.assertFalse(fresh.trusted)
            self.assertEqual(fresh.record['status'],'review')
            with self.assertRaises(module.DispatchError):await fresh.stop(host='127.0.0.1',port=502)
            self.assertEqual(self.store.data,evidence)
            self.assertEqual(len(self.device.writes),count)
        asyncio.run(run())
