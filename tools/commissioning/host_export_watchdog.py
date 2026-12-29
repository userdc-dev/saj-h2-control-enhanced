"""Run on the Docker HOST, separately from the HA container and test worker."""
import argparse
import json
import subprocess
import time

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directory')
    args=parser.parse_args()
    if not args.directory.startswith('/config/.saj-h2-backups/solar-export-pilot-'):
        parser.error('Expected an isolated solar-export-pilot backup directory')
    deadline=time.monotonic()+15*60
    while time.monotonic()<deadline:
        try:
            result=subprocess.run(['docker','exec','homeassistant','python',
                args.directory+'/solar_export_pilot.py',args.directory,'recover'],
                capture_output=True,text=True,timeout=40)
            print(json.dumps({'at':time.time(),'returncode':result.returncode,
                              'stdout':result.stdout,'stderr':result.stderr}),flush=True)
            if result.returncode==0:return 0
        except Exception as exc:
            print(json.dumps({'at':time.time(),'error':str(exc)}),flush=True)
        time.sleep(5)
    print('Watchdog timed out; inspect saved journal and inverter before further commands.',flush=True)
    return 1

if __name__=='__main__':raise SystemExit(main())
