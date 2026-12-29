"""Bounded functional output-ceiling test at 0x3650; not a grid-code edit.

SAJ H2 protocol defines GridDischargePower as rated-power fraction, 0..1100.
Only reduce original 1100 to 303 (about 3 kW), then restore exactly 1100.
No export-mode, battery-limit, country, voltage/frequency or selector writes.
"""
import asyncio,json,sys,time
from pathlib import Path
from solar_export_pilot import Pilot,Journal,PilotError,BASE_EXPORT,TERMINAL,load_snapshot,validate_sun

CONFIRM='TEST TEMPORARY THREE KILOWATT PRODUCTION CEILING AND RESTORE'

def same_other_settings(actual,baseline,cap):
    if actual['power_protection'][-1]!=cap:return False
    normalized={**actual,'power_protection':actual['power_protection'][:3]+[baseline['power_protection'][-1]]}
    return normalized==baseline

class ProductionCeilingTrial(Pilot):
    async def prepare(self,host,port):
        if self.journal.path.exists():raise PilotError('Use a new ceiling-test directory')
        record={'schema':1,'source':'bounded_production_ceiling','host':host,'port':port,
            'status':'prepared','prepared_at':time.time(),'current_cap':1100,'pending_cap':None,
            'activation_attempted':False,'restore_attempted':False,'last_heartbeat':time.time()}
        client=await self.connect(record)
        try:
            guards=await self.guards(client);sample=await self.telemetry(client);validate_sun(sample)
            if guards['power_protection'][-1]!=1100 or guards['mode']!=0 or guards['fallback']!=1 or any(guards['charge'][:2]):
                raise PilotError('Expected original 1100 ceiling and idle self-consumption schedules')
            if await self.read(client,0x365A,3)!=BASE_EXPORT or guards!=await self.guards(client):
                raise PilotError('Other export control is active or settings changed')
            record.update(baseline=guards,preflight=sample)
            self.journal.save(record)
            self.journal.log('prepared',sample=sample,control_address='0x3650',before_raw=1100,
                target_raw=303,nominal_target_w=2999.7,activation_writes_sent=False)
        finally:client.close()

    async def write_cap(self,client,record,value,restoring=False):
        if record.get('source')!='bounded_production_ceiling' or value!=(1100 if restoring else 303):
            raise PilotError('Only the fixed downward ceiling test and exact restore are permitted')
        actual=(await self.read(client,0x3650,1))[0]
        if actual not in (record['current_cap'],record.get('pending_cap')):
            raise PilotError('External ceiling edit must be preserved')
        record['current_cap']=actual
        if actual==value:
            record['pending_cap']=None;self.journal.save(record);return
        key='restore_attempted' if restoring else 'activation_attempted'
        if record[key]:raise PilotError('Uncertain ceiling command must not be resent')
        if not restoring and not same_other_settings(await self.guards(client),record['baseline'],1100):
            raise PilotError('Other settings changed before lowering ceiling')
        record.update(pending_cap=value,last_heartbeat=time.time());record[key]=True
        self.journal.save(record)
        self.journal.log('write_intent',address='0x3650',value=value,restoring=restoring)
        reply=await client.write_register(address=0x3650,value=value,device_id=1)
        if reply is None or reply.isError():raise PilotError('Ceiling acknowledgement missing; no resend')
        if (await self.read(client,0x3650,1))[0]!=value:raise PilotError('Ceiling readback mismatch; no resend')
        record.update(current_cap=value,pending_cap=None);self.journal.save(record)
        self.journal.log('write_verified',address='0x3650',value=value,restoring=restoring)

    async def cleanup(self,record):
        if record['status'] in TERMINAL:return record
        client=await self.connect(record)
        try:
            guards=await self.guards(client)
            if any(guards[k]!=record['baseline'][k] for k in ('identity','firmware')):
                raise PilotError('Profile changed; no ceiling restoration command')
            record['status']='restoring';self.journal.save(record)
            await self.write_cap(client,record,1100,True)
            record.update(status='restored',guards_unchanged=await self.guards(client)==record['baseline'],
                export_unchanged=await self.read(client,0x365A,3)==BASE_EXPORT)
            self.journal.save(record);self.journal.log('restored',raw_ceiling=1100,
                guards_unchanged=record['guards_unchanged'],export_unchanged=record['export_unchanged'])
            return record
        finally:client.close()

    async def run(self,confirmation,interval=5):
        if confirmation!=CONFIRM:raise PilotError('Fixed ceiling-test confirmation required')
        client=None;failure=None
        try:
            with self.journal.lock():
                record=self.journal.load();alive=self.journal.directory/'watchdog-alive'
                if record['status']!='prepared' or time.time()-record['prepared_at']>180 or not alive.exists() or time.time()-alive.stat().st_mtime>20:
                    raise PilotError('Fresh preparation and independent watchdog required')
                client=await self.connect(record)
                if await self.guards(client)!=record['baseline'] or await self.read(client,0x365A,3)!=BASE_EXPORT:
                    raise PilotError('Fresh baseline changed')
                validate_sun(await self.telemetry(client))
                record.update(status='arming',restore_due=time.time()+380,last_heartbeat=time.time())
                self.journal.save(record)
                await self.write_cap(client,record,303)
                record['status']='running';self.journal.save(record)
            finish=self.monotonic()+360;last=self.monotonic();import_kwh=0.;adverse=0;reduced=0
            while self.monotonic()<finish:
                with self.journal.lock():
                    record=self.journal.load()
                    if record['status'] in TERMINAL:break
                    sample=await self.telemetry(client);ac=(await self.read(client,0x4049,1))[0]
                    current=self.monotonic();import_kwh+=max(0,sample['grid_w'])*max(0,current-last)/3600000;last=current
                    self.journal.log('sample',phase='ceiling',inverter_reported_ac_w=ac,import_kwh=round(import_kwh,6),**sample)
                    if not same_other_settings(await self.guards(client),record['baseline'],303) or await self.read(client,0x365A,3)!=BASE_EXPORT:
                        raise PilotError('Other settings changed during ceiling trial')
                    record.update(last_heartbeat=time.time(),measured_import_kwh=import_kwh)
                    adverse=adverse+1 if abs(sample['battery_w'])>2000 else 0
                    reduced=reduced+1 if sample['pv_w']<record['preflight']['pv_w']*.9 else 0
                    reason=None
                    if any(sample['faults']) or sample['run_mode']!=2:reason='status_or_fault_change'
                    elif import_kwh>=.03:reason='small_import_energy_cutoff'
                    elif adverse>=2:reason='battery_flow_cutoff'
                    elif reduced>=5:reason='sustained_generation_reduction_observed'
                    if reason:record['early_stop_reason']=reason
                    self.journal.save(record)
                    if reason:self.journal.log('early_stop',reason=reason);break
                await self.sleep(interval)
        except BaseException as exc:
            failure=exc;self.journal.log('trial_error',error=str(exc))
        finally:
            if client is not None:client.close()
            with self.journal.lock():
                record=self.journal.load()
                if record['status'] not in TERMINAL and record.get('activation_attempted'):
                    try:await self.cleanup(record)
                    except BaseException as exc:failure=failure or exc;self.journal.log('cleanup_needs_review',error=str(exc))
        if record['status']!='restored':raise PilotError('Ceiling restoration not verified')
        client=await self.connect(record);healthy=0
        try:
            finish=self.monotonic()+360
            while self.monotonic()<finish:
                sample=await self.telemetry(client);self.journal.log('sample',phase='after',**sample)
                healthy=healthy+1 if sample['run_mode']==2 and not any(sample['faults']) and sample['pv_w']>=record['preflight']['pv_w']*.85 else 0
                if healthy>=3:break
                await self.sleep(interval)
            record=self.journal.load();record['generation_recovered']=healthy>=3
            record['final_guards_unchanged']=await self.guards(client)==record['baseline']
            self.journal.save(record)
            if not record['generation_recovered'] or not record['final_guards_unchanged']:raise PilotError('Ceiling restored, but final generation/settings need review')
        finally:client.close()
        if failure:raise failure
        return record

async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory,action=sys.argv[1:3]
    if not directory.startswith('/config/.saj-h2-backups/production-ceiling-trial-'):raise PilotError('Unexpected test directory')
    trial=ProductionCeilingTrial(Journal(directory),AsyncModbusTcpClient,load_snapshot())
    if action=='prepare':
        entries=json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
        controls=[e for e in entries if e['domain']=='saj_h2_control_enhanced'];assert len(controls)==1
        for path in Path('/config/.storage').glob('saj_h2_live_action_*'):
            assert json.loads(path.read_text())['data']['status'] in ('idle','completed','stopped','stopped_with_changes')
        monitor=next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==controls[0]['data']['source_monitor_entry_id'])
        await trial.prepare(monitor['data']['host'],int(monitor['data'].get('port',502)))
    elif action=='run':await trial.run(sys.argv[3])
    elif action=='recover':return await trial.recover()
    else:raise PilotError('Unknown test action')
    return 0

if __name__=='__main__':sys.exit(asyncio.run(main()))
