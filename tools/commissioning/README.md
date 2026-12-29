# Isolated export commissioning tools

These are finite diagnostic tools, **not an HA export-control integration**.
Read [the owner-specific hardware evidence](../../docs/SOLAR_EXPORT_LIVE_TEST_2026-12-27.md)
first. Saved zero/3 kW settings have not produced a successful physical response
in the completed FC06 or FC16 trials. All four restored successfully and no
trial remains active. Do not expose this pilot as a working VPP actuator.

The supported installation is fixed to the already commissioned profile:
identity [91,9900,0], main/control firmware 5042/2018, export baseline
[1100,0,0], Self-consumption, no enabled TOU rows. Existing protection, user
schedules, monitor, Recorder and learning are never written by these tools.
The protocol reader is loaded from the installed controller in /config.

`solar_export_pilot.py` supports these commands:

- `prepare`: read and journal a surplus-solar baseline for zero export.
- `prepare-three`: baseline for the app-paired raw 303 / 3000 W target, FC06.
- `prepare-three-fc16`: same target using FC16 with one word per request.
- `run` followed by the exact matching confirmation constant from the source:
  zero is bounded to two or six minutes; 3 kW to six minutes.
- `recover`: independent deadline/stale-heartbeat cleanup. Exit 10 means waiting,
  0 terminal/restored (or an expired unstarted preparation), 20 needs inspection.

The first argument is always a new isolated directory under
`/config/.saj-h2-backups/solar-export-pilot-<UTC timestamp>`, containing a copy of
the pilot. Prepare refuses to overwrite an existing journal. Only one supervised
pilot should operate on the inverter; this is not a multi-controller lease API.
The installed HA controller has no export writer, and this pilot checks full
TOU/protection snapshots for concurrent changes instead of claiming it shares
HA's in-process command lock. It preserves external export changes.

Before `run`, start `host_export_watchdog.py <directory>` on the **Docker host**
as an independent process with persistent stdout/stderr logging. It must be able
to run `docker exec homeassistant`; do not run it inside the HA container or as
an unawaited request-local coroutine. The pilot requires the watchdog-alive
marker before arming. The original live deployment used the equivalent detached
host Python subprocess; raw recovery logs are retained under /tmp on that host.

`journal.json` preserves intent and exact baseline; `observations.jsonl` retains
measurements and write verification. File locks serialize worker/recovery and
atomic fsynced journal replacement precedes writes. Restoration disables mode
before restoring the inactive target. Uncertain writes are not resent. Software
cleanup still needs a reachable host and inverter: no inverter-native expiry
for these settings has been demonstrated.

`inspect_export_meter_readonly.py` reads named meter-status, settings-sequence
and raw export/site power addresses without any write path or broad scan.
`analyze_solar_export_pilot.py <observations.jsonl>` summarizes actual measured
response separately from command acknowledgement and restoration; negative
signed grid power denotes export in these test reports. It checks a final
five-sample tolerance of 350 W and near-idle battery, not exact instantaneous zero.

Regression checks: `python -m unittest discover -s tests -p test_solar_export_pilot.py`.
These use a fake inverter and do not start a hardware trial. Real hardware
response and restoration evidence must always be reported separately.
