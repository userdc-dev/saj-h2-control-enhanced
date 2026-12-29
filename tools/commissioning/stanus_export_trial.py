"""One six-minute upstream export-handler trial in idle TOU, exact restoration.

Upstream source is pinned and imported without installing its HA integration.
Only its export-target handler is executed. The local transport accepts only
365A=0, once; all mode/enable/cleanup commands are separately journalled.
"""
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import types

from solar_export_pilot import Pilot, Journal, PilotError, BASE_EXPORT, TERMINAL, load_snapshot

COMMIT = '407f249708567e16d8af7671991f1ee714ce0b0e'
PINNED_HASHES = {
    'charge_control.py': 'c2d4caf64ba7a7ace72f02b4c477a46d0b6c74b45807f99ca18c0cafc7756182',
    'utils.py': 'c408a474e66b591151bc65a3f2095a7e534c727bc64f43d4f27b6e85257251aa',
}
CONFIRM = 'TEST PINNED STANUS EXPORT HANDLER IN IDLE TOU AND RESTORE'

def same_settings(guards, baseline, mode):
    return guards['mode'] == mode and {**guards, 'mode': baseline['mode']} == baseline

def validate_zero_comparison(sample):
    # Zero export is binding even when afternoon surplus is below 3 kW.
    # Keep strong PV/full idle battery and check the signed energy balance.
    if (sample['run_mode'] != 2 or any(sample['faults']) or
        not 97 <= sample['soc'] <= 100 or sample['pv_w'] < 4000 or
        sample['grid_w'] > -750 or abs(sample['battery_w']) > 700 or
        not 0 <= sample['load_w'] <= 15000 or
        abs(sample['pv_w'] + sample['battery_w'] - sample['load_w'] + sample['grid_w']) > 1500):
        raise PilotError('Need healthy inverter, full idle battery and measurable surplus for zero-export comparison')

def load_upstream(directory):
    base = Path(directory) / 'upstream'
    manifest = json.loads((base / 'provenance.json').read_text())
    if manifest['commit'] != COMMIT or manifest['sha256'] != PINNED_HASHES:
        raise PilotError('Unexpected upstream commit')
    for name in ('charge_control.py', 'utils.py'):
        if hashlib.sha256((base / name).read_bytes()).hexdigest() != manifest['sha256'][name]:
            raise PilotError('Pinned upstream source changed')
    package = types.ModuleType('pinned_stanus_trial')
    package.__path__ = [str(base)]
    sys.modules[package.__name__] = package
    for name in ('utils', 'charge_control'):
        spec = importlib.util.spec_from_file_location(package.__name__ + '.' + name, base / (name + '.py'))
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return module

class ReadRetryClient:
    """Cover every FC03 read, including the installed double-snapshot reader."""
    def __init__(self, client, journal, sleep):
        self.client, self.journal, self.sleep = client, journal, sleep

    def __getattr__(self, name):
        return getattr(self.client, name)

    async def read_holding_registers(self, address, count, device_id=1):
        if device_id != 1:
            raise PilotError('Unexpected read unit')
        try:
            return await self.client.read_holding_registers(address=address,count=count,device_id=device_id)
        except Exception as exc:
            communication_error = isinstance(exc, TimeoutError)
            if not communication_error:
                from pymodbus.exceptions import ModbusIOException, ConnectionException
                communication_error = isinstance(exc, (ModbusIOException, ConnectionException))
            if not communication_error:
                raise
            self.journal.log('readonly_retry', address=hex(address), count=count,
                reason=str(exc), retries_remaining=0, fresh_connection=True)
            self.client.close()
            await self.sleep(.25)
            if not await self.client.connect():
                raise ConnectionError('Read-only reconnect failed; stop and restore') from exc
            # FC03 only, one retry. Write acknowledgement failures are handled
            # separately and remain one-shot. Reconnect discards a late reply
            # with the previous transaction ID. A second read failure restores.
            return await self.client.read_holding_registers(address=address,count=count,device_id=device_id)

