"""Owner-authorized temporary TOU actions, with durable, verified cleanup.

The inverter ends each power window itself. HA removes its weekly recurrence
and restores the exact baseline. HA cannot perform cleanup while offline.
Unknown external changes are never overwritten, nor uncertain writes retried.
Only the already commissioned TOU words and mode 0/1 are writable here.
"""
from __future__ import annotations

import asyncio
import copy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import inspect
import json

from homeassistant.helpers.storage import Store
from pymodbus.client import AsyncModbusTcpClient

from .const import UNIT_ID
from .schedule_transaction import active_rows, build_plan, BITS, validate_snapshot
from .tou_protocol import decode_config, CHARGE_START, DISCHARGE_START, MODE_ADDR
from .tou_export_control import _snapshot
from .vpp_soc_readback import read_verified_battery_soc

BUSY = frozenset(('waiting','arming','scheduled','running','stopping','recovering','review'))
CONFIRM = 'START TEMPORARY BATTERY ACTION AND RESTORE MY SETTINGS'


class DispatchError(RuntimeError):
    pass


def parse_minutes(value):
    """Accept whole minutes without truncating fractional service input."""
    if type(value) is int:return value
    if type(value) is float and value.is_integer():return int(value)
    if type(value) is str and value.isascii() and value.isdecimal():return int(value)
    raise DispatchError('Use a whole number of minutes.')


def windows(begin,finish):
    """At most three weekly rows for a bounded, dated run of up to 24 hours.

    Firmware accepts 00:00..23:59, so crossing midnight includes a disclosed
    one-minute pause. Merge complete middle days into one row with day bits.
    """
    grouped={}
    cursor=begin
    while cursor<finish:
        midnight=(cursor+timedelta(days=1)).replace(hour=0,minute=0,second=0,microsecond=0)
        boundary=min(midnight,finish)
        end='23:59' if boundary==midnight else boundary.strftime('%H:%M')
        start=cursor.strftime('%H:%M')
        if start<end:
            grouped.setdefault((start,end),[]).append(list(BITS)[cursor.weekday()])
        cursor=boundary
    return [dict(start=a,end=b,days=list(dict.fromkeys(days)),percent=100) for (a,b),days in grouped.items()]


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def pack(snapshot):
    raw, permission, identity, firmware = snapshot
    return dict(charge=list(raw[0]),discharge=list(raw[1]),mode=raw[2].mode,
                fallback=raw[2].fallback,permission=permission,
                identity=list(identity),firmware=list(firmware))


def unpack(state):
    if not isinstance(state,dict) or set(state)!=set(('charge','discharge','mode','fallback','permission','identity','firmware')):
        raise DispatchError('Saved action is invalid; inspect inverter settings')
    if (len(state['charge'])!=23 or len(state['discharge'])!=21 or
        any(type(n) is not int or not 0<=n<=65535 for n in state['charge']+state['discharge']) or
        state['mode'] not in (0,1) or state['fallback'] not in (0,1) or
        state['permission'] not in (0,1) or state['identity']!=[91,9900,0] or
        state['firmware'][:2]!=[5042,2018]):
        raise DispatchError('Saved action does not match the supported inverter')
    c,d=tuple(state['charge']),tuple(state['discharge'])
    return validate_snapshot((c,d,decode_config(c,d,state['mode'],state['fallback'])))


def changed(state,address,value):
    result=copy.deepcopy(state)
    if address==MODE_ADDR:
        if value not in (0,1):raise DispatchError('Unsupported operating mode')
        result['mode']=value
    elif CHARGE_START<=address<CHARGE_START+23:
        result['charge'][address-CHARGE_START]=value
    elif DISCHARGE_START<=address<DISCHARGE_START+21:
        result['discharge'][address-DISCHARGE_START]=value
    else:
        raise DispatchError('Address is outside temporary action controls')
    unpack(result)
    return result


