"""Finite owner-authorized zero/3 kW export trials; not an HA actuator.

Only single-word FC06/FC16 at addresses 365A and 365C are allowed. Raw 303 is a documented
3 kW candidate, paired with the owner's app at 3000 W on 27 December 2026.
That display pairing does not prove physical power control. An independent
HOST watchdog invokes `recover` across HA
restarts; fcntl serializes it with the worker. Every write intent is fsynced
before transmission. Lost acknowledgements are inspected, never resent.
"""
import asyncio
from contextlib import contextmanager
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import types

TERMINAL = {'restored', 'prepared_expired'}
BASE_EXPORT = [1100, 0, 0]
CONFIRM = 'TEST ZERO EXPORT FOR TWO MINUTES AND RESTORE'
CONFIRM_SIX = 'TEST ZERO EXPORT FOR SIX MINUTES AND RESTORE'
CONFIRM_THREE = 'TEST THREE KILOWATT EXPORT TARGET FOR SIX MINUTES AND RESTORE'
CONFIRM_THREE_FC16 = 'TEST THREE KILOWATT EXPORT TARGET USING FC16 FOR SIX MINUTES AND RESTORE'


class PilotError(RuntimeError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def signed(value):
    return value - 65536 if value & 0x8000 else value


def decode_telemetry(blocks):
    status, bat, pv, site = (blocks[k] for k in ('status', 'battery', 'pv', 'site'))
    return {'at': now(), 'run_mode': status[0], 'faults': status[1:],
            'soc': bat[6] / 100, 'battery_w': signed(bat[4]),
            'pv_w': pv[2] + pv[5] + pv[8], 'load_w': signed(site[0]),
            'grid_w': signed(site[13])}


def validate_sun(sample):
    if (sample['run_mode'] != 2 or any(sample['faults']) or
            not 97 <= sample['soc'] <= 100 or sample['pv_w'] < 4000 or
            sample['grid_w'] > -2000 or abs(sample['battery_w']) > 700 or
            not 0 <= sample['load_w'] <= 15000):
        raise PilotError('Need healthy running inverter, full/idle battery and strong surplus solar')
    balance = sample['pv_w'] + sample['battery_w'] - sample['load_w'] + sample['grid_w']
    if abs(balance) > 1500:
        raise PilotError('Signed site power does not agree with PV/battery/house balance')


class Journal:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.path = self.directory / 'journal.json'

    @contextmanager
    def lock(self):
        import fcntl
        with (self.directory / 'lock').open('a') as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)

    def load(self):
        return json.loads(self.path.read_text())

    def save(self, record):
        tmp = self.path.with_suffix('.tmp')
        with tmp.open('w') as stream:
            json.dump(record, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, self.path)
        fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def log(self, kind, **values):
        event = {'at': now(), 'kind': kind, **values}
        with (self.directory / 'observations.jsonl').open('a') as stream:
            stream.write(json.dumps(event) + '\n')
            stream.flush()
        print(json.dumps(event), flush=True)


