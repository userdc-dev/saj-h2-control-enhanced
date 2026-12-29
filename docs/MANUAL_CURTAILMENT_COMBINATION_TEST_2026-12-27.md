# Owner's combined export and output-limit comparison

**Completed read-only observation:** **18:18:52–18:38:52 Adelaide**, 76 samples,
three owner setting changes, no read errors, no inverter writes. Remote directory:
`/config/.saj-h2-backups/manual-combination-20261227T074828Z`.
Root exec session **10336 exited0**. This process has no inverter-write calls or automatic
restoration. The owner explicitly said **leave the manual combination active**
afterward. Do not restore the old defaults over that latest instruction.

## Why the earlier twenty-minute run was superseded

The first long worker lost network at17:50 and its independent watchdog restored
1100 at17:51:27. The owner saved30.3% at17:52; a fresh observer adopted it without
activation. At**18:11:07**, before its18:13 deadline, the output field changed
externally to **100 (10%)**. Its attempt to restore refused to overwrite the
foreign value. The owner confirmed that the change was deliberate and that
they were trying export limiting together with power adjustment.

The old host watchdog PID2045725 was stopped as a superseded controller. The
old journal is **external_change_preserved**, not falsely marked restored.
Its helper now treats that state as terminal, with a regression test proving
that even a later manual return to303 cannot trigger an old automatic restore.
The earlier helper was retained before the atomic source update. No installed
HA component was changed. The interrupted long experiments must not be reported
as a completed uninterrupted twenty-minute30.3% test.

## Owner's saved combination and real surplus

The owner confirmed **Soft/Hard generation limit** as the selected/saved lower
app option. Named settings reads at the start showed:

- App mode1 (Time-of-Use), fallback1 (self-use), both schedule masks0.
- Inverter grid-port output **raw100 = 10%**.
- Export control **mode1 / Total Power**, current-limit word0.
- Export power word **raw65435**, which is **−101 as signed16-bit**. Using the
  previously paired9900W basis this numerically corresponds to about−1000W.
  The app's intended negative value/semantics remain awaiting owner clarification;
  do not declare that this encodes an import request or the generation selector
  without a paired app observation or applicable manufacturer documentation.
- Profile code91/rating9900, firmware[5042,2018,65535,2100,1001,1001].
- Original SOC limits[15,10,100], other three power limits1100, forced-charge
  power200 and battery export permission1 unchanged.

Comparing the documented57-word page against the original04:31 capture finds
changes only at **0x3647,0x3650,0x365A,0x365C**. This does not identify a separate
Hard/Soft bit; a sign/mode hypothesis is not a verified setter.

Initially house demand exceeded solar, so zero export was not a valid limiting
test. The owner then reduced house load on request. At**18:15:55**, PV3745W,
house1240W, export2519W, battery15W and SOC100% established a real surplus.
At continuous recording start**18:18:52**, PV3613W, house1050W, export2572W,
reported inverter AC3341W, battery12W, SOC100%, running2 and eight faults zero.

The recorder reads the fixed documented settings page, enabled masks, named
power/status blocks and profile. It records every settings change and the time
each configuration has remained steady. An earlier telemetry gap is not filled
or invented. Declining evening solar alone must not be called curtailment.
If the setup changes during the window, report separate steady intervals.

## Changes during recording

- **18:28:05 Adelaide:** export raw65435 changed to50, a positive target of
  about495W on the paired9900W scale. Output remained100 (10%), mode1.
  Export remained above2kW immediately afterward.
- **18:30:11 Adelaide:** output changed to1100 (110%). This is the observed
  register-change timestamp; do not infer a native Save time.
- **18:32:17 Adelaide:** operating mode changed from1 to0 (Self-consumption).
  Export stayed[50,0,1], both schedule masks0. At18:33:38, PV2966W, house886W,
  export2095W, battery14W, SOC100%, running2, eight fault words zero.

