"""Read-only inspection: fake hardware only; every command path must stay FC03."""
import asyncio
import ast
from pathlib import Path
import unittest
from test_schedule_transaction import load, Reply
from test_tou_export_control import Inverter

module=load('export_inspection')


class ExportInspectionTests(unittest.TestCase):
    def device(self):
        device=Inverter();device.registers.update({0x365A:1100,0x365B:0,0x365C:0})
        return device

    def run_inspection(self,device):
        return module.inspect_export_controls(host='127.0.0.1',port=502,client_factory=lambda *a,**k:device)

    def test_consistent_reads_preserve_every_word_and_do_not_invent_watts(self):
        async def run():
            for mode in range(4):
                device=self.device();device.registers[0x365C]=mode;before=dict(device.registers)
                report=await self.run_inspection(device)
                self.assertEqual(report['status'],'readable_unverified')
                self.assertEqual(report['raw']['power_limit_0x365a'],1100)
                self.assertEqual(report['raw']['mode_0x365c'],mode)
                self.assertIsNone(report['export_limit_w'])
                for flag in ('write_sent','power_unit_verified','live_export_control_enabled','live_pv_curtailment_enabled'):
                    self.assertIs(report[flag],False)
                self.assertEqual(device.registers,before)
                self.assertEqual(device.writes,[])
                self.assertFalse(device.connected)
        asyncio.run(run())

    def test_invalid_response_or_unsupported_mode_fails_without_writes(self):
        async def run():
            for address,value in ((0x365A,65535),(0x365B,True),(0x365C,4)):
                device=self.device();device.registers[address]=value
                with self.assertRaises(module.ExportInspectionError):await self.run_inspection(device)
                self.assertEqual(device.writes,[]);self.assertFalse(device.connected)
        asyncio.run(run())

    def test_short_candidate_read_fails_without_retries(self):
        class Short(Inverter):
            async def read_holding_registers(self,address,count,device_id=1):
                if address==0x365A:return Reply([1100])
                return await super().read_holding_registers(address,count,device_id)
        async def run():
            device=Short()
            with self.assertRaises(module.ExportInspectionError):await self.run_inspection(device)
            self.assertEqual(device.writes,[]);self.assertFalse(device.connected)
        asyncio.run(run())

    def test_foreign_limit_or_disabled_schedule_edit_during_inspection_is_detected(self):
        class Changed(Inverter):
            def __init__(self,address):
                super().__init__();self.address=address;self.count=0
                self.registers.update({0x365A:1100,0x365B:0,0x365C:0})
            async def read_holding_registers(self,address,count,device_id=1):
                if address==0x365A:
                    self.count+=1
                    if self.count==2:self.registers[self.address]+=1
                return await super().read_holding_registers(address,count,device_id)
        async def run():
            for address in (0x365A,0x365C,0x3614):
                device=Changed(address)
                with self.assertRaises(module.ExportInspectionError):await self.run_inspection(device)
                self.assertEqual(device.writes,[]);self.assertFalse(device.connected)
        asyncio.run(run())

    def test_unsupported_profile_and_connection_failure_send_no_command(self):
        class Offline(Inverter):
            async def connect(self):return False
        async def run():
            for device in (Offline(),self.device()):
                device.registers[0x8F17]=9999
                with self.assertRaises(Exception):await self.run_inspection(device)
                self.assertEqual(device.writes,[]);self.assertFalse(device.connected)
        asyncio.run(run())

    def test_source_and_service_have_no_write_or_retry_paths(self):
        source=Path('custom_components/saj_h2_control_enhanced/export_inspection.py').read_text()
        tree=ast.parse(source)
        self.assertFalse(any(isinstance(n,ast.Attribute) and n.attr.startswith('write_') for n in ast.walk(tree)))
        self.assertNotIn('asyncio.sleep',source)
        init=ast.parse(Path('custom_components/saj_h2_control_enhanced/__init__.py').read_text())
        node=next(n for n in ast.walk(init) if isinstance(n,ast.AsyncFunctionDef) and n.name=='inspect_export_control')
        self.assertNotIn('async_refresh',ast.unparse(node))
        self.assertIn('async with pilot_lock',ast.unparse(node))


if __name__=='__main__':unittest.main()