class Pilot:
    def __init__(self, journal, client_factory, snapshot, sleep=asyncio.sleep, monotonic=time.monotonic):
        self.journal = journal
        self.factory = client_factory
        self.snapshot = snapshot
        self.sleep = sleep
        self.monotonic = monotonic

    async def read(self, client, address, count):
        reply = await client.read_holding_registers(address=address, count=count, device_id=1)
        if (reply is None or reply.isError() or len(reply.registers) != count or
                any(type(v) is not int or not 0 <= v <= 65535 for v in reply.registers)):
            raise PilotError('Invalid read at ' + hex(address))
        return list(reply.registers)

    async def guards(self, client):
        raw, permission, identity, firmware = await self.snapshot(client)
        c, d, config = raw
        return {'charge': list(c), 'discharge': list(d), 'mode': config.mode,
                'fallback': config.fallback, 'permission': permission,
                'identity': list(identity), 'firmware': list(firmware),
                'soc_protection': await self.read(client, 0x3644, 3),
                'power_protection': await self.read(client, 0x364D, 4),
                'other_limit': await self.read(client, 0x3676, 1)}

    async def telemetry(self, client):
        blocks = {}
        for key, address, count in (('status', 0x4004, 9), ('battery', 0x4069, 7),
                                     ('pv', 0x4071, 9), ('site', 0x40A0, 14)):
            blocks[key] = await self.read(client, address, count)
        return decode_telemetry(blocks)

    async def connect(self, record):
        client = self.factory(record['host'], port=record['port'], timeout=4, retries=0)
        if not await client.connect():
            client.close()
            raise PilotError('Cannot reach inverter')
        return client

    async def prepare(self, host, port, target_raw=0, function_code=6):
        if type(target_raw) is not int or target_raw not in (0, 303):
            raise PilotError('Trial targets are restricted to zero or the documented 3 kW candidate')
        if function_code not in (6,16) or (function_code==16 and target_raw!=303):
            raise PilotError('FC16 comparison is restricted to the paired 3 kW target')
        if self.journal.path.exists():
            raise PilotError('Use a new commissioning directory; never replace an old journal')
        record = {'schema': 1, 'host': host, 'port': port, 'prepared_at': time.time(),
                  'status': 'prepared', 'attempts': [], 'restore_attempts': [], 'pending': None,
                  'target_raw': target_raw, 'function_code': function_code,
                  'requested_target_w': 0 if target_raw==0 else 3000,
                  'conversion_status': 'zero_invariant' if target_raw==0 else 'rated_9900_times_raw_over_1000_pending_app_pair'}
        client = await self.connect(record)
        try:
            before = await self.guards(client)
            exports = await self.read(client, 0x365A, 3)
            sample = await self.telemetry(client)
            validate_sun(sample)
            if before != await self.guards(client) or exports != await self.read(client, 0x365A, 3):
                raise PilotError('Configuration changed during preparation')
            if exports != BASE_EXPORT or before['mode'] != 0 or before['fallback'] != 1 or any(before['charge'][:2]):
                raise PilotError('Expected disabled export limit, self-consumption and zero enabled TOU masks')
            record.update(baseline=before, export_baseline=exports, current=exports,
                          preflight=sample, last_heartbeat=time.time())
            self.journal.save(record)
            self.journal.log('prepared', sample=sample, export_raw=exports, write_sent=False,
                             target_raw=target_raw, requested_target_w=record['requested_target_w'])
        finally:
            client.close()

    def possible_states(self, record):
        states = [record['current']]
        if record.get('pending'):
            states.append(record['pending']['after'])
        return states

    async def write(self, client, record, address, value, *, restoring=False):
        adopted=(record.get('target_raw')==505 and record.get('source')=='owner_saved_generation_limit')
        if adopted and not restoring:
            raise PilotError('Adopted app trial permits cleanup only; never activation writes')
        if type(record.get('target_raw',0)) is not int or (record.get('target_raw',0) not in (0,303) and not adopted):
            raise PilotError('Saved target is outside the bounded pilot scope')
        function_code=record.get('function_code',6)
        if function_code not in (6,16) or (function_code==16 and record.get('target_raw')!=303):
            raise PilotError('Saved write format is outside the bounded pilot scope')
        if address not in (0x365A, 0x365C):
            raise PilotError('Address outside the two commissioned trial words')
        if value != ({0x365A: 1100, 0x365C: 0} if restoring else {0x365A: record.get('target_raw',0), 0x365C: 1})[address]:
            raise PilotError('Only the prepared trial target and exact disabled baseline may be written')
        actual = await self.read(client, 0x365A, 3)
        if actual not in self.possible_states(record):
            raise PilotError('External export setting change: preserve it')
        record['current'] = actual
        if actual[address - 0x365A] == value:
            record['pending'] = None
            self.journal.save(record)
            return
        if restoring and address in record['restore_attempts']:
            raise PilotError('Restoration already attempted without verification; no resend')
        after = list(actual)
        after[address - 0x365A] = value
        record['pending'] = {'address': address, 'value': value, 'after': after, 'restoring': restoring}
        record['restore_attempts' if restoring else 'attempts'].append(address)
        record['last_heartbeat'] = time.time()
        self.journal.save(record)
        self.journal.log('write_intent', address=hex(address), value=value, restoring=restoring,function_code=function_code)
        if function_code==16:
            reply=await client.write_registers(address=address, values=[value], device_id=1)
        else:
            reply=await client.write_register(address=address, value=value, device_id=1)
        if reply is None or reply.isError():
            raise PilotError('Write acknowledgement missing; inspect, do not resend')
        actual = await self.read(client, 0x365A, 3)
        if actual != after:
            raise PilotError('Unexpected post-write state; do not resend')
        record['current'] = actual
        record['pending'] = None
        self.journal.save(record)
        self.journal.log('write_verified', address=hex(address), export_raw=actual, restoring=restoring)

    async def cleanup(self, record):
        if record['status'] in TERMINAL:
            return record
        client = await self.connect(record)
        try:
            # Profile must still match. Other settings may have been changed by
            # their owner: report those; restore only our own two export words.
            guards = await self.guards(client)
            if guards['identity'] != record['baseline']['identity'] or guards['firmware'] != record['baseline']['firmware']:
                raise PilotError('Inverter identity changed; no restoration writes')
            current = await self.read(client, 0x365A, 3)
            if current == record['export_baseline']:
                record['current'] = current
                record['pending'] = None
            elif current not in self.possible_states(record):
                raise PilotError('External export change: cleanup must preserve it')
            else:
                record['status'] = 'restoring'
                self.journal.save(record)
                # Disable first, then restore the inactive target. Never send
                # a high active limit while mode 1 is still enabled.
                await self.write(client, record, 0x365C, record['export_baseline'][2], restoring=True)
                await self.write(client, record, 0x365A, record['export_baseline'][0], restoring=True)
            if await self.read(client, 0x365A, 3) != record['export_baseline']:
                raise PilotError('Exact export restoration not verified')
            record['guards_unchanged'] = await self.guards(client) == record['baseline']
            record['status'] = 'restored'
            record['restored_at'] = now()
            self.journal.save(record)
            self.journal.log('restored', export_raw=record['export_baseline'], guards_unchanged=record['guards_unchanged'])
            return record
        finally:
            client.close()

    async def recover(self):
        with self.journal.lock():
            record = self.journal.load()
            self.journal.directory.joinpath('watchdog-alive').touch()
            if record['status'] in TERMINAL:
                return 0
            if record['status'] == 'prepared':
                if time.time() - record['prepared_at'] > 300:
                    record['status'] = 'prepared_expired'
                    self.journal.save(record)
                    return 0
                return 10
            if time.time() < record.get('restore_due', 0) and time.time() - record.get('last_heartbeat', 0) < 35:
                return 10
            try:
                await self.cleanup(record)
                return 0
            except Exception as exc:
                self.journal.log('recovery_needs_review', error=str(exc))
                return 20

    async def run(self, confirmation, *, duration=120, interval=5, post_duration=45):
        if (duration, confirmation) not in ((120, CONFIRM), (360, CONFIRM_SIX), (360, CONFIRM_THREE), (360, CONFIRM_THREE_FC16)):
            raise PilotError('This pilot authorizes only the specified bounded zero/3 kW trials')
        client = None
        try:
            with self.journal.lock():
                record = self.journal.load()
                target = record.get('target_raw',0)
                if target not in (0,303) or (target==303)!=(confirmation in (CONFIRM_THREE,CONFIRM_THREE_FC16)):
                    raise PilotError('Confirmation does not match the prepared target')
                if (record.get('function_code',6)==16)!=(confirmation==CONFIRM_THREE_FC16):
                    raise PilotError('Confirmation does not match the prepared write format')
                watchdog = self.journal.directory / 'watchdog-alive'
                if (record['status'] != 'prepared' or time.time() - record['prepared_at'] > 180 or
                        not watchdog.exists() or time.time() - watchdog.stat().st_mtime > 20):
                    raise PilotError('Fresh preparation and independently running host watchdog required')
                client = await self.connect(record)
                if await self.guards(client) != record['baseline'] or await self.read(client, 0x365A, 3) != BASE_EXPORT:
                    raise PilotError('Baseline changed before trial')
                for _ in range(3):
                    sample = await self.telemetry(client)
                    validate_sun(sample)
                    self.journal.log('sample', phase='before', **sample)
                record.update(status='arming', restore_due=time.time()+duration+20, last_heartbeat=time.time())
                self.journal.save(record)
                await self.write(client, record, 0x365A, target)
                if await self.guards(client) != record['baseline']:
                    raise PilotError('Concurrent mode/TOU/protection change before enabling')
                await self.write(client, record, 0x365C, 1)
                record['status'] = 'running'
                self.journal.save(record)
            finish = self.monotonic() + duration
            adverse = 0
            while self.monotonic() < finish:
                with self.journal.lock():
                    record = self.journal.load()
                    if record['status'] != 'running':
                        raise PilotError('Watchdog stopped the test')
                    sample = await self.telemetry(client)
                    self.journal.log('sample', phase='limited', **sample)
                    if await self.read(client, 0x365A, 3) != [target, 0, 1] or await self.guards(client) != record['baseline']:
                        raise PilotError('Concurrent setting change during test')
                    if sample['run_mode'] != 2 or any(sample['faults']):
                        raise PilotError('Inverter running status/fault changed')
                    adverse = adverse + 1 if sample['grid_w'] > 700 or abs(sample['battery_w']) > 1500 else 0
                    if adverse >= 2:
                        raise PilotError('Unexpected sustained import/battery flow; end trial')
                    record['last_heartbeat'] = time.time()
                    self.journal.save(record)
                await self.sleep(interval)
        except BaseException as exc:
            self.journal.log('trial_ended_early', error=str(exc), error_type=type(exc).__name__)
            raise
        finally:
            if client is not None:
                client.close()
            with self.journal.lock():
                record = self.journal.load()
                if record['status'] not in TERMINAL and record.get('attempts'):
                    try:
                        await self.cleanup(record)
                    except BaseException as exc:
                        self.journal.log('cleanup_needs_review', error=str(exc))
        if record['status'] != 'restored':
            raise PilotError('Trial did not finish with verified restoration')
        client = await self.connect(record)
        try:
            finish = self.monotonic() + post_duration
            while self.monotonic() < finish:
                self.journal.log('sample', phase='after', **await self.telemetry(client))
                await self.sleep(interval)
            if await self.guards(client) != record['baseline'] or await self.read(client, 0x365A, 3) != BASE_EXPORT:
                raise PilotError('Post-test baseline differs')
        finally:
            client.close()