These owner edits are preserved. The twenty-minute recording spans different
configurations; it is not a twenty-minute stable test of one combination.
The earlier negative value no longer describes the active setting, regardless
of any later answer about the owner's historical negative-value intent.

## Separate native-app persistence issue reported during observation

The owner reports that **Export limitations → Time of Use Export Limitations**
returns toOff after enabling, adding a schedule and saving, and the schedule
also disappears after refresh. They selectedall days and saw no error. Exact
time bounds, entered watts and success-message wording are not supplied.
Do not classify this as the normal delay before physical response. It may be
failed storage, a failed readback, app encoding/validation or firmware support;
the current evidence does not identify which. The owner repeated the comparison
with **one day selected and that schedule also disappeared**. This reproduces
the issue beyond the all-days case; it does not prove a firmware cause.

The local documented register map and pinned Stanus source do not identify
this separate export-schedule table or enable flag. The running recorder
therefore cannot prove whether that flag briefly becomesOn. It records only
the named all-day settings and ordinary battery TOU masks; **0x3660 is not the
timed solar-export enable**. No new register writes were introduced.

The app's−1000..9900W range is confirmed by the supplied screenshot. The earlier
negative raw word was signed−101; that observation alone does not establish
whether SAJ interprets a negative target as import bias or another function.
The positive500W case avoids that semantic ambiguity.

SAJ's [H2/HS2/HS3 configuration guide](https://au.saj-electric.com/hubfs/Guides%20and%20Manuals/HS3/H2_HS2_HS3_AS2_AS3_Configuration_Instructions_V1.0_en.pdf#page=67)
shows the timed-export menu. A [different H2-LS2 manual](https://www.saj-electric.com/hubfs/Guides%20and%20Manuals/H2/H2-%285K-12K%29-LS2/en/H2-%285K-12K%29-LS2_User_Manual_en.pdf#page=81)
illustrates repeat/date/time/power fields and page-levelSave. Neither establishes
support or a fix for this owner's S3-A firmware2.018 persistence failure.

## Completion status

Complete: **76 samples over1200seconds**, no recorded read errors, non-running
state or faults. SOC100% throughout; battery5–21W. The trace contains four
configurations, not a single twenty-minute hold:

| Mode / output / export raw | Samples | Longest sampled steady duration | Measured export |
|---|---:|---:|---:|
| TOU /100 /65435 |35|537.46s|2,207–2,608W|
| TOU /100 /50 |8|111.27s|2,114–2,203W|
| TOU /1100 /50 |8|110.42s|2,122–2,292W|
| Self-consumption /1100 /50 |25|381.94s|1,889–2,207W|

The positive~495W target remained readback-confirmed for about10.5minutes across
the last three intervals. Export stayed above target; output and operating mode
changed within that period. Neither a delayed response nor a controlled plateau
demonstrated effective curtailment. Declining evening PV is not counted as a fix.

Final double read at18:39:13–14 still showed[50,0,1]. The owner then changed
the all-day target again; independent double read at**18:39:53–56** showed
**[0,0,1]**, mode0, output1100, both masks0, original SOC/power/profile guards.
PV2,724–2,734W, house887–906W, export1,840–1,853W, battery12W, SOC100%, healthy.
This later zero target was not held for a fresh twenty-minute comparison.
**Owner configuration left active; no automatic restoration remains running.**

Both retired host watchdog PIDs are absent. Ten installed component hashes
match the prior deployed baseline. Forecast learning remains51hours, historical
eligible71hours,44issued predictions and42scored; HA was not restarted or
deployed. No Max charge action was performed. Raw events, intervals, journals,
CSV, final checks and hash/learning verification are retained in
[the evidence folder](evidence/manual-combination-2026-12-27/overview.json).
The prior offline suite was286discovered/284pass/two platform skips; final
collection/analysis helpers passed Python compilation. Curtailment and native
timed-export persistence remain unresolved; no working HA export actuator is claimed.
