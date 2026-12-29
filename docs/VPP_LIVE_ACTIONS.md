# Temporary battery actions — current verification

**Current deployment:** v0.5.44 installed and verified on 27 December 2026
Adelaide time. The earlier quota blockage resolved; v0.5.39's **0 · Now** defaults
and v0.5.40's compact Control page are live. The latest full raw readback exactly
matches the original settings. No battery action was started for this UI update.
Physical full-slot/overnight and daytime Max charge tests remain pending.

v0.5.41 additionally compacts both schedule editors to match the owner's
reference. The UI update did not change any inverter words. At deployment both
enabled masks were 0; do not restore the obsolete enabled Friday row from an
earlier backup. The owner's two visible example rows remain local unsaved drafts.

v0.5.43 adds validated, per-user/per-inverter tab draft recovery. Reloaded
edits remain drafts and require Save; changed outside-app baselines block saving
an old draft. Inline schedule warnings catch overlap, missing days and overnight
slot needs. A local countdown uses effective inverter-clock deadlines and waits
for server restoration confirmation. Last action details show the recorded
planned window, result and restoration flags. These changes do not add commands.
Live reload recovery, overlap warnings and clearing the unsaved test examples
were verified. No battery run was started to test the countdown; synthetic tests
cover the clock offset, pending deadline and focus behavior.

v0.5.44 adds a read-only automation discovery action and nine stable state
entities for future provider/price/EV/climate adapters. Existing service commands
remain the unattended execution path. No optimizer or automatic price dispatch is
enabled. See [the actual interface](AUTOMATION_INTERFACE.md) and
[the persistent owner roadmap](SMART_ENERGY_ROADMAP.md).

The compact header shows current Operating and Outside TOU state beside connection
status. One panel contains timing, quick actions and mode/export controls, with
schedules below. Fresh actual battery power/SOC appears beside the actions; stale
or failed monitor readings display unavailable. Existing monitor callbacks supply
this reading; there is no added Modbus polling. Live reading updates retain input
focus and schedule drafts. Guidance is under **About these controls**.

v0.5.40 also fixes stale failed-poll readings accruing estimated usage. Gaps break
energy integration, fixed daily supply still accrues, and historical ledgers are
not rewritten. Service timing rejects fractional input instead of truncating it.

**Owner's final UI preference:** Start in = integer + Now / Minutes / Hours, default **0 · Now**;
Now disables and ignores the integer. Run for = integer + Minutes / Hours. Remove
Seconds and Days. Now means the next available whole inverter minute, not an
unsupported immediate/sub-minute command. Both fields are bounded to 24 hours.

**Cost constraint:** do not test Max charge at night. No Max charge action was
started during this session. The one-time daytime follow-up completed at 10:02
Adelaide on 27 December: SOC was already 100%, BMS charge allowance zero, and the
configured import rate was positive. No charge action ran and no test cost was
incurred. The completed follow-up was deleted. See
[the daytime findings](DAYTIME_CHARGE_CHECK_2026-12-27.md). Do not start a test
drawing paid grid power. Max charge remains unverified live.

The owner explicitly requested live charge/discharge controls on the VPP page,
with a delayed five-minute maximum-discharge test, automatic schedule-list updates,
simple language and removal of the preview/rehearsal interface. This supersedes
the historical rehearsal-only feature scope. The old rehearsal services remain
read-only for compatibility and their journal is preserved; they are not shown.

The Control page now has **Start in**, **Run for**, **Max charge**, **Max discharge**
and **Stop & restore**. Start times use whole inverter minutes. A confirmation
explains the chosen direction, delay, length and restoration. No Refresh is needed.

## What the action does

The `vpp_dispatch.py` engine uses only the commissioned H2-10K-S3-A / v2.018 TOU
registers and mode values 0/1. It checks actual identity/firmware, fresh battery
SOC, export permission for discharge, self-consumption outside windows, inverter
clock/fault status and the requested duration. DST-crossing runs are refused.
Existing SOC, BMS, battery-current, grid/export and protection settings are never
written. Raw 100 is the existing maximum TOU grid-import/export target, not a
promise of fixed battery watts. Charge at raw 100 is a newly enabled action whose
field evidence must be reported separately from offline tests.

