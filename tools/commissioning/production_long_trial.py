"""Fixed twenty-minute delay comparison at the confirmed grid-port output field.

Same 0x3650=303 -> 1100 single-word FC16 scope as the short comparison. Do not
end merely because afternoon PV declines: hold for twenty minutes unless an
operational/import cutoff or outside edit requires cleanup. No repeated writes.
"""
import asyncio
import json
from pathlib import Path
import sys
import time

from production_fc16_trial import ProductionFC16Trial
from production_ceiling_trial import same_other_settings
from solar_export_pilot import Journal, PilotError, BASE_EXPORT, TERMINAL, load_snapshot, validate_sun

CONFIRM = 'TEST TWENTY MINUTE GRID PORT OUTPUT LIMIT AND RESTORE'
DURATION = 1200

class LongProductionTrial(ProductionFC16Trial):
    async def prepare(self, host, port):
        await super().prepare(host, port)
        record = self.journal.load()
        record.update(planned_duration_seconds=DURATION,
            purpose='wait_four_five_minute_cycles_without_reissuing_setpoint')
        self.journal.save(record)
        self.journal.log('long_window_prepared', seconds=DURATION, value=303,
                         automatic_restore=1100, activation_write_sent=False)

    async def run(self, confirmation, interval=15):
        if confirmation != CONFIRM:
            raise PilotError('Exact twenty-minute comparison confirmation required')
        client = None
        failure = None
        try:
            with self.journal.lock():
                record = self.journal.load()
                alive = self.journal.directory/'watchdog-alive'
                if (record.get('planned_duration_seconds') != DURATION or
                    record['status'] != 'prepared' or time.time()-record['prepared_at'] > 180 or
                    not alive.exists() or time.time()-alive.stat().st_mtime > 20):
                    raise PilotError('Fresh twenty-minute preparation and host watchdog required')
                client = await self.connect(record)
                if await self.guards(client) != record['baseline'] or await self.read(client,0x365A,3) != BASE_EXPORT:
                    raise PilotError('Prepared baseline changed')
                validate_sun(await self.telemetry(client))
                record.update(status='arming', restore_due=time.time()+DURATION+20,
                              last_heartbeat=time.time())
                self.journal.save(record)
                await self.write_cap(client, record, 303)
                record.update(status='running', active_at=time.time())
                self.journal.save(record)
            start = self.monotonic()
            finish = start+DURATION
            last = start
            imported = 0.
            adverse = 0
            while self.monotonic() < finish:
                with self.journal.lock():
                    record = self.journal.load()
                    if record['status'] in TERMINAL:
                        raise PilotError('Watchdog ended the observation window')
                    sample = await self.telemetry(client)
                    ac = (await self.read(client,0x4049,1))[0]
                    current = self.monotonic()
                    imported += max(0,sample['grid_w'])*max(0,current-last)/3600000
                    last = current
                    self.journal.log('sample', phase='long_ceiling', elapsed_seconds=round(current-start,2),
                        inverter_reported_ac_w=ac, import_kwh=round(imported,6), **sample)
                    if not same_other_settings(await self.guards(client),record['baseline'],303) or await self.read(client,0x365A,3) != BASE_EXPORT:
                        raise PilotError('Other settings changed during long comparison')
                    adverse = adverse+1 if abs(sample['battery_w']) > 2000 else 0
                    record.update(last_heartbeat=time.time(), measured_import_kwh=imported,
                                  last_sample=sample, last_reported_ac_w=ac)
                    reason = None
                    if any(sample['faults']) or sample['run_mode'] != 2:
                        reason = 'status_or_fault_change'
                    elif imported >= .03:
                        reason = 'small_import_energy_cutoff'
                    elif adverse >= 2:
                        reason = 'battery_flow_cutoff'
                    if reason:
                        record['early_stop_reason'] = reason
                    self.journal.save(record)
                    if reason:
                        self.journal.log('early_stop', reason=reason)
                        break
                await self.sleep(min(interval,max(0,finish-self.monotonic())))
            record = self.journal.load()
            record.update(observation_elapsed_seconds=round(self.monotonic()-start,2),
                full_window_observed=self.monotonic() >= finish and not record.get('early_stop_reason'))
            self.journal.save(record)
        except BaseException as exc:
            failure = exc
            self.journal.log('trial_error', error=str(exc))
        finally:
            if client is not None:
                client.close()
            with self.journal.lock():
                record = self.journal.load()
                if record['status'] not in TERMINAL and record.get('activation_attempted'):
                    try:
                        await self.cleanup(record)
                    except BaseException as exc:
                        failure = failure or exc
                        self.journal.log('cleanup_needs_review', error=str(exc))
        if record['status'] != 'restored':
            raise PilotError('Long comparison restoration not verified')
        client = await self.connect(record)
        try:
            # A twenty-minute afternoon window can have a genuine solar decline.
            # Verify healthy generation relative to the final observed sunlight;
            # analyze any curtailment/rebound separately, without inventing it.
            reference = record.get('last_sample',record['preflight'])['pv_w']
            minimum = max(1000,reference*.85)
            healthy = 0
            finish = self.monotonic()+360
            while self.monotonic() < finish:
                sample = await self.telemetry(client)
                self.journal.log('sample', phase='after', **sample)
                healthy = healthy+1 if sample['run_mode']==2 and not any(sample['faults']) and sample['pv_w']>=minimum else 0
                if healthy >= 3:
                    break
                await self.sleep(interval)
            record = self.journal.load()
            record.update(generation_recovered=healthy>=3,
                recovery_reference_pv_w=reference, recovery_minimum_pv_w=minimum,
                final_guards_unchanged=await self.guards(client)==record['baseline'])
            self.journal.save(record)
            if not record['generation_recovered'] or not record['final_guards_unchanged']:
                raise PilotError('Settings restored, final generation/settings need review')
        finally:
            client.close()
        if failure:
            raise failure
        return record

async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory, action = sys.argv[1:3]
    if not directory.startswith('/config/.saj-h2-backups/production-long-trial-'):
        raise PilotError('Unexpected long comparison directory')
    trial = LongProductionTrial(Journal(directory),AsyncModbusTcpClient,load_snapshot())
    if action == 'prepare':
        entries=json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
        controls=[e for e in entries if e['domain']=='saj_h2_control_enhanced']
        assert len(controls)==1
        for path in Path('/config/.storage').glob('saj_h2_live_action_*'):
            assert json.loads(path.read_text())['data']['status'] in ('idle','completed','stopped','stopped_with_changes')
        monitor=next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==controls[0]['data']['source_monitor_entry_id'])
        await trial.prepare(monitor['data']['host'],int(monitor['data'].get('port',502)))
    elif action == 'run':
        await trial.run(sys.argv[3])
    elif action == 'recover':
        return await trial.recover()
    else:
        raise PilotError('Unknown action')
    return 0

if __name__=='__main__': sys.exit(asyncio.run(main()))
