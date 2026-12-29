"""Summarize measured power response separately from command acknowledgement."""
from datetime import datetime
import json
from pathlib import Path
from statistics import mean
import sys

path=Path(sys.argv[1])
events=[json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines() if line.startswith('{')]
samples=[e for e in events if e.get('kind')=='sample']
phases={phase:[e for e in samples if e['phase']==phase] for phase in ('before','limited','after')}
report={}
for phase,rows in phases.items():
    report[phase]={'samples':len(rows)}
    if not rows:continue
    report[phase].update({key:round(mean(e[key] for e in rows),1) for key in ('pv_w','grid_w','load_w','battery_w','soc')})
    report[phase]['grid_min_max_w']=[min(e['grid_w'] for e in rows),max(e['grid_w'] for e in rows)]
    report[phase]['maximum_battery_magnitude_w']=max(abs(e['battery_w']) for e in rows)
    report[phase]['seconds_observed']=round((datetime.fromisoformat(rows[-1]['at'])-datetime.fromisoformat(rows[0]['at'])).total_seconds(),1)
limited=phases['limited'];tail=limited[-5:]
activation=next((e for e in events if e.get('kind')=='write_verified' and e.get('address')=='0x365a' and not e.get('restoring')),None)
raw_target=activation['export_raw'][0] if activation else None
target_w={0:0,303:3000}.get(raw_target)
report['target_raw']=raw_target
report['target_w_app_paired']=target_w
report['actual_target_response_pass']=(target_w is not None and len(tail)>=5 and
    all(abs(e['grid_w']+target_w)<=350 and abs(e['battery_w'])<500 for e in tail))
report['actual_zero_export_pass']=report['actual_target_response_pass'] if target_w==0 else None
report['fault_free']=not any(any(e['faults']) or e['run_mode']!=2 for e in samples)
report['any_measured_grid_import']=any(e['grid_w']>0 for e in samples)
restore=next((e for e in reversed(events) if e['kind']=='restored'),None)
report['exact_export_restore']=bool(restore and restore['export_raw']==[1100,0,0])
report['other_settings_unchanged']=restore.get('guards_unchanged') if restore else None
report['activation_and_restore_writes']=[{'at':e['at'],'address':e['address'],'export_raw':e['export_raw'],'restoring':e['restoring']} for e in events if e['kind']=='write_verified']
report['observation_count']=len(samples)
output=path.with_name(path.stem+'-summary.json')
output.write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
