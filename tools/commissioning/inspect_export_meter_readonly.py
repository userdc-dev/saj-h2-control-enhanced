"""Named protocol diagnostic reads only; no setting changes or broad scan."""
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

async def main():
    from pymodbus.client import AsyncModbusTcpClient
    entries=json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
    control=next(e for e in entries if e['domain']=='saj_h2_control_enhanced')
    monitor=next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==control['data']['source_monitor_entry_id'])
    client=AsyncModbusTcpClient(monitor['data']['host'],port=monitor['data'].get('port',502),timeout=4,retries=0)
    result={'at':datetime.now(timezone.utc).isoformat(),'write_sent':False,'phase':sys.argv[1] if len(sys.argv)>1 else 'inspection'}
    try:
        assert await client.connect()
        for name,address,count in (('settings_sequence',0x401B,1),('running_extension',0x401C,6),
                ('meter_mode_reported',0x4030,1),('meter_a_candidate',0xA03C,7),
                ('meter_b_candidate',0xA053,7),('export_raw',0x365A,3),('grid_signed_raw',0x40AD,1)):
            reply=await client.read_holding_registers(address=address,count=count,device_id=1)
            result[name]=None if reply is None or reply.isError() else reply.registers
        print(json.dumps(result),flush=True)
    finally:client.close()

asyncio.run(main())
