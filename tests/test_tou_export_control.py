"""Offline permission-write safety tests. Fake transport only, no network."""
import asyncio
import unittest

from test_schedule_transaction import FakeModbus, Reply, load, no_wait, BASE_CHARGE, BASE_DISCHARGE

export = load('tou_export_control')


class Inverter(FakeModbus):
    def __init__(self, *, permission=0, mode=0):
        super().__init__(mode=mode)
        self.registers.update({0x3660: permission, 0x3644: 15, 0x3645: 10,
                               0x3646: 100, 0x364D: 1100, 0x364E: 1100,
                               0x364F: 1100, 0x3650: 1100, 0x365A: 700, 0x365C: 1})
        self.registers.update({0x8F00+i:v for i,v in enumerate((91,9900,0))})
        self.registers.update({0x8F17+i:v for i,v in enumerate((5042,2018,65535,2100,1001,1001))})


def arguments(device, target=1, mode=0):
    return dict(host='127.0.0.1', port=502, target=target, expected_permission=1-target,
                expected_mode=mode, expected_fallback=1, expected_charge=BASE_CHARGE,
                expected_discharge=BASE_DISCHARGE, confirmation=export.CONFIRMATIONS[target],
                device_model='H2-10K-S3-A', control_firmware='v2.018',
                client_factory=lambda *a, **k: device, sleep=no_wait)


class TOUExportTests(unittest.TestCase):
    def test_enable_disable_one_word_only_preserves_protections_and_raw_slots(self):
        async def run():
            for target, mode in ((1, 0), (0, 1)):
                device = Inverter(permission=1-target, mode=mode)
                before = dict(device.registers)
                result = await export.run_export_control(**arguments(device, target, mode))
                self.assertEqual(result['status'], 'TOU_EXPORT_VERIFIED_BY_MODBUS')
                self.assertEqual(device.writes, [(0x3660, target)])
                self.assertEqual(device.registers, {**before, 0x3660: target})
                self.assertTrue(result['mode_unchanged'] and result['fallback_unchanged'])
                self.assertTrue(result['charge_and_discharge_unchanged'])
                self.assertFalse(device.connected)
        asyncio.run(run())

    def test_invalid_authorization_profile_values_and_stale_baseline_write_nothing(self):
        async def run():
            cases = [dict(confirmation=''), dict(confirmation=export.CONFIRMATIONS[0]),
                     dict(target=True), dict(expected_permission=False), dict(port=True),
                     dict(device_model='H2-8K-S3-A'), dict(control_firmware='v2.019'),
                     dict(expected_charge=[]), dict(expected_discharge=[]),
                     dict(expected_mode=1), dict(expected_fallback=0)]
            for change in cases:
                device = Inverter()
                with self.subTest(change=change):
                    with self.assertRaises(export.TOUExportError):
                        await export.run_export_control(**{**arguments(device), **change})
                    self.assertEqual(device.writes, [])
        asyncio.run(run())

    def test_unsupported_device_mode_or_permission_fails_closed(self):
        async def run():
            for device in (Inverter(mode=2), Inverter(permission=2),
                           Inverter(permission=True), Inverter(permission=65535)):
                with self.subTest(registers=device.registers):
                    with self.assertRaises(export.TOUExportError):
                        await export.run_export_control(**arguments(device))
                    self.assertEqual(device.writes, [])
        asyncio.run(run())

    def test_concurrent_permission_or_inactive_word_changes_detected(self):
        class Conflict(Inverter):
            def __init__(self, at_read, address):
                super().__init__()
                self.at_read, self.address, self.reads = at_read, address, 0
            async def read_holding_registers(self, address, count, device_id=1):
                self.reads += 1
                if self.reads == self.at_read:
                    self.registers[self.address] += 1
                return await super().read_holding_registers(address, count, device_id)
        async def run():
            # Twelve reads: identity/firmware plus permission-bracketed full double-snapshot.
            for at_read, address, count in ((2, 0x3660, 0), (13, 0x3660, 0),
                                             (25, 0x3614, 1), (25, 0x365F, 1),
                                             (13, 0x8F18, 0), (25, 0x8F00, 1)):
                device = Conflict(at_read, address)
                with self.subTest(at_read=at_read, address=address):
                    with self.assertRaises(export.TOUExportError):
                        await export.run_export_control(**arguments(device))
                    self.assertEqual(len(device.writes), count)
        asyncio.run(run())

    def test_live_profile_is_checked_even_with_valid_caller_model_strings(self):
        async def run():
            for address, value in ((0x8F00,92),(0x8F01,8000),(0x8F17,5043),
                                   (0x8F18,2019),(0x8F00,True)):
                device=Inverter();device.registers[address]=value
                with self.subTest(address=address,value=value):
                    with self.assertRaises(export.TOUExportError):
                        await export.run_export_control(**arguments(device))
                    self.assertEqual(device.writes,[])
        asyncio.run(run())

    def test_lost_ack_or_timeout_after_application_never_retries_or_rolls_back(self):
        class LostAck(Inverter):
            async def write_register(self, address, value, device_id=1):
                await super().write_register(address, value, device_id)
                return None
        class Timeout(Inverter):
            async def write_register(self, address, value, device_id=1):
                await super().write_register(address, value, device_id)
                raise TimeoutError('ack lost')
        async def run():
            for device in (LostAck(), Timeout()):
                with self.assertRaisesRegex(export.TOUExportError, 'uncertain.*do not retry'):
                    await export.run_export_control(**arguments(device))
                self.assertEqual(device.writes, [(0x3660, 1)])
                self.assertEqual(device.registers[0x3660], 1)
                self.assertFalse(device.connected)
        asyncio.run(run())

    def test_ack_without_application_and_bad_post_read_stop_after_one_write(self):
        class NoApply(Inverter):
            async def write_register(self, address, value, device_id=1):
                self.writes.append((address, value))
                return Reply([])
        class BadRead(Inverter):
            async def read_holding_registers(self, address, count, device_id=1):
                if self.writes:
                    return Reply([])
                return await super().read_holding_registers(address, count, device_id)
        async def run():
            for device in (NoApply(), BadRead()):
                with self.assertRaisesRegex(export.TOUExportError, 'do not retry'):
                    await export.run_export_control(**arguments(device))
                self.assertEqual(device.writes, [(0x3660, 1)])
                self.assertFalse(device.connected)
        asyncio.run(run())

    def test_cancellation_after_attempt_requires_review_without_restore(self):
        class Cancel(Inverter):
            async def write_register(self, address, value, device_id=1):
                await super().write_register(address, value, device_id)
                raise asyncio.CancelledError()
        async def run():
            device = Cancel()
            with self.assertLogs(export.__name__, level='WARNING'):
                with self.assertRaises(asyncio.CancelledError):
                    await export.run_export_control(**arguments(device))
            self.assertEqual(device.writes, [(0x3660, 1)])
            self.assertFalse(device.connected)
        asyncio.run(run())

    def test_read_failure_before_attempt_sends_no_write(self):
        class BadRead(Inverter):
            async def read_holding_registers(self, address, count, device_id=1):
                raise OSError('no readback')
        async def run():
            device = BadRead()
            with self.assertRaisesRegex(export.TOUExportError, 'before any write'):
                await export.run_export_control(**arguments(device))
            self.assertEqual(device.writes, [])
            self.assertFalse(device.connected)
        asyncio.run(run())
