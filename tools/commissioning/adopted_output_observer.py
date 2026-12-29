"""Observe owner's existing 30.3% setting until a fixed Save-based deadline.

No activation writes. Adopt only raw303 on the original guarded baseline;
restore exactly1100 through the existing one-shot FC16 cleanup engine.
"""
import asyncio
from datetime import datetime
import json
from pathlib import Path
import sys
import time

from production_fc16_trial import ProductionFC16Trial
from production_ceiling_trial import same_other_settings
from solar_export_pilot import Journal,PilotError,BASE_EXPORT,load_snapshot

CONFIRM='OBSERVE OWNER SAVED OUTPUT LIMIT UNTIL SAVE PLUS TWENTY MINUTES AND RESTORE'

class AdoptedOutputObserver(ProductionFC16Trial):
    def __init__(self,*args,wall_time=time.time,**kwargs):
        super().__init__(*args,**kwargs)
        self.wall=wall_time

    async def recover(self):
        with self.journal.lock():
            if self.journal.load()['status']=='external_change_preserved':
                return 0
        return await super().recover()

    async def adopt(self,host,port,capture_directory,owner_saved_at):
        if self.journal.path.exists():raise PilotError('Use a fresh adoption directory')
        saved=datetime.fromisoformat(owner_saved_at)
        if saved.tzinfo is None:raise PilotError('Owner Save time needs timezone')
        saved_epoch=saved.timestamp()
        age=self.wall()-saved_epoch
        # Owner reported a minute, not exact seconds. Add one minute so the
        # deadline guarantees at least twenty minutes after that minute ends.
        deadline=saved_epoch+1260
        if not 0<=age<3600:raise PilotError('Owner Save timestamp is stale or in the future')
        original=json.loads((Path(capture_directory)/'journal.json').read_text())
        baseline=original['baseline']
        if baseline['power_protection'][-1]!=1100 or baseline['mode']!=0 or baseline['fallback']!=1 or any(baseline['charge'][:2]):
            raise PilotError('Expected original idle self-consumption baseline')
        record={'schema':1,'source':'bounded_production_ceiling','host':host,'port':port,
            'status':'running','prepared_at':self.wall(),'last_heartbeat':self.wall(),
            'current_cap':303,'pending_cap':None,'activation_attempted':False,
            'owner_activated':True,'restore_attempted':False,'wire_function_code':16,
            'wire_word_count':1,'baseline':baseline,'restore_due':deadline,
            'owner_saved_at':owner_saved_at,'owner_saved_epoch':saved_epoch,
            'deadline_uncertainty_seconds':60,'adopted_at':self.wall()}
        client=await self.connect(record)
        try:
            guards=await self.guards(client)
            if not same_other_settings(guards,baseline,303) or await self.read(client,0x365A,3)!=BASE_EXPORT:
                raise PilotError('Owner setting or original guarded baseline does not match')
            sample=await self.telemetry(client)
            if sample['run_mode']!=2 or any(sample['faults']) or not 97<=sample['soc']<=100 or abs(sample['battery_w'])>2000:
                raise PilotError('Need healthy inverter and full battery to adopt')
            record['preflight']=sample
            self.journal.save(record)
            self.journal.log('adopted_owner_setting',sample=sample,owner_saved_at=owner_saved_at,
                restore_due=deadline,activation_write_sent=False,current_cap=303)
        finally:client.close()

    async def write_cap(self,client,record,value,restoring=False):
        if not restoring or value!=1100:raise PilotError('Adopted observation permits restoration only')
        return await super().write_cap(client,record,value,True)

    async def watch(self,confirmation,interval=15):
        if confirmation!=CONFIRM:raise PilotError('Exact owner-observation confirmation required')
        client=None;failure=None;imported=0.;last=self.monotonic()
        try:
            with self.journal.lock():
                record=self.journal.load();alive=self.journal.directory/'watchdog-alive'
                if record['status']!='running' or not record.get('owner_activated') or not alive.exists() or self.wall()-alive.stat().st_mtime>20:
                    raise PilotError('Fresh owner adoption and independent watchdog required')
                client=await self.connect(record)
                self.journal.log('supervised_observation_started',owner_elapsed_seconds=self.wall()-record['owner_saved_epoch'])
            while self.wall()<record['restore_due']:
                with self.journal.lock():
                    record=self.journal.load()
                    if record['status']!='running':raise PilotError('Watchdog ended observation')
                    sample=await self.telemetry(client);ac=(await self.read(client,0x4049,1))[0]
                    current=self.monotonic();imported+=max(0,sample['grid_w'])*max(0,current-last)/3600000;last=current
                    self.journal.log('sample',phase='owner_saved_output',inverter_reported_ac_w=ac,
                        owner_elapsed_seconds=round(self.wall()-record['owner_saved_epoch'],2),
                        import_kwh=round(imported,6),**sample)
                    if not same_other_settings(await self.guards(client),record['baseline'],303) or await self.read(client,0x365A,3)!=BASE_EXPORT:
                        raise PilotError('Other setting changed during owner observation')
                    record.update(last_heartbeat=self.wall(),last_sample=sample,measured_import_kwh=imported)
                    reason=None
                    if sample['run_mode']!=2 or any(sample['faults']):reason='status_or_fault_change'
                    elif imported>=.03:reason='small_import_energy_cutoff'
                    elif abs(sample['battery_w'])>2000:reason='battery_flow_cutoff'
                    if reason:record['early_stop_reason']=reason
                    self.journal.save(record)
                    if reason:self.journal.log('early_stop',reason=reason);break
                await self.sleep(min(interval,max(0,record['restore_due']-self.wall())))
            record=self.journal.load()
            record['save_based_deadline_reached']=self.wall()>=record['restore_due'] and not record.get('early_stop_reason')
            self.journal.save(record)
        except BaseException as exc:
            failure=exc;self.journal.log('observation_error',error=str(exc))
        finally:
            if client is not None:client.close()
            with self.journal.lock():
                record=self.journal.load()
                if record['status']!='restored':
                    try:await self.cleanup(record)
                    except BaseException as exc:failure=failure or exc;self.journal.log('cleanup_needs_review',error=str(exc))
        if record['status']!='restored':raise PilotError('Owner output-setting restoration not verified')
        client=await self.connect(record)
        try:
            for _ in range(3):
                sample=await self.telemetry(client);self.journal.log('sample',phase='after',**sample)
                if sample['run_mode']!=2 or any(sample['faults']):raise PilotError('Restored setting, operation needs review')
                await self.sleep(5)
            record=self.journal.load()
            record['final_guards_unchanged']=await self.guards(client)==record['baseline']
            record['normal_operation_recovered']=True
            self.journal.save(record)
            if not record['final_guards_unchanged']:raise PilotError('Final settings changed')
        finally:client.close()
        if failure:raise failure
        return record

async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory,action=sys.argv[1:3]
    if not directory.startswith('/config/.saj-h2-backups/adopted-output-'):raise PilotError('Unexpected adoption directory')
    trial=AdoptedOutputObserver(Journal(directory),AsyncModbusTcpClient,load_snapshot())
    if action=='adopt':
        capture=Path(sys.argv[3])
        if not str(capture).startswith('/config/.saj-h2-backups/production-long-trial-'):raise PilotError('Unexpected baseline capture')
        entries=json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
        controls=[e for e in entries if e['domain']=='saj_h2_control_enhanced'];assert len(controls)==1
        monitor=next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==controls[0]['data']['source_monitor_entry_id'])
        await trial.adopt(monitor['data']['host'],int(monitor['data'].get('port',502)),capture,sys.argv[4])
    elif action=='watch':await trial.watch(sys.argv[3])
    elif action=='recover':return await trial.recover()
    else:raise PilotError('Unknown action')
    return 0

if __name__=='__main__':sys.exit(asyncio.run(main()))
