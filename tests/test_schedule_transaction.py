"""Offline integration tests with a fake Modbus inverter: NO network, NO hardware."""
import asyncio
import importlib.util
from pathlib import Path
import sys
import types
import unittest

ROOT = Path("custom_components/saj_h2_control_enhanced")
PACKAGE = "test_saj_full"

package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
pymodbus = types.ModuleType("pymodbus")
client_module = types.ModuleType("pymodbus.client")
client_module.AsyncModbusTcpClient = lambda *a,**k: None
pymodbus.client = client_module
sys.modules.setdefault("pymodbus", pymodbus)
sys.modules.setdefault("pymodbus.client", client_module)

def load(name):
    spec=importlib.util.spec_from_file_location(PACKAGE+"."+name, ROOT/(name+".py"))
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module

load("const")
protocol=load("tou_protocol")
engine=load("schedule_transaction")


class Reply:
    def __init__(self, values, error=False):
        self.registers=values
        self.error=error
    def isError(self):
        return self.error

class FakeModbus:
    def __init__(self, *,mode=0, fail_at=None):
        self.registers = {0x3647:mode,0x365f:1}
        charge=[1,1,5632,5672,4166]+[0]*18
        discharge=[5632,5672,1074]+[0]*18
        for i,v in enumerate(charge):self.registers[0x3604+i]=v
        for i,v in enumerate(discharge):self.registers[0x361b+i]=v
        self.writes=[]
        self.fail_at=fail_at
        self.connected=False
    async def connect(self):
        self.connected=True;return True
    def close(self):
        self.connected=False
    async def read_holding_registers(self,address,count,device_id=1):
        return Reply([self.registers[address+i] for i in range(count)])
    async def write_register(self,address,value,device_id=1):
        self.writes.append((address,value))
        if self.fail_at==len(self.writes):
            return Reply([],error=True)
        self.registers[address]=value
        return Reply([])

async def no_wait(_):
    return None

BASE_CHARGE=[{"slot":1,"start":"22:00","end":"22:40",
              "day_mask":16,"percent":70}]
BASE_DISCHARGE=[{"slot":1,"start":"22:00","end":"22:40",
                 "day_mask":4,"percent":50}]

def propose(rows):
    return [
        {"slot":r["slot"],"start":r["start"],"end":r["end"],
         "days":[name for name,bit in engine.BITS.items() if r["day_mask"]&bit],
         "percent":r["percent"]}
        for r in rows
    ]

def inputs():
    return dict(
        expected_charge=BASE_CHARGE,expected_discharge=BASE_DISCHARGE,
        proposed_charge=propose(BASE_CHARGE),
        proposed_discharge=propose(BASE_DISCHARGE),
    )

