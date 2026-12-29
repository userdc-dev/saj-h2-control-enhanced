"""Same fixed 3 kW functional limit, FC16 one word instead of prior FC06.

No new register or power scope. Preserve the base ceiling engine and its exact
restoration policy; the transport refuses any other address/value/unit.
"""
import asyncio
import json
from pathlib import Path
import sys

from production_ceiling_trial import ProductionCeilingTrial, CONFIRM as BASE_CONFIRM
from solar_export_pilot import Journal, PilotError, load_snapshot
from stanus_export_trial import ReadRetryClient

CONFIRM = 'TEST SINGLE WORD FC16 GRID PORT OUTPUT LIMIT AND RESTORE'

class SingleWordFC16:
    def __init__(self, client): self.client = client
    def __getattr__(self, name): return getattr(self.client, name)
    async def write_register(self, address, value, device_id=1):
        if address != 0x3650 or value not in (303,1100) or device_id != 1:
            raise PilotError('FC16 comparison permits only the fixed ceiling and exact restoration')
        return await self.client.write_registers(address=address, values=[value], device_id=device_id)

class ProductionFC16Trial(ProductionCeilingTrial):
    async def connect(self, record):
        client = await super().connect(record)
        return ReadRetryClient(SingleWordFC16(client), self.journal, self.sleep)

    async def prepare(self, host, port):
        await super().prepare(host, port)
        record = self.journal.load()
        record['wire_function_code'] = 16
        record['wire_word_count'] = 1
        self.journal.save(record)
        self.journal.log('wire_format', function_code=16, word_count=1, only_address='0x3650')

    async def write_cap(self, client, record, value, restoring=False):
        if record.get('wire_function_code') != 16 or record.get('wire_word_count') != 1:
            raise PilotError('Expected fixed single-word FC16 comparison record')
        return await super().write_cap(client, record, value, restoring)

    async def run(self, confirmation, interval=15):
        if confirmation != CONFIRM:
            raise PilotError('Exact FC16 comparison confirmation required')
        return await super().run(BASE_CONFIRM, interval)

async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory, action = sys.argv[1:3]
    if not directory.startswith('/config/.saj-h2-backups/production-fc16-trial-'):
        raise PilotError('Unexpected comparison directory')
    trial = ProductionFC16Trial(Journal(directory), AsyncModbusTcpClient, load_snapshot())
    if action == 'prepare':
        entries = json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
        controls = [e for e in entries if e['domain']=='saj_h2_control_enhanced']
        assert len(controls)==1
        for path in Path('/config/.storage').glob('saj_h2_live_action_*'):
            assert json.loads(path.read_text())['data']['status'] in ('idle','completed','stopped','stopped_with_changes')
        monitor = next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==controls[0]['data']['source_monitor_entry_id'])
        await trial.prepare(monitor['data']['host'], int(monitor['data'].get('port',502)))
    elif action == 'run': await trial.run(sys.argv[3])
    elif action == 'recover': return await trial.recover()
    else: raise PilotError('Unknown action')
    return 0

if __name__ == '__main__': sys.exit(asyncio.run(main()))