Before the first command, HA Store persists all 23 charge and 21 discharge words,
mode, fallback, permission, profile, fingerprints and proposed times. Each changed
word is journaled before a single FC06 attempt, then verified with complete reads.
There is no blind retry. The shared command lock serializes actions, manual mode,
permission, fallback and schedule writes. Other manual writes are refused while
an action owns the baseline. Polling still reads settings normally.

A real temporary TOU row is enabled. From v0.5.36 onward, the quick action pauses
the usual schedules and borrows the slots it needs, even when all 7+7 slots are
occupied. An overnight run uses two rows; a same-day run uses one. Whole-minute
firmware windows end at 23:59 and resume at 00:00, so the UI and confirmation
disclose a one-minute midnight pause. The complete original masks and raw words
are retained and restored, including the borrowed rows and disabled words.
The usual
readback sensors therefore update the actual schedule editor automatically, with
the added row labelled **Quick action**. HA publishes action state through the
same sensor attributes; navigating pages does not issue commands.

The inverter ends its time window itself. A 10-second HA task then stops TOU,
disables masks during restoration, restores every raw schedule word and original
masks, and finally restores the original working mode. Stop uses the same path.
Successful completion requires exact full-baseline readback. This is planned
cleanup, distinct from blindly rolling back an uncertain command.

## Restart, connection failures and external edits

The separate durable journal is keyed by control-entry ID. Restart never resumes
an interrupted action: it reconciles the last known/pending state and restores
the baseline. A lost acknowledgement pauses the action for inspection; explicit
Stop may reconcile the exact known before/after state before cleanup. Unknown
external edits are not overwritten. From v0.5.40, Stop can verify the known
mode 1→0 transition while keeping all foreign settings. It reports
`stopped_with_changes`, explicitly not an exact restore; review the schedules
before enabling TOU again. The preserved external-edit flag survives lost ACKs
and restart, preventing a later baseline restore over those edits. Unsupported
profiles/modes remain blocked. This recovery path has fake-inverter coverage;
it was not exercised against a competing live app. Damaged journals are
quarantined and retained.
A read failure before arming sends no command. Persistence failure cannot falsely
advertise a saved or restored state.

HA cannot remove a weekly TOU row while HA or the inverter is unreachable.
The power window still has an inverter end time, but an uncleared row can recur
the following week. The page and confirmation disclose this in plain language.
No hardware one-shot expiry or guaranteed offline cleanup is claimed. Persistent
HA notifications report cleanup failures; keep HA online and inspect any warning.

## Verification

Current v0.5.40 verification: 212 Python tests discovered (210 passed, two
POSIX-only Windows skips); Node smoke/JS syntax passed; real Chrome DOM/CSS
matrix passed at 360/800/1450 px, including all 14 rows and input focus. Installed
HA minute schema and 77 selectors/18 services validated without action calls.
HA config check passed. Actual Brave UI visibly matched the reference with both
state badges, live battery reading and 0 · Now. Independent raw settings matched
before/after controller-only deployment and installed source hashes matched.
Backup: `/config/.saj-h2-backups/verification-20261226T182512Z`.

The following initial v0.5.35 offline evidence is retained for chronology:

- 199 Python tests: 197 passed, two POSIX-only installer cases skipped on Windows.
- Twelve fake-inverter combinations cover charge/discharge, 5/10/60 minutes,
  starting in Self-consumption/TOU, and exact restoration of disabled raw words.
- Additional tests cover Stop/restart, uncertain acknowledgement reconciliation,
  no retry, external edits, disk failure, corrupt journals, SOC, profile, clock,
  fault, export permission and capacity checks.
- Node tests cover real action payloads, cancellation, busy state, Stop and the
  automatic mode-button refresh. Chrome DOM/CSS matrix passed at 360 and 1450 px.
- HA configuration validation passed before the controller-only installation;
  existing monitor, entity IDs, storage and Recorder were preserved.

Live field evidence is recorded below after each observed result. A scheduled
row or a running timer alone is not evidence of actual battery power.

### 26 December 2026, Australia/Adelaide — completed five-minute discharge