class FullScheduleTests(unittest.TestCase):
    def execute(self, fake, **overrides):
        data = inputs()
        data['proposed_charge'][0].update(start='21:30', end='22:00')
        data.update(overrides)
        return engine.execute_plan(
            host='127.0.0.1', port=502, confirmation=engine.CONFIRM_PHRASE,
            device_model='H2-10K-S3-A', control_firmware='v2.018',
            transport=lambda *a, **k: fake, sleep=no_wait, **data)

    def test_missing_ack_after_applied_write_stops_without_restore(self):
        class LostAck(FakeModbus):
            async def write_register(self, address, value, device_id=1):
                await super().write_register(address, value, device_id)
                return None
        async def run():
            fake = LostAck(mode=1)
            with self.assertRaisesRegex(engine.ScheduleTransactionError, 'do not retry'):
                await self.execute(fake)
            self.assertEqual(fake.writes, [(engine.MODE_ADDR, 0)])
            self.assertEqual(fake.registers[engine.MODE_ADDR], 0)
            self.assertFalse(fake.connected)
        asyncio.run(run())

    def test_transport_timeout_after_applied_write_has_manual_review_error(self):
        class TimeoutAfterWrite(FakeModbus):
            async def write_register(self, address, value, device_id=1):
                await super().write_register(address, value, device_id)
                raise TimeoutError('ack lost')
        async def run():
            fake = TimeoutAfterWrite(mode=1)
            with self.assertRaisesRegex(engine.ScheduleTransactionError, 'state uncertain.*do not retry'):
                await self.execute(fake)
            self.assertEqual(fake.writes, [(engine.MODE_ADDR, 0)])
            self.assertFalse(fake.connected)
        asyncio.run(run())

    def test_cancellation_after_applied_write_logs_review_and_never_restores(self):
        class CancelAfterWrite(FakeModbus):
            async def write_register(self, address, value, device_id=1):
                await super().write_register(address, value, device_id)
                raise asyncio.CancelledError()
        async def run():
            fake = CancelAfterWrite(mode=1)
            with self.assertLogs(engine.__name__, level='WARNING') as logs:
                with self.assertRaises(asyncio.CancelledError):
                    await self.execute(fake)
            self.assertIn('Manual elekeeper review required', '\n'.join(logs.output))
            self.assertEqual(fake.writes, [(engine.MODE_ADDR, 0)])
            self.assertFalse(fake.connected)
        asyncio.run(run())

    def test_communication_failures_before_write_fail_closed(self):
        class ReadFailure(FakeModbus):
            async def read_holding_registers(self, address, count, device_id=1):
                raise OSError('communication failed')
        class ConnectFailure(FakeModbus):
            async def connect(self):
                return False
        async def run():
            for fake in (ReadFailure(), ConnectFailure()):
                with self.subTest(type=type(fake).__name__):
                    with self.assertRaises(engine.ScheduleTransactionError):
                        await self.execute(fake)
                    self.assertEqual(fake.writes, [])
                    self.assertFalse(fake.connected)
        asyncio.run(run())

    def test_concurrent_elekeeper_changes_before_and_after_first_write(self):
        class CompetingController(FakeModbus):
            def __init__(self, at_read):
                super().__init__()
                self.at_read, self.reads = at_read, 0
            async def read_holding_registers(self, address, count, device_id=1):
                self.reads += 1
                if self.reads == self.at_read:
                    self.registers[engine.FALLBACK_ADDR] = 0
                return await super().read_holding_registers(address, count, device_id)
        async def run():
            # Each full double read consists of eight read requests.
            for at_read, writes in ((5, 0), (9, 0), (17, 1)):
                fake = CompetingController(at_read)
                with self.subTest(at_read=at_read):
                    with self.assertRaises(engine.ScheduleTransactionError):
                        await self.execute(fake)
                    self.assertEqual(len(fake.writes), writes)
                    self.assertFalse(fake.connected)
        asyncio.run(run())

    def test_short_read_after_write_stops_transaction(self):
        class ShortRead(FakeModbus):
            async def read_holding_registers(self, address, count, device_id=1):
                if self.writes:
                    return Reply([])
                return await super().read_holding_registers(address, count, device_id)
        async def run():
            fake = ShortRead(mode=1)
            with self.assertRaises(engine.ScheduleTransactionError):
                await self.execute(fake)
            self.assertEqual(fake.writes, [(engine.MODE_ADDR, 0)])
            self.assertFalse(fake.connected)
        asyncio.run(run())

    def test_unhashable_weekday_input_is_validation_error(self):
        with self.assertRaises(engine.ScheduleTransactionError):
            engine.parse_days([['Mon']])

    def test_single_time_edit_is_two_verified_writes(self):
        async def run():
            fake=FakeModbus()
            data=inputs()
            data["proposed_charge"][0].update(start="21:30",end="22:00")
            result=await engine.execute_plan(
                host="127.0.0.1",port=502,
                confirmation=engine.CONFIRM_PHRASE,
                device_model="H2-10K-S3-A",control_firmware="v2.018",
                transport=lambda *a,**k:fake,sleep=no_wait,**data)
            self.assertEqual(result["status"],"SCHEDULE_VERIFIED_BY_MODBUS")
            self.assertEqual(fake.writes,[(0x3606,0x151e),(0x3607,0x1600)])
            self.assertEqual(fake.registers[0x3608],0x1046)
            self.assertEqual(fake.registers[0x361b],0x1600)
        asyncio.run(run())

    def test_add_edit_and_remove_cover_both_directions_and_masks_last(self):
        async def run():
            fake=FakeModbus()
            data=inputs()
            data["proposed_charge"]=[
                {"slot":2,"start":"08:00","end":"08:30",
                 "days":["Mon","Tue"],"percent":50}
            ]
            data["proposed_discharge"]=[
                {"slot":1,"start":"21:00","end":"21:30",
                 "days":["Wed"],"percent":50},
                {"slot":7,"start":"12:00","end":"13:00",
                 "days":["Fri"],"percent":70}
            ]
            result=await engine.execute_plan(
                host="127.0.0.1",port=502,
                confirmation=engine.CONFIRM_PHRASE,
                device_model="H2-10K-S3-A",control_firmware="v2.018",
                transport=lambda *a,**k:fake,sleep=no_wait,**data)
            self.assertEqual(result["status"],"SCHEDULE_VERIFIED_BY_MODBUS")
            self.assertEqual(fake.writes[-2:],[(0x3604,2),(0x3605,65)])
            self.assertEqual(fake.registers[0x3604:0x3605] if False else fake.registers[0x3604],2)
            self.assertEqual(fake.registers[0x3605],65)
            self.assertEqual(fake.registers[0x3609],0x0800)
            self.assertEqual(fake.registers[0x361b+18],0x0c00)
        asyncio.run(run())

    def test_later_window_extends_end_before_start(self):
        async def run():
            fake=FakeModbus()
            data=inputs()
            data["proposed_charge"][0].update(start="23:30",end="23:50")
            result=await engine.execute_plan(
                host="127.0.0.1",port=502,
                confirmation=engine.CONFIRM_PHRASE,
                device_model="H2-10K-S3-A",control_firmware="v2.018",
                transport=lambda *a,**k:fake,sleep=no_wait,**data)
            self.assertEqual(result["status"],"SCHEDULE_VERIFIED_BY_MODBUS")
            self.assertEqual(fake.writes,[
                (0x3607,0x1732),  # extend end before start crosses old end
                (0x3606,0x171e)
            ])
        asyncio.run(run())

    def test_weekend_bit_roundtrip(self):
        async def run():
            fake=FakeModbus()
            data=inputs()
            data["proposed_charge"][0]["days"]=["Sat","Sun"]
            plan=engine.build_plan(await engine.read_full(fake),**data)
            self.assertIn(0x6046, [step.value for step in plan.steps])
        asyncio.run(run())

    def test_all_127_weekday_combinations_save_in_both_directions(self):
        async def run():
            for mask in range(1, 128):
                fake = FakeModbus(mode=1)
                data = inputs()
                days = [name for name, bit in engine.BITS.items() if mask & bit]
                data['proposed_charge'][0].update(start='08:00', end='08:30', days=days)
                data['proposed_discharge'][0].update(start='18:00', end='18:30', days=days)
                with self.subTest(mask=mask):
                    await engine.execute_plan(
                        host='127.0.0.1', port=502, confirmation=engine.CONFIRM_PHRASE,
                        device_model='H2-10K-S3-A', control_firmware='v2.018',
                        transport=lambda *a, **k: fake, sleep=no_wait, **data)
                    config = (await engine.read_full(fake))[2]
                    self.assertEqual(config.charge_slots[0].day_mask, mask)
                    self.assertEqual(config.discharge_slots[0].day_mask, mask)
                    self.assertEqual(config.mode, 1)
                    self.assertEqual(config.fallback, 1)
        asyncio.run(run())

    def test_full_seven_plus_seven_multiday_cycles_edit_remove_and_resave(self):
        async def run():
            fake = FakeModbus(mode=1)
            # Start with empty masks but preserve real stale disabled words.
            fake.registers[0x3604] = fake.registers[0x3605] = 0
            groups = [['Mon', 'Sat'], ['Tue', 'Thu', 'Sat'], ['Wed', 'Fri', 'Sat'],
                      ['Sat', 'Sun'], ['Mon', 'Wed', 'Fri', 'Sat'],
                      ['Tue', 'Thu', 'Sat', 'Sun'], list(engine.BITS)]
            def clock(minutes):
                return f'{minutes // 60:02d}:{minutes % 60:02d}'
            desired = {
                'charge': [dict(slot=i+1, start=clock(747+i*4), end=clock(749+i*4),
                                days=days, percent=50) for i, days in enumerate(groups)],
                'discharge': [dict(slot=i+1, start=clock(745+i*4), end=clock(747+i*4),
                                   days=days, percent=50) for i, days in enumerate(groups)],
            }
            async def save():
                snapshot = await engine.read_full(fake)
                data = dict(expected_charge=engine.active_rows(snapshot[2], 'charge'),
                            expected_discharge=engine.active_rows(snapshot[2], 'discharge'),
                            proposed_charge=desired['charge'], proposed_discharge=desired['discharge'])
                result = await engine.execute_plan(
                    host='127.0.0.1', port=502, confirmation=engine.CONFIRM_PHRASE,
                    device_model='H2-10K-S3-A', control_firmware='v2.018',
                    transport=lambda *a, **k: fake, sleep=no_wait, **data)
                config = (await engine.read_full(fake))[2]
                for direction in ('charge', 'discharge'):
                    expected = [dict(slot=r['slot'], start=r['start'], end=r['end'],
                                     day_mask=sum(engine.BITS[d] for d in r['days']),
                                     percent=r['percent']) for r in desired[direction]]
                    self.assertEqual(engine.active_rows(config, direction), expected)
                self.assertEqual((config.mode, config.fallback), (1, 1))
                return result, config
            result, config = await save()
            self.assertEqual(result['registers_written'], 44)
            self.assertEqual((config.charge_mask, config.discharge_mask), (127, 127))
            self.assertEqual(fake.writes[-3:], [(0x3604, 127), (0x3605, 127), (0x3647, 1)])
            before = len(fake.writes)
            self.assertEqual((await save())[0]['status'], 'NO_CHANGE')
            self.assertEqual(len(fake.writes), before)
            # Exercise all fourteen enabled slots again, not just allocation.
            for direction in desired:
                for row in desired[direction]:
                    row['days'] = ['Fri', 'Sat', 'Sun']
                    row['percent'] = 35 + row['slot']
            await save()
            for direction in desired:
                desired[direction] = [r for r in desired[direction] if r['slot'] % 2]
            _, config = await save()
            self.assertEqual((config.charge_mask, config.discharge_mask), (85, 85))
            desired['charge'] = desired['discharge'] = []
            _, config = await save()
            self.assertEqual((config.charge_mask, config.discharge_mask), (0, 0))
        asyncio.run(run())

    def test_tou_mode_paused_and_restored_after_verified_schedule_writes(self):
        async def run():
            fake=FakeModbus(mode=1)
            data=inputs()
            data["proposed_charge"][0].update(start="21:30",end="22:00")
            result=await engine.execute_plan(
                host="127.0.0.1",port=502,
                confirmation=engine.CONFIRM_PHRASE,
                device_model="H2-10K-S3-A",control_firmware="v2.018",
                transport=lambda *a,**k:fake,sleep=no_wait,**data)
            self.assertEqual(result["status"],"SCHEDULE_VERIFIED_BY_MODBUS")
            self.assertEqual(fake.writes,[
                (0x3647,0),(0x3606,0x151e),(0x3607,0x1600),(0x3647,1)
            ])
            self.assertEqual(fake.registers[0x3647],1)
        asyncio.run(run())

    def test_plan_noop(self):
        async def run():
            fake=FakeModbus()
            snap=await engine.read_full(fake)
            result=engine.build_plan(snap,**inputs())
            self.assertEqual(result.changes,0)
            self.assertEqual(result.steps,())
        asyncio.run(run())

    def test_fail_closed_stale_and_invalid(self):
        async def run():
            fake=FakeModbus()
            original=await engine.read_full(fake)
            invalids=[
                {"expected_charge":[]},
                {"proposed_charge":[dict(propose(BASE_CHARGE)[0],days=["Mon","Mon"])]},
                {"proposed_charge":[dict(propose(BASE_CHARGE)[0],start="23:00",end="01:00")]},
                {"proposed_charge":[dict(propose(BASE_CHARGE)[0],percent=0)]},
                {"proposed_charge":[dict(propose(BASE_CHARGE)[0],percent=True)]},
                {"proposed_charge":[dict(propose(BASE_CHARGE)[0],start="21:00",end="21:00")]},
                {"proposed_charge":[dict(propose(BASE_CHARGE)[0],slot=8)]},
                {"proposed_charge":[dict(propose(BASE_CHARGE)[0])]*2},
            ]
            for change in invalids:
                with self.subTest(change=change):
                    with self.assertRaises(engine.ScheduleTransactionError):
                        engine.build_plan(original,**{**inputs(),**change})
            fake.registers[0x3647]=1
            live=await engine.read_full(fake)
            self.assertEqual(live[2].mode,1)
            self.assertEqual(engine.build_plan(live,**inputs()).changes,0)
            self.assertEqual(fake.writes,[])
        asyncio.run(run())

    def test_cross_direction_overlap_blocked_before_any_write(self):
        async def run():
            fake=FakeModbus(mode=1)
            data=inputs()
            data["proposed_charge"][0].update(start="20:15",end="20:25",days=["Fri","Sat"])
            data["proposed_discharge"][0].update(start="20:20",end="20:30",days=["Fri"])
            with self.assertRaisesRegex(engine.ScheduleTransactionError,
                                         "Charge slot 1 overlaps discharge slot 1"):
                await engine.execute_plan(
                    host="127.0.0.1",port=502,confirmation=engine.CONFIRM_PHRASE,
                    device_model="H2-10K-S3-A",control_firmware="v2.018",
                    transport=lambda *a,**k:fake,sleep=no_wait,**data)
            self.assertEqual(fake.writes,[])
            self.assertEqual(fake.registers[0x3647],1)
        asyncio.run(run())

    def test_adjacent_opposite_directions_and_different_days_allowed(self):
        async def run():
            fake=FakeModbus()
            data=inputs()
            data["proposed_charge"][0].update(start="20:15",end="20:20",days=["Fri"])
            snap=await engine.read_full(fake)
            for start,end,days in [("20:20","20:30",["Fri"]),
                                   ("20:15","20:20",["Thu"])]:
                data["proposed_discharge"][0].update(start=start,end=end,days=days)
                self.assertGreater(engine.build_plan(snap,**data).changes,0)
            self.assertEqual(fake.writes,[])
        asyncio.run(run())

    def test_partial_write_failure_no_retry(self):
        async def run():
            fake=FakeModbus(fail_at=2)
            data=inputs()
            data["proposed_charge"][0].update(start="21:30",end="22:00")
            with self.assertRaises(engine.ScheduleTransactionError):
                await engine.execute_plan(
                    host="127.0.0.1",port=502,
                    confirmation=engine.CONFIRM_PHRASE,
                    device_model="H2-10K-S3-A",control_firmware="v2.018",
                    transport=lambda *a,**k:fake,sleep=no_wait,**data)
            self.assertEqual(fake.writes,[(0x3606,0x151e),(0x3607,0x1600)])
            self.assertEqual(fake.registers[0x3606],0x151e)
            self.assertEqual(fake.registers[0x3607],0x1628)
        asyncio.run(run())

if __name__=="__main__":
    unittest.main()
