"""FC03-only capture of the documented settings page around export controls.

Used to compare the app's separate Soft/Hard selector. No guessed setter,
write operation, credential access, register sweep or automatic setting restore.
The fixed 0x3644..0x367C page is from SAJ H2 protocol pp44-48 / English54-58.
"""
import asyncio
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys
import time
import types

START=0x3644
COUNT=0x367C-START+1

def stamp():return datetime.now(timezone.utc).isoformat()
def signed(n):return n-65536 if n&32768 else n

def changes(before,after):
    if len(before)!=COUNT or len(after)!=COUNT:raise ValueError('Incomplete settings page')
    return [{'address':hex(START+i),'before':a,'after':b,'changed_bits':hex(a^b)}
            for i,(a,b) in enumerate(zip(before,after)) if a!=b]

async def read(client,address,count):
    result=await client.read_holding_registers(address=address,count=count,device_id=1)
    if result is None or result.isError() or len(result.registers)!=count:
        raise RuntimeError('Unavailable read at '+hex(address))
    if any(type(n)is not int or not 0<=n<=65535 for n in result.registers):
        raise RuntimeError('Invalid words at '+hex(address))
    return list(result.registers)

async def telemetry(client):
    status=await read(client,0x4004,9)
    bat=await read(client,0x4069,7)
    pv=await read(client,0x4071,9)
    site=await read(client,0x40A0,14)
    return {'run_mode':status[0],'faults':status[1:],'soc':bat[6]/100,
            'battery_w':signed(bat[4]),'pv_w':pv[2]+pv[5]+pv[8],
            'load_w':signed(site[0]),'grid_w':signed(site[13])}

def snapshot_reader():
    root=Path('/config/custom_components/saj_h2_control_enhanced')
    package=types.ModuleType('hard_selector_readonly');package.__path__=[str(root)]
    sys.modules[package.__name__]=package
    for name in ('const','tou_protocol','schedule_transaction','tou_export_control'):
        spec=importlib.util.spec_from_file_location(package.__name__+'.'+name,root/(name+'.py'))
        mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    return sys.modules[package.__name__+'.tou_export_control']._snapshot

def pack(snapshot):
    raw,permission,identity,firmware=snapshot
    return {'charge':list(raw[0]),'discharge':list(raw[1]),'mode':raw[2].mode,
            'fallback':raw[2].fallback,'permission':permission,
            'identity':list(identity),'firmware':list(firmware)}

async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory=Path(sys.argv[1]);action=sys.argv[2]
    if not str(directory).startswith('/config/.saj-h2-backups/hard-selector-inspection-'):
        raise ValueError('Unexpected capture directory')
    entries=json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
    controllers=[e for e in entries if e['domain']=='saj_h2_control_enhanced'];assert len(controllers)==1
    controller=controllers[0]
    monitor=next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==controller['data']['source_monitor_entry_id'])
    client=AsyncModbusTcpClient(monitor['data']['host'],port=monitor['data'].get('port',502),timeout=4,retries=0)
    get_snapshot=snapshot_reader()
    try:
        assert await client.connect()
        if action=='capture':
            path=directory/'baseline.json'
            if path.exists():raise RuntimeError('Never replace the original selector baseline')
            before=await get_snapshot(client)
            first=await read(client,START,COUNT)
            second=await read(client,START,COUNT)
            if first!=second or before!=await get_snapshot(client):
                raise RuntimeError('Settings changed while capturing baseline')
            export=first[0x365A-START:0x365C-START+1]
            if export!=[1100,0,0]:raise RuntimeError('Expected restored inactive export baseline')
            payload={'at':stamp(),'write_sent':False,'settings_start':hex(START),'settings_words':first,
                     'export_raw':export,'full_snapshot':pack(before),'telemetry':await telemetry(client)}
            path.write_text(json.dumps(payload,indent=2))
            print(json.dumps({'baseline_saved':str(path),'at':payload['at'],'export_raw':export,
                'telemetry':payload['telemetry'],'read_only':True}),flush=True)
        elif action=='observe':
            baseline=json.loads((directory/'baseline.json').read_text())
            deadline=time.monotonic()+600
            with (directory/'observations.jsonl').open('a') as stream:
                while time.monotonic()<deadline:
                    try:
                        words=await read(client,START,COUNT)
                        event={'at':stamp(),'changes':changes(baseline['settings_words'],words),
                               'export_raw':words[0x365A-START:0x365C-START+1],
                               **await telemetry(client),'write_sent':False}
                    except Exception as exc:
                        event={'at':stamp(),'error':str(exc),'write_sent':False}
                    stream.write(json.dumps(event)+'\n');stream.flush()
                    await asyncio.sleep(5)
            print('Read-only selector observation finished',flush=True)
        elif action=='compare':
            baseline=json.loads((directory/'baseline.json').read_text())
            words=await read(client,START,COUNT)
            print(json.dumps({'at':stamp(),'changes':changes(baseline['settings_words'],words),
                'export_raw':words[0x365A-START:0x365C-START+1],
                'full_snapshot':pack(await get_snapshot(client)),
                'telemetry':await telemetry(client),'write_sent':False}),flush=True)
        else:raise ValueError('Unknown read-only action')
    finally:client.close()

if __name__=='__main__':asyncio.run(main())
