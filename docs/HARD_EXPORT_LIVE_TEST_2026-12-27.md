# Owner-selected Hard observation and functional output-ceiling test

**Later investigation:** the owner then requested Stanus74 specifically.
[The subsequent report](STANUS_CURTAILMENT_INVESTIGATION_2026-12-27.md) records
actual upstream handler execution, the complete idle-TOU zero-export test,
single-word FC16 output comparisons and the confirmed 30.3% native app pairing.
All subsequent tests finished and restored; curtailment remains unresolved.

Curtailment remains **unresolved and not commissioned**. A saved target and a
successful Modbus acknowledgement did not demonstrate physical power control.
The evidence does not yet establish a firmware defect or that the app's lower
Hard selector was saved.

## What actually ran

The owner enabled all-day **5,000 W**, first reporting the third Soft/Hard
generation option, then **Hard export limit**. Read-only capture confirmed
0x365A..C **[505,0,1]**, including a 7.242 kW export reading after the reported
Hard change. The lower selector has no known register. Whether it persists after
its separate Save/reopen remains unconfirmed. No other change appeared in the
documented 0x3644..0x367C page; no unknown selector address was guessed.

| Adelaide time | Comparison | Measured effect | Restoration |
| --- | --- | --- | --- |
| 15:11–15:17 | Observe owner's active 5 kW setting, no activation write | PV mean 10.198 kW; export initially 5.859 kW then below 5 kW as household demand rose | Exact export Off baseline, guarded settings unchanged |
| 15:21:28–15:27:38 | Functional 0x3650, 1100→303→1100, nominal 3 kW candidate | PV 10.215–10.290 kW, mean 10.240 kW; mean export 4.123 kW | Original ceiling 1100, export Off, guarded settings unchanged |

The first window had 46 active and three recovery power samples. One FC03
telemetry timeout at 15:16:55 ended observation shortly before the deadline;
cleanup still succeeded and the worker honestly exited with that error.
Cleanup verified **0x365C=0**, then **0x365A=1100**. The independent host watchdog
subsequently returned zero. No inverter trip was observed. Household demand
rose toward 6 kW while PV stayed about 10.2 kW, so export falling below 5 kW
does not demonstrate curtailment. The target became nonbinding; this is **not a
conclusive saved-Hard enforcement test**.

The second test had 50 active and three recovery samples, no telemetry error,
zero sampled cumulative import, and only two verified writes: **0x3650=303**,
then **0x3650=1100**. This documented functional power limit was lowered below
its original ceiling; country, grid-code voltage/frequency, SOC/BMS, charge
limits, operating modes, schedules and the app selector were untouched. It is
a candidate mechanism, not a verified total-PV actuator on this firmware.
House load rose from about 6 to 7.2 kW near the end, reducing export toward 3 kW
while PV remained 10.3 kW. Export remained near 3 kW after restoration. That is
household demand absorbing solar, not demonstrated curtailment. Neither test
ran a battery Max charge action.

## Final verification and evidence

At **15:29:02 and 15:29:04 Adelaide**, an independent read-only double check
confirmed full guarded baseline equality, export **[1100,0,0] (Off)**, functional
ceiling **1100**, running state 2 and all eight fault words zero. PV was
10.236/10.242 kW and export 4.095/4.116 kW. Both workers and host watchdogs have
finished. The owner's unmapped lower selector was left untouched; do not claim
that Soft was restored.

Installed component hashes still match pretest v0.5.47. Forecast learning is
**51 h**, historical calibration **71 eligible hours**, **44 issued records / 42
scored days**. Live battery action status remains completed; TOU enabled masks
remain zero, with all unused raw rows preserved. No HA restart or controller
deployment occurred during these isolated tests.

Complete journals, **102 timestamped power observations**, paired app-change
captures, terminal watchdog logs, summary statistics and final checks are in
[the evidence directory](evidence/hard-export-2026-12-27/overview.json).
Original remote directories:

- `/config/.saj-h2-backups/app-generation-trial-20261227T044101Z`
- `/config/.saj-h2-backups/production-ceiling-trial-20261227T045103Z`

The engines remain isolated in `tools/commissioning`, not enabled HA services.
Eleven new offline tests cover cleanup scope, uncertain acknowledgements,
external edits, early stop and watchdog recovery. Full suite: **257 discovered,
255 pass, two platform skips**. These are software checks, not certification of
physical limiting.

## Remaining blocker

Confirm the lower selector persists as Hard after its own Save and reopening;
the 5 kW target is proven saved but that lower selector is not. If Hard is
confirmed, the evidence still does not identify a missing enable, supported
firmware mechanism or installer prerequisite. A supported SAJ map or app
comparison is needed before exposing a working actuator. Do not guess
addresses, alter country/protection settings, or repeat unchanged target tests
without a specific new finding that could explain the absent response.
