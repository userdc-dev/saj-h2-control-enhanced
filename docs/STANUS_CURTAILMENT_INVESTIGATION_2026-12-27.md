# Stanus74 curtailment control — source audit and live comparison

The owner specifically requested investigation, testing and reuse of
[stanus74/home-assistant-saj-h2-modbus](https://github.com/stanus74/home-assistant-saj-h2-modbus).
The exact source examined is commit **407f249708567e16d8af7671991f1ee714ce0b0e**.

## Actual implementation

- [number.py](https://github.com/stanus74/home-assistant-saj-h2-modbus/blob/407f249708567e16d8af7671991f1ee714ce0b0e/custom_components/saj_h2_modbus/number.py#L46)
  defines `number.saj_export_limit_input`, range 0–1100, step 10. It passes the
  raw integer to the setter; it does not multiply a displayed percent by ten.
  Raw 500 means 50%, not 500%.
- [charge_control.py](https://github.com/stanus74/home-assistant-saj-h2-modbus/blob/407f249708567e16d8af7671991f1ee714ce0b0e/custom_components/saj_h2_modbus/charge_control.py#L122)
  maps `export_limit` to **0x365A**, processes it through the generic setting
  handler and updates `AntiRefluxPowerLimit` in its optimistic cache.
- [hub.py](https://github.com/stanus74/home-assistant-saj-h2-modbus/blob/407f249708567e16d8af7671991f1ee714ce0b0e/custom_components/saj_h2_modbus/hub.py#L1094)
  passes an integer and unit 1 to the write helper.
- [modbus_utils.py](https://github.com/stanus74/home-assistant-saj-h2-modbus/blob/407f249708567e16d8af7671991f1ee714ce0b0e/custom_components/saj_h2_modbus/modbus_utils.py#L720)
  chooses **FC06** for an integer and FC16 for a list. Thus this export setter
  issues a single FC06 word write, not a hidden apply/commit sequence.
- There is **no export-mode enable write to 0x365C**, no Hard/Soft selector
  setter, no operating-mode switch and no measurement-based verification of
  curtailment in this path. The repository exposes 0x365C as a read-only sensor.
  Its own overview says 0x365A applies only in mode 1 or 3.
- The input updates optimistically after queuing. Its displayed value is not
  evidence that the physical command ran or reduced export. The actual saved
  readback and measured watts must be checked separately.

The README advertises zero-export control, but this source path is the same
target operation tested previously here. An independent owner reported the
same nonresponse in [discussion #136](https://github.com/stanus74/home-assistant-saj-h2-modbus/discussions/136);
it has no replies. That report is corroborating context, not a diagnosis of the
present inverter. Do not install an extra poller or replace Safe Monitor merely
because the README advertises curtailment.

## Concrete comparison implementation

`tools/commissioning/stanus_export_trial.py` imports the **actual unmodified
upstream handler** and utility module, pinned by commit and SHA256, in an
isolated process. MIT license and provenance are retained alongside the source
under `tools/commissioning/upstream/stanus-407f2497`. Its real export command
handler executes; a restricted transport accepts exactly one **0x365A=0**
command and journals it before transmission. Only standalone HA UI notification
scheduling is suppressed. The full third-party integration is not installed or
claimed tested.

Local patching appended one final newline to each copied source file; no
executable source was changed. Removing that byte reproduces the upstream Git
blobs exactly: charge_control.py `d5a50cee34cb1672e300384cec093f49268ef97c`,
utils.py `a43fbaf68cb27879e09dac8445b5fd9960fe4369`. Byte SHA256 pins protect
the local copies. This normalization is recorded in archived provenance.

The host watchdog and wrapper separately enable total-power limiting and test
**idle TOU mode 1**, with both schedule masks zero and fallback self-use. This
checks an operating-mode hypothesis without a charge/discharge schedule or
battery Max charge. Cleanup disables export first, restores inactive target
1100, then restores mode 0. The trial is limited to six minutes, ends early on
fault/standby, battery activity or 0.03 kWh sampled import, and verifies recovery.
Unknown app selector, SOC/BMS and grid-code protections remain untouched.

First live window, remote directory
`/config/.saj-h2-backups/stanus-export-trial-20261227T064350Z`:
zero target and mode 1 were confirmed at **17:14 Adelaide**. Export stayed about
1.3–1.5 kW. One direct snapshot FC03 timeout at 17:17:45 ended the window early;
all settings restored at 17:17:52, followed by three healthy recovery samples.
This was not a completed six-minute enforcement test.

The subsequent harness adds exactly **one FC03 retry** for communication
timeouts, including the installed double-snapshot reader. It does not retry
writes or treat an invalid/unsupported response as a transient communication
failure. A second failed read ends the trial and restores settings. The saved
first trial is immutable. The second trial uses a new directory:
`/config/.saj-h2-backups/stanus-export-trial-20261227T064921Z`.

That second window **completed the full six minutes**, with 52 active power
samples between 17:19:45 and 17:25:45 Adelaide. Export was **1.187–5.554 kW**,
mean **3.764 kW**, despite the confirmed zero target and enabled total-power
mode. No fault, standby or sampled import occurred. Export Off was restored at
17:25:53; mode 0 at 17:25:55; final guards and three normal recovery samples
passed. The process exited zero. Thus the actual upstream handler plus the
missing enable and idle-TOU comparison did **not** curtail this inverter.

## Separate grid-port output control

The owner's 17:16 elekeeper screenshot shows:

- Reactive power compensation: Volt-var curve.
- Inverter grid-port input power: 110%.
- Inverter grid-port output power: 110%.
- AC coupling maximum grid connection limit: Off.

These controls must not be conflated. **The owner subsequently reopened the
page during the FC16 test and confirmed output 30.3%**, paired with our verified
0x3650 raw 303. This confirms the app display mapping, while physical power
remained above the target. The owner also confirmed pressing Save beside that
same field; the precise phone event time is not available, but confirmation was
received by 17:29:25. No immediate reduction was observed. The prior FC06
comparison did not physically reduce output either.
`production_fc16_trial.py` tests only the same documented **0x3650=303**, then
exact **1100**, using **single-word FC16** instead of FC06. It writes no adjacent
word, mode, export setting or AC-coupling/reactive parameter. This is a command
format comparison, not a new guessed register.

Final results are below. Neither mechanism is an enabled HA curtailment actuator:
neither demonstrated repeatable measured reduction and rebound.

The first FC16 output window, directory
`/config/.saj-h2-backups/production-fc16-trial-20261227T065616Z`, ran from
17:26:34 to 17:30:55, then ended early after two FC03 timeouts. A late response
carrying the previous transaction ID interfered with the second read. Exact
1100 restoration and healthy operation were verified. The native Save
comparison was therefore observed for only about 1.5 minutes before restoration,
not a full five-minute native-Save delay test.

The final harness reconnects **before the single read-only retry**, discarding
late responses. Writes remain one-shot. Polling in the FC16 comparison is
slower (15-second sleep between full checks). New directory:
`/config/.saj-h2-backups/production-fc16-trial-20261227T070227Z`.
Both earlier trials and their original source copies remain immutable.

## Completed final output comparison and exact current state

The final single-word FC16 comparison ran from **17:32:47.794 to 17:39:02.905
Adelaide** (the nominal six-minute observation ended on the next polling
boundary, 6 min 15 s of active setting). It completed normally with **22 active
samples**, no communication error/retry, no fault/non-running sample and zero
sampled cumulative grid import. PV stayed **5.593–5.906 kW**, mean 5.756 kW.
Reported inverter AC stayed **5.222–5.567 kW**, mean 5.407 kW, above the nominal
3 kW request. Export ranged **2.812–4.823 kW** as house demand changed; several
late samples were still exporting about **4.7–4.8 kW**, beyond five minutes.
The period when export was under 3 kW already had similar house/PV balance
before activation; do not call that limiting. After restoration, PV continued
its afternoon decline (mean 5.571 kW over three recovery samples), with no
restoration rebound demonstrating earlier limiting.

Exactly **two FC16 writes, one word each**, were sent to 0x3650: 303 and exact
1100. Neither an adjacent word nor another setting was written in this window.
The worker exited zero; all four host watchdogs exited zero and are no longer
active. The app's earlier same-value Save is documented separately; it was not
repeated during this final window, so do not invent a continuous five-minute
native-Save test across the intervening restoration.

At **17:40:02 and 17:40:04**, an independent read-only double check confirmed:

- Full commissioned TOU/profile/protection baseline equality.
- Self-consumption mode 0, fallback self-use and both enabled schedule masks zero.
- Export limitation **Off [1100,0,0]**.
- Grid-port output raw **1100 = 110%**, restored to the original app value.
- Running state 2, eight fault words zero, SOC 100%, healthy solar production.

The owner's unknown lower Soft/Hard selector was not changed by the assistant;
do not claim it was restored to Soft. No trial remains active. Installed HA is
still **v0.5.47**, with ten component hashes matching the pretest deployment.
Forecast learning remains **51 h**, historical calibration **71 eligible hours**,
**44 issued records / 42 scored days**. No HA restart or control-component
deployment occurred for these tests.

Four complete journals, all timestamped observations, phase summaries, native
app pairing, original source provenance, terminal watchdog records and final
checks are in [the evidence directory](evidence/stanus-curtailment-2026-12-27/overview.json).
The full Python suite is **277 discovered / 275 pass / two platform skips**;
20 new harness tests cover actual upstream writes, missing enable, lost write
acknowledgements, foreign changes, first standby, read-only retry/reconnect,
immutable source pins, one-word FC16 scope and independent cleanup.

## Outcome and next supported step

Installing the complete Stanus74 integration would add a second poller and the
same ineffective control, not a demonstrated curtailment fix. Its exact export
handler has now been tested here; the missing total-power enable and a different
working mode were also tested. App display mapping of the separate output
setting is confirmed, yet its physical enforcement remains unproven. No result
justifies exposing an HA slider as a working solar/export actuator.

The unresolved requirement is the supported activation/apply behavior or
firmware prerequisite for this hardware. A concrete
[technical support enquiry](SAJ_CURTAILMENT_SUPPORT_REQUEST.md) is prepared,
**not sent**. It asks for the exact S3-A procedure, output-limit semantics,
Hard/Soft selector, firmware prerequisites and supported volatile setpoints.
Do not guess R5/HS3 registers, alter AC-coupling/reactive/grid-code controls, or
repeat the same target without a specific new mechanism to validate.
