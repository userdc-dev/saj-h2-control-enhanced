"""FC03 only: compare named export-controller prerequisites with live feedback."""
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path


async def main():
    from pymodbus.client import AsyncModbusTcpClient
    entries = json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
    controls = [e for e in entries if e['domain'] == 'saj_h2_control_enhanced']
    assert len(controls) == 1
    source = controls[0]['data']['source_monitor_entry_id']
    monitor = next(e for e in entries if e['domain'] == 'saj_h2_safe' and e['entry_id'] == source)
    client = AsyncModbusTcpClient(monitor['data']['host'], port=monitor['data'].get('port', 502), timeout=4, retries=0)
    blocks = (('profile', 0x8F00, 3), ('meter_wiring_and_address', 0x3630, 2),
              ('reverse_flow_master_slave_enable', 0x3635, 1),
              ('reported_meter_mode', 0x4030, 1), ('export_settings', 0x365A, 3),
              ('app_mode_setting', 0x3647, 1), ('app_mode_feedback', 0x4022, 1),
              ('power_limits', 0x364D, 4), ('meter_a', 0xA03C, 7),
              ('site_power', 0x40A0, 14), ('status_faults', 0x4004, 9))
    result = {'write_sent': False, 'snapshots': []}
    try:
        assert await client.connect()
        for _ in range(2):
            snapshot = {'at': datetime.now(timezone.utc).isoformat()}
            for name, address, count in blocks:
                reply = await client.read_holding_registers(address=address, count=count, device_id=1)
                if reply is None or reply.isError() or len(reply.registers) != count:
                    raise RuntimeError('Invalid FC03 read at ' + hex(address))
                snapshot[name] = list(reply.registers)
            assert snapshot['profile'] == [91, 9900, 0], 'Unexpected inverter profile'
            result['snapshots'].append(snapshot)
        print(json.dumps(result), flush=True)
    finally:
        client.close()


asyncio.run(main())