The first UI attempt timed out during a profile read before any action journal
or command; an independent complete inverter read confirmed no settings changed.
A subsequent explicit UI action was journaled at 23:04:56 and fully verified at
23:05:28, scheduling maximum discharge **23:10–23:15** in spare discharge slot 2,
Saturday/raw 100. The actual page automatically showed 2/7 discharge periods and
the **Quick action** row without pressing Refresh. Original Friday slot 1 remained.
Actual battery power rose from approximately 0.6 kW serving the house to
**9.49–9.60 kW discharge**, with approximately **8.54–8.65 kW grid export** in
the sampled settled period. SOC fell from 88% to 86%; sampled fault words were
zero and the protection words remained `[15,10,100]`.

Automatic cleanup began after the 23:15 deadline. By the 23:15:52 sample, mode 0,
charge mask 0 and original discharge mask 1 were restored; battery power was
619 W and grid export zero. An independent complete double-read compared equal
to the exact pre-test raw baseline, including every disabled word. The actual
page removed the Quick action row automatically and showed the original 1/7
Friday period without Refresh. Installed HA validation found 18 services and
77 valid selectors. Stop during a live run was not manually pressed: the owner
explicitly asked to observe automatic restoration instead.

The supplementary 23:13:06 read reported battery 9,545 W, 420.8 V, 22.68 A,
29°C and 87% SOC, with BMS discharge allowance 30.0 A. Inverter AC registers
`0x4049/0x404A` reported 9,361 W / 9,909 VA; grid PF `0x4037` was 0.947.
This supports an apparent-power ceiling with significant reactive power as the
likely reason for less than 10 kW real power; it does not establish the exact
firmware/grid-policy cause. The [manufacturer's AU datasheet](https://au.saj-electric.com/hubfs/Australia/product%E2%80%94residential/H2/H2-(5-10K)-S3_datasheet_en_AU-new.pdf)
lists the H2-10K-S3-A at 9,999 W / 9,999 VA. No power-factor, country/grid,
BMS or export limits were changed. The observation stream's `house_w` field
was mis-indexed and is excluded; the separate correct `0x40A0` read was 925 W.

### v0.5.36/v0.5.37 — overnight/capacity and clock improvements

The owner requested handling full slots and an actual overnight discharge test.
The implemented engine can temporarily borrow occupied slots and restore the
full baseline. A delay exceeding 30 minutes is journaled as `waiting` with no
inverter changes; usual controls remain available. It re-reads and saves the
then-current baseline near the start, preserving edits made during the wait.
Missed starts cancel without commands. An already armed action is restored after
restart instead of resumed. The measured inverter-clock offset is retained for
activation/cleanup deadlines, preventing the approximately 20-second clock lag
from cutting the hardware window short.

204 Python tests passed discovery: 202 passed, two POSIX-only Windows skips.
The new tests fill all 7+7 fake-inverter slots, borrow two across Saturday/Sunday,
and verify exact restoration. They also cover hours/day-boundary splitting,
delayed starts, restart/cancel, fresh baselines and clock-offset compensation.
Node and the actual Chrome 360/1450 px matrix passed before the final Now UI
polish. The latest Now behavior passes Node/syntax tests; its final real-browser
check remains pending approval quota. Overnight electrical execution and
occupied-slot recovery have **not** yet been tested live.

A separate one-minute discharge appeared on the actual page at 23:36:57 for
23:38–23:39 (delay 0, duration 1, measured clock offset 21.54 s). Its persistent
journal subsequently reported completed/original settings restored. It was not
used as evidence for the full-slot or overnight cases.

### Pending full-capacity overnight field procedure

No new full-capacity test schedules were written and no overnight action was
started before the approval limit. Locally prepared owner-authorized payloads
fill charge slots 1–7 with Monday 08:00–09:05 five-minute windows ten minutes
apart, and discharge slots 2–7 with Monday 10:00–10:55 similarly spaced windows,
while preserving original Friday discharge slot 1. Keep mode 0 during setup.
These test periods do not execute on the Saturday/Sunday test night.

After verifying both masks 127 and showing the actual 7/7 + 7/7 page, use the
VPP UI for a five-minute discharge crossing midnight. Verify the two temporary
rows and their weekday masks, actual battery behavior on both sides of midnight,
the disclosed pause, automatic removal and exact restoration of all fourteen
test rows. Then restore the owner's original raw words and masks: first plan/
apply all original raw rows while mode remains 0, then disable charge and all
discharge rows except original Friday slot 1. Verify exact full baseline equality.
Do not call this field procedure complete from offline tests or prepared YAML.