class VPPDispatch:
    def __init__(self,hass,entry,*,store=None,clock=None,transport=AsyncModbusTcpClient,sleep=asyncio.sleep):
        self.entry_id=entry.entry_id
        self.store=store or Store(hass,1,'saj_h2_live_action_'+entry.entry_id)
        self.clock=clock or (lambda:datetime.now(timezone.utc))
        self.transport=transport
        self.sleep=sleep
        self.record={'schema':1,'entry_id':self.entry_id,'status':'idle','audit':[]}
        self.trusted=True

    def status(self):
        r=self.record
        return {k:copy.deepcopy(r.get(k)) for k in (
            'status','direction','start_local','end_local','duration_minutes','delay_minutes',
            'slot','slots','midnight_pause','message','error','battery_soc_percent','battery_power_w',
            'active_utc','cleanup_utc',
            'exact_restoration','external_changes_preserved','audit')}

    @property
    def busy(self):
        return self.record['status'] in BUSY

    @property
    def owns_settings(self):
        return self.busy and self.record['status']!='waiting'

    async def save(self,**fields):
        new=copy.deepcopy(self.record)
        new.update(fields)
        if 'status' in fields:
            new['audit']=(new.get('audit',[])+[dict(time=self.clock().isoformat(),status=fields['status'])])[-20:]
        # Preserve the last known state when disk persistence fails.
        await self.store.async_save(new)
        self.record=new

    async def load(self):
        try:
            r=await self.store.async_load()
            if r is None:return
            if r.get('schema')!=1 or r.get('entry_id')!=self.entry_id:
                raise DispatchError('Unknown saved action')
            if r.get('status') not in BUSY|{'idle','completed','stopped','stopped_with_changes'}:
                raise DispatchError('Unknown saved action state')
            if r.get('baseline') is not None:
                for key in ('baseline','current'):
                    unpack(r[key])
                    if digest(r[key])!=r[key+'_hash']:raise DispatchError('Damaged action record')
                if r.get('pending'):
                    after=changed(r['current'],r['pending']['address'],r['pending']['value'])
                    if after!=r['pending']['after']:raise DispatchError('Damaged pending action')
            elif r.get('status') in BUSY:
                raise DispatchError('Missing saved settings')
            self.record=r
            if self.busy and r['status'] not in ('waiting','review'):
                await self.save(status='recovering',message='Restoring your settings after a restart.')
        except Exception as exc:
            self.trusted=False
            self.record={'schema':1,'entry_id':self.entry_id,'status':'review','audit':[],
                         'error':'Saved action needs inspection: '+str(exc)}

    async def connect(self,host,port):
        client=self.transport(host,port=int(port),timeout=5,retries=0)
        if not await client.connect():
            client.close()
            raise DispatchError('Cannot reach the inverter. No new command sent.')
        return client

    async def read(self,client):
        # _snapshot already double-reads the complete TOU blocks and permission.
        # Repeating it here doubled traffic and command latency unnecessarily.
        # The full profile/config is compared again before and after every write.
        first=pack(await _snapshot(client))
        unpack(first)
        return first

    async def write(self,client,address,value):
        before=self.record['current']
        after=changed(before,address,value)
        if after==before:return
        if await self.read(client)!=before:
            raise DispatchError('Settings changed elsewhere. Stopped to protect your changes.')
        await self.save(pending=dict(address=address,value=value,after=after))
        writer=client.write_register
        unit='device_id' if 'device_id' in inspect.signature(writer).parameters else 'slave'
        reply=await writer(address=address,value=value,**{unit:UNIT_ID})
        if reply is None or reply.isError():
            raise DispatchError('The inverter did not confirm the command. Use Stop to check and restore; do not start again.')
        await self.sleep(1)
        if await self.read(client)!=after:
            raise DispatchError('Command result could not be verified. Use Stop to check and restore.')
        await self.save(current=after,current_hash=digest(after),pending=None)

    async def start(self,*,host,port,direction,duration_minutes,delay_minutes,confirmation,local_now,_begin=None):
        queued=(_begin is not None and self.record['status']=='waiting' and
                self.record.get('start_local')==_begin.isoformat())
        if self.busy and not queued:raise DispatchError('Stop the current action before starting another.')
        if not self.trusted:raise DispatchError('Saved action needs inspection before starting.')
        if confirmation!=CONFIRM:raise DispatchError('Confirm the battery action first.')
        if (direction not in ('charge','discharge') or type(duration_minutes) is not int or
            not 1<=duration_minutes<=1440 or type(delay_minutes) is not int or not 0<=delay_minutes<=1440):
            raise DispatchError('Use whole numbers: run for 1 minute to 24 hours, and start in up to 24 hours.')
        if local_now.tzinfo is None:raise DispatchError('Inverter local time is unavailable.')
        if abs((self.clock()-local_now).total_seconds())>90:
            raise DispatchError('The current time changed. Check the clock before starting.')
        # Schedules use whole minutes. Even Start now begins at the next minute.
        begin=_begin or (local_now+timedelta(minutes=delay_minutes)).replace(second=0,microsecond=0)+timedelta(minutes=1)
        if _begin is None and (begin-local_now).total_seconds()<45:begin+=timedelta(minutes=1)
        finish=begin+timedelta(minutes=duration_minutes)
        if begin.utcoffset()!=finish.utcoffset():
            raise DispatchError('This run crosses a clock change. Choose a shorter run.')
        client=await self.connect(host,port)
        started=False
        try:
            state=await self.read(client)
            raw=unpack(state);config=raw[2]
            if config.fallback!=1:
                raise DispatchError('Set Outside TOU windows to Self-consumption before starting.')
            if not queued and (begin-local_now).total_seconds()>1800:
                # Do not change mode or pause usual schedules days in advance.
                # Re-check and save the THEN-current baseline just before start.
                await self.save(status='waiting',baseline=state,baseline_hash=digest(state),current=state,current_hash=digest(state),
                    pending=None,direction=direction,duration_minutes=duration_minutes,delay_minutes=delay_minutes,
                    start_local=begin.isoformat(),end_local=finish.isoformat(),slot=None,slots=[],error=None,
                    active_utc=None,cleanup_utc=None,
                    preserve_external=False,exact_restoration=None,external_changes_preserved=False,
                    midnight_pause=begin.date()!=finish.date(),message='Start saved. Your usual schedules stay unchanged until then.')
                return self.status()
            reader=client.read_holding_registers
            unit='device_id' if 'device_id' in inspect.signature(reader).parameters else 'slave'
            clock_reply=await reader(address=0x4000,count=11,**{unit:UNIT_ID})
            if clock_reply is None or clock_reply.isError() or len(clock_reply.registers)!=11:
                raise DispatchError('Cannot check the inverter clock.')
            words=clock_reply.registers
            inverter_time=datetime(words[0],words[1]>>8,words[1]&255,words[2]>>8,words[2]&255,words[3]>>8,tzinfo=local_now.tzinfo)
            clock_offset=(self.clock().astimezone(local_now.tzinfo)-inverter_time).total_seconds()
            if abs(clock_offset)>90 or any(words[5:]):
                raise DispatchError('The inverter clock or fault status needs checking first.')
            soc=await read_verified_battery_soc(client,unit_id=UNIT_ID)
            if direction=='charge' and soc>=95:raise DispatchError('Battery is already nearly full.')
            if direction=='discharge' and soc<=10:raise DispatchError('Battery is too low to discharge.')
            if direction=='discharge' and state['permission']!=1:
                raise DispatchError('Allow battery export in the controls below first.')
            selected=config.charge_slots if direction=='charge' else config.discharge_slots
            available=[s.number for s in selected if not s.enabled]+[s.number for s in selected if s.enabled]
            temporary=[dict(row,slot=n) for row,n in zip(windows(begin,finish),available)]
            if not temporary:
                raise DispatchError('That run falls entirely in the midnight pause. Choose a later start or a longer run.')
            if len(temporary)>3:raise DispatchError('Could not make this temporary schedule.')
            # The owner's explicit quick action temporarily takes precedence.
            # This also works with all 7+7 slots full: borrow required slots and
            # pause both usual masks, retaining all original raw words in Store.
            charge=temporary if direction=='charge' else []
            discharge=temporary if direction=='discharge' else []
            plan=build_plan(raw,expected_charge=active_rows(config,'charge'),expected_discharge=active_rows(config,'discharge'),
                            proposed_charge=charge,proposed_discharge=discharge)
            await self.save(status='arming',baseline=state,baseline_hash=digest(state),current=state,current_hash=digest(state),
                pending=None,direction=direction,duration_minutes=duration_minutes,delay_minutes=delay_minutes,
                preserve_external=False,exact_restoration=None,external_changes_preserved=False,
                start_local=begin.isoformat(),end_local=finish.isoformat(),slot=temporary[0]['slot'],
                slots=[r['slot'] for r in temporary],midnight_pause=begin.date()!=finish.date(),battery_soc_percent=soc,error=None,
                clock_offset_seconds=clock_offset,
                active_utc=(begin.astimezone(timezone.utc)+timedelta(seconds=clock_offset)).isoformat(),
                cleanup_utc=(finish.astimezone(timezone.utc)+timedelta(seconds=clock_offset)).isoformat(),
                message='Saving your temporary '+direction+' schedule.')
            started=True
            if state['mode']==1:await self.write(client,MODE_ADDR,0)
            for step in plan.steps:await self.write(client,step.address,step.value)
            if self.clock().astimezone(begin.tzinfo)>=begin:
                raise DispatchError('Saving took too long to meet the start time. Use Stop to restore your settings.')
            await self.write(client,MODE_ADDR,1)
            await self.save(status='scheduled',message=direction.title()+' scheduled. Your usual settings will return afterwards.')
            return self.status()
        except BaseException as exc:
            if started:
                await self.save(status='review',error=str(exc),message='Action needs checking. Press Stop to restore your settings.')
            raise
        finally:client.close()

    async def stop(self,*,host,port,completed=False):
        if not self.busy:return self.status()
        if not self.trusted:raise DispatchError('Saved settings are damaged; inspect the inverter before restoring.')
        if self.record['status']=='waiting':
            await self.save(status='stopped',message='Cancelled. Your inverter settings were not changed.',error=None)
            return self.status()
        client=await self.connect(host,port)
        try:
            actual=await self.read(client)
            candidates=[self.record['current']]
            if self.record.get('pending'):candidates.append(self.record['pending']['after'])
            if actual not in candidates or self.record.get('preserve_external'):
                # Stop must still stop TOU when another app edited settings.
                # Keep those edits: only the commissioned mode 1->0 command
                # is permitted here, with full before/after verification.
                # Persist this intent before any attempt so recovery cannot
                # later mistake the external configuration for our own edits.
                await self.save(status='stopping',current=actual,current_hash=digest(actual),pending=None,
                    preserve_external=True,message='Stopping while keeping changes made in another app.',error=None)
                await self.write(client,MODE_ADDR,0)
                await self.save(status='stopped_with_changes',exact_restoration=False,external_changes_preserved=True,
                    message='Stopped in Self-consumption. Changes made in another app were kept. Check the schedules below before changing mode.',error=None)
                return self.status()
            await self.save(status='stopping',current=actual,current_hash=digest(actual),pending=None,
                            message='Stopping and restoring your saved settings.',error=None)
            baseline=self.record['baseline']
            if actual==baseline:
                await self.save(status='completed' if completed else 'stopped',exact_restoration=True,external_changes_preserved=False,
                    message='Your original mode and schedules are restored.')
                return self.status()
            # Pause execution, disable masks, restore raw slot words, restore
            # original masks, and only then restore the original working mode.
            await self.write(client,MODE_ADDR,0)
            await self.write(client,CHARGE_START,0)
            await self.write(client,CHARGE_START+1,0)
            for key,base,offset in (('charge',CHARGE_START,2),('discharge',DISCHARGE_START,0)):
                for i in range(offset,len(baseline[key])):
                    await self.write(client,base+i,baseline[key][i])
            await self.write(client,CHARGE_START,baseline['charge'][0])
            await self.write(client,CHARGE_START+1,baseline['charge'][1])
            await self.write(client,MODE_ADDR,baseline['mode'])
            if await self.read(client)!=baseline:raise DispatchError('Original settings could not be fully verified.')
            await self.save(status='completed' if completed else 'stopped',exact_restoration=True,external_changes_preserved=False,
                message='Your original mode and schedules are restored.',error=None)
            return self.status()
        except BaseException as exc:
            await self.save(status='review',error=str(exc),message='Restoration needs checking. No automatic retry was made.')
            raise
        finally:client.close()

    async def tick(self,*,host,port):
        status=self.record['status']
        if status=='recovering':return await self.stop(host=host,port=port)
        if status=='waiting':
            begin=datetime.fromisoformat(self.record['start_local'])
            now=self.clock()
            if now>=begin:
                await self.save(status='stopped',message='Start time was missed. No battery action was started.',error=None)
            elif now>=begin-timedelta(minutes=2):
                try:
                    return await self.start(host=host,port=port,direction=self.record['direction'],
                        duration_minutes=self.record['duration_minutes'],delay_minutes=self.record['delay_minutes'],
                        confirmation=CONFIRM,local_now=now.astimezone(begin.tzinfo),_begin=begin)
                except Exception as exc:
                    if self.record['status']=='waiting':
                        await self.save(status='stopped',message='Could not start. Your inverter settings were not changed.',error=str(exc))
                    raise
            return self.status()
        if status not in ('scheduled','running'):return self.status()
        now=self.clock()
        if now>=datetime.fromisoformat(self.record.get('cleanup_utc') or self.record['end_local']):
            return await self.stop(host=host,port=port,completed=True)
        if status=='scheduled' and now>=datetime.fromisoformat(self.record.get('active_utc') or self.record['start_local']):
            await self.save(status='running',message=self.record['direction'].title()+' window is active. Battery output follows inverter limits.')
        return self.status()