class StanusExportTrial(Pilot):
    async def connect(self, record):
        return ReadRetryClient(await super().connect(record), self.journal, self.sleep)

    async def prepare(self, host, port):
        if self.journal.path.exists():
            raise PilotError('Use a new trial directory')
        record = {'schema':1, 'host':host, 'port':port, 'status':'prepared',
            'prepared_at':time.time(), 'last_heartbeat':time.time(),
            'source':'pinned_stanus_idle_tou', 'commit':COMMIT,
            'target_raw':0, 'requested_target_w':0, 'function_code':6,
            'attempts':[], 'restore_attempts':[], 'pending':None,
            'mode_current':0, 'mode_pending':None, 'mode_attempted':False,
            'mode_restore_attempted':False}
        client = await self.connect(record)
        try:
            guards = await self.guards(client)
            export = await self.read(client, 0x365A, 3)
            sample = await self.telemetry(client)
            validate_zero_comparison(sample)
            if guards != await self.guards(client) or export != await self.read(client,0x365A,3):
                raise PilotError('Preparation settings changed')
            if export != BASE_EXPORT or guards['mode'] != 0 or guards['fallback'] != 1 or any(guards['charge'][:2]):
                raise PilotError('Need restored idle self-consumption baseline')
            record.update(baseline=guards, export_baseline=export, current=export, preflight=sample)
            self.journal.save(record)
            self.journal.log('prepared', sample=sample, target_raw=0, requested_target_w=0, write_sent=False)
        finally:
            client.close()

    async def write_mode(self, client, record, value, restoring=False):
        if record.get('source') != 'pinned_stanus_idle_tou' or value != (0 if restoring else 1):
            raise PilotError('Only idle TOU and exact mode restoration are allowed')
        actual = (await self.read(client, 0x3647, 1))[0]
        if actual not in (record['mode_current'], record.get('mode_pending')):
            raise PilotError('External mode edit: preserve it')
        if actual == value:
            record.update(mode_current=value, mode_pending=None)
            self.journal.save(record)
            return
        key = 'mode_restore_attempted' if restoring else 'mode_attempted'
        if record[key]:
            raise PilotError('Mode acknowledgement uncertain: do not resend')
        guards = await self.guards(client)
        if not same_settings(guards, record['baseline'], actual):
            raise PilotError('Other settings changed: no mode write')
        record.update(mode_pending=value, last_heartbeat=time.time())
        record[key] = True
        self.journal.save(record)
        self.journal.log('write_intent', address='0x3647', value=value, restoring=restoring)
        reply = await client.write_register(address=0x3647, value=value, device_id=1)
        if reply is None or reply.isError():
            raise PilotError('Mode acknowledgement missing: no resend')
        if (await self.read(client, 0x3647, 1))[0] != value:
            raise PilotError('Mode readback mismatch: no resend')
        record.update(mode_current=value, mode_pending=None)
        self.journal.save(record)
        self.journal.log('write_verified', address='0x3647', value=value, restoring=restoring)

    async def upstream_target(self, client, record, upstream):
        trial = self
        class Hub:
            def __init__(self):
                self.inverter_data = {}
                self._data_lock = asyncio.Lock()
            async def _write_register(self, address, value):
                if address != 0x365A or value != 0 or record.get('upstream_write_attempted'):
                    raise ValueError('Trial accepts only one exact upstream export command')
                record['upstream_write_attempted'] = True
                trial.journal.save(record)
                try:
                    await trial.write(client, record, address, value)
                except Exception as exc:
                    # Upstream treats ValueError as final, preventing its retry
                    # loop from resending an uncertain physical command.
                    raise ValueError('One-shot transport ended: ' + str(exc)) from exc
                return True
        hub = Hub()
        handler = upstream.ChargeSettingHandler(hub)
        # Standalone process has no live HA coordinator to notify. Only suppress
        # UI notification scheduling; the original write handler is unchanged.
        handler._schedule_flush = lambda: None
        await handler._execute_command(upstream.Command(upstream.CommandType.SIMPLE_SETTING,
            {'key': 'export_limit', 'value': 0}))
        if hub.inverter_data.get('AntiRefluxPowerLimit') != 0 or await self.read(client, 0x365A, 3) != [0, 0, 0]:
            raise PilotError('Upstream target write did not complete')
        self.journal.log('upstream_handler_completed', commit=COMMIT,
                         cache=hub.inverter_data, single_target_write=True)

    async def cleanup(self, record):
        if record['status'] in TERMINAL:
            return record
        client = await self.connect(record)
        try:
            guards = await self.guards(client)
            if any(guards[k] != record['baseline'][k] for k in ('identity', 'firmware')):
                raise PilotError('Device profile changed: no cleanup commands')
            current = await self.read(client, 0x365A, 3)
            if current not in self.possible_states(record) and current != BASE_EXPORT:
                raise PilotError('External export change: preserve it')
            record['status'] = 'restoring'
            self.journal.save(record)
            await self.write(client, record, 0x365C, 0, restoring=True)
            await self.write(client, record, 0x365A, 1100, restoring=True)
            await self.write_mode(client, record, 0, restoring=True)
            if await self.guards(client) != record['baseline'] or await self.read(client, 0x365A, 3) != BASE_EXPORT:
                raise PilotError('Original settings not fully restored')
            record.update(status='restored', guards_unchanged=True, restored_at=time.time())
            self.journal.save(record)
            self.journal.log('restored', export_raw=BASE_EXPORT, mode=0, guards_unchanged=True)
            return record
        finally:
            client.close()

    async def run(self, confirmation, upstream, duration=360, interval=5):
        if confirmation != CONFIRM or duration != 360:
            raise PilotError('Exact six-minute upstream comparison required')
        client = None
        failure = None
        try:
            with self.journal.lock():
                record = self.journal.load()
                alive = self.journal.directory / 'watchdog-alive'
                if record['status'] != 'prepared' or time.time()-record['prepared_at'] > 180 or not alive.exists() or time.time()-alive.stat().st_mtime > 20:
                    raise PilotError('Fresh preparation and host watchdog required')
                client = await self.connect(record)
                if await self.guards(client) != record['baseline'] or await self.read(client, 0x365A, 3) != BASE_EXPORT:
                    raise PilotError('Prepared baseline changed')
                sample = await self.telemetry(client)
                validate_zero_comparison(sample)
                self.journal.log('sample', phase='before', **sample)
                record.update(status='arming', restore_due=time.time()+400, last_heartbeat=time.time())
                self.journal.save(record)
                await self.write_mode(client, record, 1)
                await self.upstream_target(client, record, upstream)
                if not same_settings(await self.guards(client), record['baseline'], 1):
                    raise PilotError('Settings changed before enabling limit')
                await self.write(client, record, 0x365C, 1)
                record['status'] = 'running'
                self.journal.save(record)
            finish = self.monotonic()+360
            last = self.monotonic()
            imported = 0.
            adverse = 0
            while self.monotonic() < finish:
                with self.journal.lock():
                    record = self.journal.load()
                    if record['status'] != 'running':
                        raise PilotError('Watchdog ended the trial')
                    sample = await self.telemetry(client)
                    current = self.monotonic()
                    imported += max(0, sample['grid_w'])*max(0, current-last)/3600000
                    last = current
                    self.journal.log('sample', phase='upstream_idle_tou', import_kwh=round(imported,6), **sample)
                    if not same_settings(await self.guards(client), record['baseline'], 1) or await self.read(client, 0x365A, 3) != [0,0,1]:
                        raise PilotError('Outside settings change during test')
                    adverse = adverse+1 if abs(sample['battery_w']) > 1500 else 0
                    record.update(last_heartbeat=time.time(), measured_import_kwh=imported)
                    self.journal.save(record)
                    if sample['run_mode'] != 2 or any(sample['faults']) or imported >= .03 or adverse >= 2:
                        self.journal.log('early_stop', reason='running_fault_import_or_battery_change')
                        break
                await self.sleep(interval)
        except BaseException as exc:
            failure = exc
            self.journal.log('trial_error', error=str(exc))
        finally:
            if client is not None:
                client.close()
            with self.journal.lock():
                record = self.journal.load()
                if record['status'] not in TERMINAL and (record.get('mode_attempted') or record.get('attempts')):
                    try:
                        await self.cleanup(record)
                    except BaseException as exc:
                        failure = failure or exc
                        self.journal.log('cleanup_needs_review', error=str(exc))
        if record['status'] != 'restored':
            raise PilotError('Trial restoration not verified')
        client = await self.connect(record)
        try:
            recovered = 0
            finish = self.monotonic()+360
            while self.monotonic() < finish:
                sample = await self.telemetry(client)
                self.journal.log('sample', phase='after', **sample)
                recovered = recovered+1 if sample['run_mode']==2 and not any(sample['faults']) and sample['pv_w']>=2500 else 0
                if recovered >= 3:
                    break
                await self.sleep(interval)
            record = self.journal.load()
            record.update(normal_operation_recovered=recovered>=3,
                final_guards_unchanged=await self.guards(client)==record['baseline'])
            self.journal.save(record)
            if not record['normal_operation_recovered'] or not record['final_guards_unchanged']:
                raise PilotError('Settings restored, final operation needs review')
        finally:
            client.close()
        if failure:
            raise failure
        return record

async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory, action = sys.argv[1:3]
    if not directory.startswith('/config/.saj-h2-backups/stanus-export-trial-'):
        raise PilotError('Unexpected test directory')
    trial = StanusExportTrial(Journal(directory), AsyncModbusTcpClient, load_snapshot())
    if action == 'prepare':
        load_upstream(directory)
        entries = json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
        controls = [e for e in entries if e['domain']=='saj_h2_control_enhanced']
        assert len(controls)==1
        for path in Path('/config/.storage').glob('saj_h2_live_action_*'):
            assert json.loads(path.read_text())['data']['status'] in ('idle','completed','stopped','stopped_with_changes')
        monitor = next(e for e in entries if e['domain']=='saj_h2_safe' and e['entry_id']==controls[0]['data']['source_monitor_entry_id'])
        await trial.prepare(monitor['data']['host'], int(monitor['data'].get('port',502)))
    elif action == 'run':
        await trial.run(sys.argv[3], load_upstream(directory))
    elif action == 'recover':
        return await trial.recover()
    else:
        raise PilotError('Unknown action')
    return 0

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