def load_snapshot():
    root = Path('/config/custom_components/saj_h2_control_enhanced')
    package = types.ModuleType('solar_pilot_protocol')
    package.__path__ = [str(root)]
    sys.modules[package.__name__] = package
    for name in ('const', 'tou_protocol', 'schedule_transaction', 'tou_export_control'):
        spec = importlib.util.spec_from_file_location(package.__name__+'.'+name, root/(name+'.py'))
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return sys.modules[package.__name__+'.tou_export_control']._snapshot


async def main():
    from pymodbus.client import AsyncModbusTcpClient
    directory, action = sys.argv[1:3]
    journal = Journal(directory)
    pilot = Pilot(journal, AsyncModbusTcpClient, load_snapshot())
    if action in ('prepare','prepare-three','prepare-three-fc16'):
        entries = json.loads(Path('/config/.storage/core.config_entries').read_text())['data']['entries']
        controls = [e for e in entries if e['domain']=='saj_h2_control_enhanced']
        assert len(controls)==1
        for path in Path('/config/.storage').glob('saj_h2_live_action_*'):
            assert json.loads(path.read_text())['data']['status'] in ('idle','completed','stopped','stopped_with_changes')
        monitor = next(e for e in entries if e['domain']=='saj_h2_safe' and
                       e['entry_id']==controls[0]['data']['source_monitor_entry_id'])
        await pilot.prepare(monitor['data']['host'], int(monitor['data'].get('port',502)),
                            target_raw=303 if action in ('prepare-three','prepare-three-fc16') else 0,
                            function_code=16 if action=='prepare-three-fc16' else 6)
    elif action == 'run':
        await pilot.run(sys.argv[3], duration=360 if sys.argv[3] in (CONFIRM_SIX,CONFIRM_THREE,CONFIRM_THREE_FC16) else 120)
    elif action == 'recover':
        return await pilot.recover()
    else:
        raise PilotError('Unknown action')
    return 0


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
