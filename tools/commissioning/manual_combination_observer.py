"""Read-only twenty-minute observation of owner's manual combination.

No inverter write methods. Records each setting change and its steady duration;
manual control remains with the owner. End-of-test restoration is a separate
owner-directed action, not performed by this reader.
"""
import asyncio,json,sys,time
from datetime import datetime,timezone
from pathlib import Path

from solar_export_pilot import decode_telemetry
from stanus_export_trial import ReadRetryClient

def stamp():return datetime.now(timezone.utc).isoformat()

class Log:
    def __init__(self,directory):self.directory=Path(directory)
    def log(self,kind,**values):
        event={'at':stamp(),'kind':kind,**values}
        with (self.directory/'observations.jsonl').open('a') as stream:
            stream.write(json.dumps(event)+'\n');stream.flush()
        print(json.dumps(event),flush=True)

async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory=Path(sys.argv[1])
    if not str(directory).startswith('/config/.saj-h2-backups/manual-combination-'):
        raise ValueError('Unexpected read-only observation directory')
    if (directory/'metadata.json').exists():raise RuntimeError('Never overwrite an old observation')
    entries=json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
    controls=[e for e in entries if e['domain']=='saj_h2_control_enhanced'];assert len(controls)==1
    monitor=next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==controls[0]['data']['source_monitor_entry_id'])
    meta={'started_at':stamp(),'duration_seconds':1200,'read_only':True,'inverter_write_sent':False,
          'owner_manual_control':True,'status':'observing'}
    (directory/'metadata.json').write_text(json.dumps(meta,indent=2))
    log=Log(directory)
    native=AsyncModbusTcpClient(monitor['data']['host'],port=monitor['data'].get('port',502),timeout=4,retries=0)
    client=ReadRetryClient(native,log,asyncio.sleep)
    async def read(address,count):
        reply=await client.read_holding_registers(address=address,count=count,device_id=1)
        if reply is None or reply.isError() or len(reply.registers)!=count:
            raise RuntimeError('Invalid read at '+hex(address))
        return list(reply.registers)
    finish=time.monotonic()+1200
    last=None;steady=time.monotonic();samples=0;changes=0;identified=False
    try:
        while time.monotonic()<finish:
            try:
                if not native.connected and not await native.connect():raise ConnectionError('Cannot reach inverter')
                if not identified:
                    log.log('profile',identity=await read(0x8F00,3),firmware=await read(0x8F17,6),read_only=True)
                    identified=True
                words=await read(0x3644,57)
                masks=await read(0x3604,2)
                config={'mode':words[3],'output_limit_raw':words[12],
                    'export_raw':words[22:25],'fallback':words[27],
                    'battery_export_permission':words[28],'charge_discharge_masks':masks}
                signature=(tuple(words),tuple(masks))
                if signature!=last:
                    if last is not None:
                        changed=[{'address':hex(0x3644+i),'before':a,'after':b}
                            for i,(a,b) in enumerate(zip(last[0],words)) if a!=b]
                        log.log('manual_setting_change',changed=changed,masks_before=list(last[1]),
                            masks_after=masks,config=config,inverter_write_sent=False)
                        changes+=1
                    else:log.log('manual_configuration',config=config,settings_words=words,read_only=True)
                    last=signature;steady=time.monotonic()
                blocks={}
                for key,address,count in (('status',0x4004,9),('battery',0x4069,7),('pv',0x4071,9),('site',0x40A0,14)):
                    blocks[key]=await read(address,count)
                sample=decode_telemetry(blocks)
                ac=(await read(0x4049,1))[0]
                log.log('sample',phase='manual_combination',config=config,
                    steady_seconds=round(time.monotonic()-steady,2),
                    inverter_reported_ac_w=ac,read_only=True,**sample)
                samples+=1
            except Exception as exc:
                log.log('read_error',error=str(exc),inverter_write_sent=False)
                native.close()
            await asyncio.sleep(min(15,max(0,finish-time.monotonic())))
    finally:native.close()
    meta.update(status='completed',ended_at=stamp(),samples=samples,manual_setting_changes=changes)
    (directory/'metadata.json').write_text(json.dumps(meta,indent=2))
    log.log('observation_completed',samples=samples,manual_setting_changes=changes,
        inverter_write_sent=False,owner_manual_control=True)

if __name__=='__main__':asyncio.run(main())
