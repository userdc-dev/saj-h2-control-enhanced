"""Adopt the owner's already-active 5 kW trial; observe and restore export Off.

Never writes an activation target or guesses the app's selector register.
Only inherited exact-baseline cleanup writes 365C=0 then 365A=1100.
"""
import asyncio
from datetime import datetime
import json
from pathlib import Path
import sys
import time

from solar_export_pilot import Pilot, Journal, PilotError, BASE_EXPORT, TERMINAL, load_snapshot


class AppGenerationTrial(Pilot):
    async def adopt(self, host, port, capture_directory):
        if self.journal.path.exists():raise PilotError('Use a new trial directory')
        capture=Path(capture_directory)
        saved=json.loads((capture/'baseline.json').read_text())
        if saved['export_raw']!=BASE_EXPORT:raise PilotError('Original Off baseline unavailable')
        first_seen=time.time()
        for line in (capture/'observations.jsonl').read_text().splitlines():
            event=json.loads(line)
            if event.get('export_raw')==[505,0,1]:
                first_seen=datetime.fromisoformat(event['at']).timestamp();break
        if not 0<=time.time()-first_seen<=3600:raise PilotError('App trial timestamp is stale')
        record={'schema':1,'host':host,'port':port,'status':'adopted_waiting',
            'source':'owner_saved_generation_limit','target_raw':505,'requested_target_w':5000,
            'function_code':6,'export_baseline':list(BASE_EXPORT),'current':[505,0,1],
            'attempts':[],'restore_attempts':[],'pending':None,'last_heartbeat':time.time(),
            'restore_due':time.time()+360,'first_seen_power_setting_epoch':first_seen,
            'selector_observation_started_epoch':time.time(),
            'app_selector_reported':'Hard export limit','app_selector_written_by_assistant':False,
            'preflight':saved['telemetry']}
        client=await self.connect(record)
        try:
            guards=await self.guards(client)
            if any(guards[k]!=v for k,v in saved['full_snapshot'].items()):
                raise PilotError('TOU/profile changed since original capture')
            words=saved['settings_words'];start=0x3644
            for key,address,count in (('soc_protection',0x3644,3),('power_protection',0x364D,4),('other_limit',0x3676,1)):
                if guards[key]!=words[address-start:address-start+count]:
                    raise PilotError('Protection changed since original capture')
            if await self.read(client,0x365A,3)!=[505,0,1] or guards!=await self.guards(client) or await self.read(client,0x365A,3)!=[505,0,1]:
                raise PilotError('Expected stable owner-saved 5 kW active setting')
            record['baseline']=guards
            record['adopted_sample']=await self.telemetry(client)
            self.journal.save(record)
            self.journal.log('adopted_app_trial',sample=record['adopted_sample'],
                export_raw=[505,0,1],restore_due=record['restore_due'],activation_writes_sent=False)
        finally:client.close()

    async def watch(self, interval=5, recovery_seconds=360):
        client=None
        failure=None
        try:
            with self.journal.lock():
                record=self.journal.load()
                if record['status'] in TERMINAL:return record
                alive=self.journal.directory/'watchdog-alive'
                if not alive.exists() or time.time()-alive.stat().st_mtime>20:
                    raise PilotError('Independent cleanup watchdog is required')
                if record['status']!='adopted_waiting':raise PilotError('Trial already owned by another worker')
                client=await self.connect(record)
                record.update(status='running',last_heartbeat=time.time())
                self.journal.save(record)
            finish=self.monotonic()+max(0,min(360,record['restore_due']-time.time()))
            adverse=0
            while self.monotonic()<finish:
                with self.journal.lock():
                    record=self.journal.load()
                    if record['status'] in TERMINAL:break
                    sample=await self.telemetry(client)
                    ac=await self.read(client,0x4049,1)
                    self.journal.log('sample',phase='app_generation_limit',inverter_reported_ac_w=ac[0],**sample)
                    if await self.read(client,0x365A,3)!=[505,0,1] or await self.guards(client)!=record['baseline']:
                        raise PilotError('Outside settings change during app trial')
                    record['last_heartbeat']=time.time()
                    reason=None
                    if any(sample['faults']):reason='fault_observed'
                    elif sample['run_mode']!=2:reason='inverter_left_running_state'
                    adverse=adverse+1 if sample['grid_w']>700 or abs(sample['battery_w'])>1500 or sample['pv_w']<500 else 0
                    if adverse>=2:reason='sustained_import_battery_flow_or_pv_cutoff'
                    if reason:
                        record['early_stop_reason']=reason;record['stop_sample']=sample
                        self.journal.save(record)
                        self.journal.log('early_stop',reason=reason,sample=sample)
                        break
                    self.journal.save(record)
                await self.sleep(interval)
        except BaseException as exc:
            failure=exc
            self.journal.log('observation_error',error=str(exc))
        finally:
            if client is not None:client.close()
            with self.journal.lock():
                record=self.journal.load()
                if record['status'] not in TERMINAL:
                    try:await self.cleanup(record)
                    except BaseException as exc:
                        self.journal.log('cleanup_needs_review',error=str(exc))
                        failure=failure or exc
        if record['status']!='restored':raise PilotError('App trial export cleanup not verified')
        client=await self.connect(record)
        healthy=0
        try:
            finish=self.monotonic()+recovery_seconds
            while self.monotonic()<finish:
                sample=await self.telemetry(client)
                self.journal.log('sample',phase='after',**sample)
                healthy=healthy+1 if sample['run_mode']==2 and not any(sample['faults']) and sample['pv_w']>=2500 else 0
                if healthy>=3:break
                await self.sleep(interval)
            record=self.journal.load();record['normal_operation_recovered']=healthy>=3
            record['final_guards_unchanged']=await self.guards(client)==record['baseline']
            record['final_export_raw']=await self.read(client,0x365A,3)
            self.journal.save(record)
            if not record['normal_operation_recovered'] or not record['final_guards_unchanged'] or record['final_export_raw']!=BASE_EXPORT:
                raise PilotError('Export restored but final operating state needs review')
        finally:client.close()
        if failure is not None:raise failure
        return record


async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory,action=sys.argv[1:3]
    if not directory.startswith('/config/.saj-h2-backups/app-generation-trial-'):
        raise PilotError('Unexpected app trial directory')
    trial=AppGenerationTrial(Journal(directory),AsyncModbusTcpClient,load_snapshot())
    if action=='adopt':
        entries=json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
        controls=[e for e in entries if e['domain']=='saj_h2_control_enhanced'];assert len(controls)==1
        for path in Path('/config/.storage').glob('saj_h2_live_action_*'):
            assert json.loads(path.read_text())['data']['status'] in ('idle','completed','stopped','stopped_with_changes')
        monitor=next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==controls[0]['data']['source_monitor_entry_id'])
        await trial.adopt(monitor['data']['host'],int(monitor['data'].get('port',502)),sys.argv[3])
    elif action=='watch':await trial.watch()
    elif action=='recover':return await trial.recover()
    else:raise PilotError('Unknown app trial action')
    return 0

if __name__=='__main__':sys.exit(asyncio.run(main()))
