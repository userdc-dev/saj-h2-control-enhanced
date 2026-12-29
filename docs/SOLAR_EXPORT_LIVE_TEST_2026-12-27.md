# Physical solar export trials — 27 December 2026

**Subsequent owner-led Hard observation and functional ceiling comparison:**
see [the later test report](HARD_EXPORT_LIVE_TEST_2026-12-27.md). Both additional
windows finished and restored; physical curtailment remains unresolved.

The owner explicitly authorized physical curtailment/export testing, then asked
for a 3 kW comparison after the zero-export trials. These were daytime tests on
the installed H2-10K-S3-A, main 5042 / control 2018. No Max charge action was run.

## Completed results

| Trial (Adelaide time) | Target | Actual mean export during trial | Mean PV | Power response | Restore |
| --- | --- | --- | --- | --- | --- |
| 12:43:16–12:45:24 | 0 W, FC06 | 6.814 kW | 10.054 kW | Failed | Exact, verified |
| 12:46:51–12:52:58 | 0 W, FC06 | 6.879 kW | 10.092 kW | Failed after six minutes | Exact, verified |
| 12:54:14–13:00:18 | 3,000 W, FC06 | 6.959 kW | 10.088 kW | Failed after six minutes | Exact, verified |
| 13:01:39–13:07:48 | 3,000 W, FC16 one word/call | 6.925 kW | 10.084 kW | Failed after six minutes | Exact, verified |

All four trials completed, including post-restoration observation windows.
The fourth used the same 3,000 W target and FC16 with **one word per call**.
This was an alternative documented transport-format comparison, not a guess at
different addresses, mode codes, protective limits or a repeated uncertain write.
It did not fix physical enforcement. Across all four trials there were 219
power observations and 16 verified writes (eight activation, eight restoration).
No sampled grid import or new fault was observed; SOC stayed at 100%.

## Paired owner app evidence

- Initial owner report: Export Limitation Off; raw block [1100, 0, 0].
- During zero trial the owner reported Enabled / Total Power / 0 W and supplied
  a 12:48 screenshot: All Day Export Limitation On, Total power mode, 0 W,
  Soft export limit, displayed input range -1000 to 9900 W.
- During the 3 kW trial the owner supplied a composite screenshot (12:55–12:56):
  All Day On, Total power mode, **3000 W**, Soft export limit. The separate
  Time-of-use export limitation page is **Off**, so an enabled timed-export
  policy is not the explanation for these results.
- Raw **0x365A = 303** pairs with app **3000 W**. The documented candidate formula
  9900 × raw / 1000 gives 2999.7 W, matching the rounded app display. Zero is
  invariant. These are app-display pairings, not proof of physical limiting or
  a verified arbitrary/signed-value setter across the full range.

The physical result is unambiguous despite the saved app target: PV stayed near
10.1 kW while the house used roughly 3.0–3.2 kW and the full battery was almost
idle. The inverter's meter continued reporting about 6.8–7.0 kW export.
An app setting or Modbus readback alone must not be described as successful
curtailment. A working zero/site export action is **not commissioned**.

## Meter and status checks

During the long zero trial, named read-only diagnostics returned:

- Meter mode reported 1 (documentary single-phase meter).
- Meter A status 1, online, about 246.5 V, signed power -6841 W.
- Site signed grid power -6863 W, closely matching Meter A.
- Meter B offline (no second-meter control was attempted).
- All eight polled inverter/BMS fault words were zero; running state 2.
- SOC stayed 100%, sampled battery magnitude below 0.1 kW.
- Settings sequence 0x401B read 0; do not treat that undocumented firmware
  behavior as proof of a missing commit operation.

Meter absence, an incorrect displayed target, an enabled export-time policy
and a simple five-minute activation delay were not supported by the completed
observations. The precise enforcement/apply failure remains unconfirmed. Do not
claim a firmware defect solely from this evidence.

## Scope and cleanup

The isolated pilot changes only **0x365A** (target) and **0x365C** (total-power
mode 1). Original inactive block [1100,0,0] is retained. It sets the target while
limiting is Off, then enables total-power mode. Cleanup disables mode first,
then restores inactive target 1100. It does not touch 0x365B, 0x3660, TOU words,
working/fallback modes, battery protection, BMS, country, grid/installer limits,
hard-limit settings or user data.

Each trial records a full TOU/profile/protection baseline, requires surplus PV,
SOC >=97%, healthy running state and plausible signed energy balance. Every
write intent is persisted with fsync before transmission; FC03 checks follow
each command. No lost/uncertain write is resent. External export changes are
preserved; unrelated changes abort the trial and are reported, never restored
over the owner's edits. Sustained unexpected import/battery flow aborts it.

A separate **host Python watchdog**, outside the HA container's process tree,
calls recovery every five seconds. File locks serialize it with the worker.
It restores at the recorded deadline or after 35 seconds without a heartbeat,
and can reconnect following an HA container restart. A prolonged host/inverter
outage still prevents software cleanup; no inverter-native export expiry has
been established. No deliberate HA shutdown or real power loss was induced.

The unchanged HA integration remains **v0.5.47**. The test scripts live under
its backup directory and repository tools/commissioning; they are not an enabled
HA service, general actuator or unattended price controller. Existing capability
flags remain false. HA did not need another restart. Full-battery hours are
already excluded from learning, and no forecast-learning files were cleared.

The final independent double read returned **[1100,0,0]**. All four complete
TOU/profile/protection baselines matched each other and their final guards.
Each host watchdog exited cleanly with code 0; no test remains scheduled or
active. Installed controller hashes still match v0.5.47. Forecast metadata still
shows 51 live learned hours, 71 validated historical hours, 44 issued records and
42 scored days, matching the post-forecast-repair state before these trials.

## Reproducible evidence

Workspace raw telemetry files: live-solar-export-trial.jsonl,
live-solar-export-long-trial.jsonl, live-solar-export-three-trial.jsonl,
live-solar-export-fc16-trial.jsonl. Matching summary JSON separates target
acknowledgement, measured response and exact restoration. Journals, original
baselines and raw observations are retained remotely in:

- /config/.saj-h2-backups/solar-export-pilot-20261227T021250Z (short zero)
- /config/.saj-h2-backups/solar-export-pilot-20261227T021626Z (long zero)
- /config/.saj-h2-backups/solar-export-pilot-20261227T022348Z (3 kW FC06)
- /config/.saj-h2-backups/solar-export-pilot-20261227T023116Z (3 kW FC16)

The pilot has 15 offline regression tests: exact restoration order, missing
watchdog, applied/unapplied lost acknowledgements, failed restoration without
resend, external edits, expired-worker recovery, invalid values and the bounded
3 kW/FC16 scopes. Full suite: 246 discovered, 244 passed, two POSIX-only skips.
Copies of the complete telemetry and summaries are retained in
[the repository evidence directory](evidence/solar-export-2026-12-27/overview.json).
Final workspace checks: live-solar-export-final-journal-check.txt,
live-solar-export-final-settings.txt, live-solar-export-complete-evidence.json.

## Remaining work

Both FC06 and FC16 comparisons failed to enforce the saved target. Compare the app's own
Save/apply operation under a new bounded watchdog and/or obtain the applicable
manufacturer control definition for this firmware. That comparison needs actual
app access, not guesses at additional registers. Do not switch to hard export
limit or change a grid/battery power limit as an untested workaround.

Even if one target later works, verify zero, a nonzero cap, load changes, PV
changes, restoration, outage/conflict behavior and approved site bounds before
advertising a general export actuator or enabling negative-price automation.
