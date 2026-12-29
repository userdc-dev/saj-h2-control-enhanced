"""Exercise real local-mode transport: prompt readback, never repeat commands."""
import asyncio
import unittest
from test_schedule_transaction import FakeModbus, Reply, load

mode=load('supervised_write')

def arguments(device,sleep):
    return dict(host='127.0.0.1',port=502,confirmed_phrase=mode.CONFIRM_PHRASES[1],
                expected_mode=0,target_mode=1,device_model='H2-10K-S3-A',
                control_firmware='v2.018',client_factory=lambda *a,**k:device,sleep=sleep)

class ModeResponseTests(unittest.TestCase):
    def test_immediate_readback_has_no_mandatory_sleep_or_extra_write(self):
        async def run():
            device=FakeModbus();pauses=[]
            async def pause(seconds): pauses.append(seconds)
            result=await mode.run_supervised_tou_test(**arguments(device,pause))
            self.assertEqual(device.writes,[(0x3647,1)])
            self.assertEqual(pauses,[])
            self.assertEqual(result['verification_checks'],1)
            self.assertGreaterEqual(result['command_acknowledged_seconds'],0)
            self.assertGreaterEqual(result['settings_verified_seconds'],0)
            self.assertFalse(device.connected)
        asyncio.run(run())

    def test_delayed_visibility_waits_only_between_readbacks(self):
        class Delayed(FakeModbus):
            async def write_register(self,address,value,device_id=1):
                self.writes.append((address,value));return Reply([])
        async def run():
            device=Delayed();pauses=[]
            async def pause(seconds):
                pauses.append(seconds);device.registers[0x3647]=1
            result=await mode.run_supervised_tou_test(**arguments(device,pause))
            self.assertEqual(pauses,[2]);self.assertEqual(result['verification_checks'],2)
            self.assertEqual(device.writes,[(0x3647,1)])
        asyncio.run(run())

    def test_no_application_is_bounded_readonly_checks_no_rollback(self):
        class NoApply(FakeModbus):
            async def write_register(self,address,value,device_id=1):
                self.writes.append((address,value));return Reply([])
        async def run():
            device=NoApply();pauses=[]
            async def pause(seconds): pauses.append(seconds)
            with self.assertLogs(mode.__name__,level='ERROR'):
                with self.assertRaisesRegex(mode.SupervisedWriteError,'six readback checks'):
                    await mode.run_supervised_tou_test(**arguments(device,pause))
            self.assertEqual(pauses,[2]*5);self.assertEqual(device.writes,[(0x3647,1)])
            self.assertEqual(device.registers[0x3647],0)
        asyncio.run(run())

    def test_changed_schedule_or_lost_ack_stops_after_one_attempt(self):
        class Changed(FakeModbus):
            async def write_register(self,address,value,device_id=1):
                result=await super().write_register(address,value,device_id)
                self.registers[0x3614]=1
                return result
        class Lost(FakeModbus):
            async def write_register(self,address,value,device_id=1):
                await super().write_register(address,value,device_id);return None
        async def run():
            for device in (Changed(),Lost()):
                pauses=[]
                async def pause(seconds): pauses.append(seconds)
                with self.assertLogs(mode.__name__,level='ERROR'):
                    with self.assertRaises(mode.SupervisedWriteError):
                        await mode.run_supervised_tou_test(**arguments(device,pause))
                self.assertEqual(device.writes,[(0x3647,1)]);self.assertEqual(pauses,[])
                self.assertFalse(device.connected)
        asyncio.run(run())
