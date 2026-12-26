"""Full-capacity TOU regression using fake Modbus only."""
import asyncio
import unittest
from test_schedule_transaction import FakeModbus, engine, inputs, no_wait

class MultiSlotRegression(unittest.TestCase):
    def test_full_capacity_roundtrip_and_independent_edit_delete(self):
        async def run():
            fake = FakeModbus(mode=1)
            async def save(data):
                return await engine.execute_plan(
                    host="127.0.0.1", port=502,
                    confirmation=engine.CONFIRM_PHRASE,
                    device_model="H2-10K-S3-A", control_firmware="v2.018",
                    transport=lambda *a, **k: fake, sleep=no_wait, **data)
            def rows(offset):
                return [{"slot": i+1, "start": f"{2*i+offset:02}:00",
                         "end": f"{2*i+offset+1:02}:00",
                         "days": ["Mon"], "percent": 30+i}
                        for i in range(7)]
            charge, discharge = rows(0), rows(1)
            data = inputs()
            data.update(proposed_charge=charge, proposed_discharge=discharge)
            result = await save(data)
            self.assertEqual(result["status"], "SCHEDULE_VERIFIED_BY_MODBUS")
            self.assertEqual(fake.registers[0x3604], 127)
            self.assertEqual(fake.registers[0x3605], 127)
            for base, group in ((0x3606, charge), (0x361b, discharge)):
                for i, row in enumerate(group):
                    self.assertEqual(fake.registers[base+3*i], engine.clock(row["start"]))
                    self.assertEqual(fake.registers[base+3*i+1], engine.clock(row["end"]))
                    self.assertEqual(fake.registers[base+3*i+2], 256+row["percent"])
            before = dict(fake.registers)
            snap = await engine.read_full(fake)
            data.update(expected_charge=engine.active_rows(snap[2], "charge"),
                        expected_discharge=engine.active_rows(snap[2], "discharge"))
            charge[3]["percent"] = 55
            discharge.pop(4)
            fake.writes.clear()
            await save(data)
            changed = {k for k,v in before.items() if fake.registers[k]!=v}
            self.assertEqual(changed, {0x3606+3*3+2, 0x3605})
            self.assertEqual(fake.registers[0x3605], 111)
            self.assertEqual(fake.registers[0x3647], 1)
            self.assertEqual(fake.registers[0x365f], before[0x365f])
            snap = await engine.read_full(fake)
            self.assertEqual(len(engine.active_rows(snap[2], "charge")), 7)
            self.assertEqual(len(engine.active_rows(snap[2], "discharge")), 6)
        asyncio.run(run())

    def test_same_direction_overlap_rejected_without_writes(self):
        async def run():
            fake = FakeModbus(mode=1)
            data = inputs()
            data["proposed_charge"].append(dict(data["proposed_charge"][0], slot=2))
            with self.assertRaisesRegex(engine.ScheduleTransactionError, "Overlapping"):
                engine.build_plan(await engine.read_full(fake), **data)
            self.assertEqual(fake.writes, [])
        asyncio.run(run())

    def test_eighth_slot_rejected(self):
        async def run():
            fake = FakeModbus()
            data = inputs()
            data["proposed_charge"].append(dict(data["proposed_charge"][0], slot=8))
            with self.assertRaises(engine.ScheduleTransactionError):
                engine.build_plan(await engine.read_full(fake), **data)
            self.assertEqual(fake.writes, [])
        asyncio.run(run())
