import asyncio
import importlib.util
from pathlib import Path
import sys
import test_production_ceiling_trial as ceiling_tests
from test_solar_export_pilot import Device
for _name in ('stanus_export_trial','production_fc16_trial'):
    if _name not in sys.modules:
        _spec=importlib.util.spec_from_file_location(_name,Path(__file__).resolve().parents[1]/'tools/commissioning'/(_name+'.py'))
        _module=importlib.util.module_from_spec(_spec)
        sys.modules[_name]=_module
        _spec.loader.exec_module(_module)
from production_fc16_trial import ProductionFC16Trial, SingleWordFC16, CONFIRM
from solar_export_pilot import PilotError

class WireDevice(ceiling_tests.CeilingDevice):
    async def write_register(self, address, value, device_id):
        raise AssertionError('FC06 must not be used in this comparison')
    async def write_registers(self, address, values, device_id):
        assert len(values)==1
        self.fc16_calls.append((address,list(values)))
        return await Device.write_register(self,address,values[0],device_id)

class Tests(ceiling_tests.Tests):
    def setUp(self):
        super().setUp()
        self.device=WireDevice()
        self.trial=ProductionFC16Trial(self.journal,lambda *a,**k:self.device,self.trial.snapshot,
                                      self.trial.sleep,lambda:self.tick)

    # The inherited cases cover the same base engine through the FC16 adapter.
    def test_only_lowered_ceiling_and_exact_restore_with_early_end(self):
        async def run():
            await self.prepare()
            result=await self.trial.run(CONFIRM)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[303]),(0x3650,[1100])])
            self.assertTrue(result['generation_recovered'])
            self.assertTrue(result['final_guards_unchanged'])
        asyncio.run(run())

    def test_lost_activation_ack_is_undone_without_resend(self):
        async def run():
            await self.prepare()
            self.device.fail=(0x3650,303)
            with self.assertRaises(TimeoutError): await self.trial.run(CONFIRM)
            self.assertEqual(self.device.fc16_calls,[(0x3650,[303]),(0x3650,[1100])])
            self.assertEqual(self.journal.record['status'],'restored')
        asyncio.run(run())

    def test_other_power_word_change_blocks_activation(self):
        async def run():
            await self.prepare()
            self.device.words[0x364D]=500
            with self.assertRaises(PilotError): await self.trial.run(CONFIRM)
            self.assertEqual(self.device.fc16_calls,[])
        asyncio.run(run())

    def test_transport_rejects_neighbour_or_arbitrary_value(self):
        async def run():
            transport=SingleWordFC16(self.device)
            for address,value in ((0x364F,303),(0x3650,750)):
                with self.assertRaises(PilotError): await transport.write_register(address,value)
            self.assertEqual(self.device.fc16_calls,[])
        asyncio.run(run())

if __name__=='__main__':
    import unittest
    unittest.main()
