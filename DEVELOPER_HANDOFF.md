# Developer handover — SAJ H2 Control Enhanced

**Canonical current guide; v0.5.29 addendum added 2026-12-25, Australia/Adelaide.** Read this before changing any code, dashboard, or Modbus control. **Original handover baseline: 0.5.24; see the v0.5.29 addendum below.** The project was previously design-only, but now has a deployed Home Assistant control integration with working mode controls, schedule editing code, new fallback control, and read-only energy graphics/table within the TOU dashboard. **Not every writable feature has been proven on the owner's actual inverter.**

**Repository:** https://github.com/userdc-dev/saj-h2-control-enhanced  
**Older full development diary:** [docs/DEVELOPER_HANDOFF_HISTORY_THROUGH_V040.md](docs/DEVELOPER_HANDOFF_HISTORY_THROUGH_V040.md) (57 KB historical archive; early claims of “planning-only” are OBSOLETE)  
**Paired app evidence:** [docs/SAJ_APP_TOU_OBSERVATIONS.md](docs/SAJ_APP_TOU_OBSERVATIONS.md)  
**Bundled read-only monitor:** `bundled_components/saj_h2_safe` **inside this repository**. Preserve already installed `saj_h2_safe` and the owner's existing SAJ Energy dashboard; do not require another repository.  
**Current v0.5.24 CI evidence:** https://github.com/userdc-dev/saj-h2-control-enhanced/actions/runs/41410075672 — successful syntax, mock-browser frontend smoke, HA accounting, simulated Modbus policy, installer and package checks. Offline only; no live HA browser/inverter certification. — passed full Python/JS syntax, simulated Modbus safety, packaging, installer syntax and fake-archive install/update tests. This is **offline evidence, not live hardware certification**.

> The owner wants this file to be detailed enough that a human developer or future assistant with **only this repo and these notes** understands the purpose, chronology, code, register mapping, tests, successful live observations, unresolved issues, installation, safety constraints, and next actions. Do not delete or hollow out this handover. Keep it current whenever changing actual features.
>
> **Brand spelling preference:** call the SAJ mobile application **elekeeper** (lowercase) in all new messages and UI. Older archive entries may use the old capitalization.

## 2026-12-27 — current deployment: v0.5.47 forecast visibility repair

**Additional18:56 read-only diagnosis:** [control-path check](docs/CURTAILMENT_CONTROL_PATH_CHECK_2026-12-27.md)
directly verified0x3630..31=[1,1], **0x3635=1 (reverse-flow master already enabled)**,
0x4030=1,MeterAonline1,export[0,0,1],requested/effective mode0/0,healthy.
MeterA's own−1392W equals the system-grid reading; actual export persists.
No missing documented master enable or meter-off fix was found. No inverter
writes/deployment/restart. Other public projects supply the same map or claims
without a verified S3-A activation path. SAJ eManager upgrade table omits S3-A;
do not apply T2 firmware versions or claim an upgrade diagnosis. Exact cause
still unresolved; technical enquiry updated, **not sent**. No trial active.

**COMPLETE,18:40 Adelaide; supersedes all ACTIVE test notes below:** read-only
session10336 exited0 at18:38:52,76samples/three manual changes/no read errors.
No inverter writes or restoration. Owner requested **leave manual settings active**.
Final positive~495W interval remained above1.889kW export. Config changes prevent
claiming a single20min steady combination. Owner subsequently changed target to0;
18:39:53–56double read **export[0,0,1], mode0, output1100, masks0**, healthy,
SOC100%,PV~2.73kW/house~0.90kW/export~1.85kW. Both old watchdog PIDs absent.
Ten installed hashes unchanged; learning51h/historical71/issued44/scored42 intact.
Native timed-export schedule disappears with **one day as well as all days**
(owner confirmed); not simply an all-days defect or established firmware cause.
No mapping for that table/enable; no blind writes. Curtailment remains unresolved.
Read [final report](docs/MANUAL_CURTAILMENT_COMBINATION_TEST_2026-12-27.md) and
[raw evidence overview](docs/evidence/manual-combination-2026-12-27/overview.json).
No test worker/watchdog remains active. No Max charge action ran.

**Latest owner observations, 18:37 Adelaide (supersedes initial configuration below):**
manual recorder now shows mode0/Self-consumption, output1100/110%, export[50,0,1]
(about495W target). Owner edits observed at18:28:05 (export to50), about18:30
(output to1100),18:32:17 (mode to0). Site export still~2kW with full idle battery
and real surplus. Owner additionally reports **Time of Use Export Limitations**
switch AND newly added schedule disappear after Save/reopen; they selected
**all days**, no error shown. Times/power/Save feedback wording unknown.
This is owner-reported persistence/readback failure, not proof of unsupported
firmware. That schedule's register mapping is not identified; existing0x3660
is battery-export permission and must not be reused for this feature. A
one-day-vs-all-days native-app comparison has been requested; result pending.
User screenshot confirms app range−1000..9900W; negative semantics unverified.
Both retired watchdog PIDs2036318/2045725 confirmed absent by host/proc read.

**ACTIVE read-only manual-combination observation, 18:18 Adelaide:** owner
deliberately changed output to10% and combined it with export limiting, then
confirmed **Soft/Hard generation limit** and explicitly **leave the manual
combination active afterward**. Do not restore the old defaults. The previous
owner-Save observer exited on that outside change at18:11; old watchdog2045725
has been stopped and its journal markedexternal_change_preserved. Its updated
recover method now treats manual release as terminal. Current process:
`/config/.saj-h2-backups/manual-combination-20261227T074828Z`, root session
**10336**, read-only twenty minutes to about**18:38:50**. It sends no inverter
writes and records setting changes, so do not claim steady20min if user edits.
Current fields: mode1, masks[0,0], output100(10%), export[65435,0,1], fallback1.
Unsigned65435 is signed−101 (~−1000W on earlier scale); owner negative-intent
clarification is pending. Do not assume it means import or identifies the lower
selector. User reduced house load, establishing PV3.7kW versus house1.2kW and
export2.5kW; startPV3613W/export2572W/SOC100%, no faults. Read
[the current manual-combination report](docs/MANUAL_CURTAILMENT_COMBINATION_TEST_2026-12-27.md)
and actual metadata before further work. Existing installed HA remainsv0.5.47.

**Earlier owner-Save follow-up, 18:02 Adelaide (superseded):** the first intended twenty-minute
worker lost network at17:50 and exited. Its independent watchdog restored1100
at17:51:27 and verified all guards unchanged. Owner then explicitly reported
saving **30.3% at17:52**, reactivating raw303 after that restoration. A fresh
observer has adopted that existing owner setting **without an activation write**:
`/config/.saj-h2-backups/adopted-output-20261227T073209Z`.
Host watchdog PID**2045725**, root session**88446**, exact restoration deadline
**18:13 Adelaide** (21 minutes from the reported minute, guaranteeing at least
20 minutes after its latest possible second). Do not end/deploy/restart while
active. This observer permits only restore1100, no activation; same original
TOU/profile/protection baseline matched, exportOff. Independent17:56 read and
18:02 adoption both confirmed raw303 and healthy generation above the target.
There is a telemetry gap before adoption: do not claim continuous full20-minute
recording from the app Save. Read [the current long-window report](docs/LONG_CURTAILMENT_DELAY_TEST_2026-12-27.md)
and actual journal before proceeding. Earlier no-active-test statements below
describe preceding completed tests. No battery Max charge test ran.

**Latest investigation, 17:40 Adelaide:** owner specifically requested testing
Stanus74's curtailment implementation. The actual pinned upstream export handler
was executed in isolated supervised trials; it writes only FC06 0x365A and does
not enable 0x365C or supply an apply/Hard selector command. Adding the missing
enable and idle TOU mode still failed during a complete six-minute window
(mean export 3.764 kW against zero). Separate 0x3650 single-word FC16 comparisons
also did not demonstrate limiting. Owner directly paired raw 303 with elekeeper
**30.3% grid-port output power**, then confirmed pressing that field's Save.
The native Save observation ended early on communication timeout; do not claim
a continuous full five-minute native Save test. A final six-minute FC16 window
completed without communication failure: reported AC 5.222–5.567 kW against a
nominal 3 kW setting, with late site export about 4.7–4.8 kW. The test harness
now reconnects before one FC03 retry to discard a late transaction response;
writes remain one-shot. This is isolated test code, not a deployed HA change.
**All four new workers/watchdogs finished, exact original settings restored and
independently double-checked at 17:40.** No test is active. Current export Off,
output raw 1100 (110%), mode 0, zero enabled masks, normal generation, learning
51 h / 71 historical / 44 issued / 42 scored. Installed v0.5.47 hashes unchanged.
277 offline tests: 275 pass / two platform skips. Read
[source audit, live results and evidence](docs/STANUS_CURTAILMENT_INVESTIGATION_2026-12-27.md).
The prepared SAJ technical enquiry was **not sent**. Curtailment remains
unresolved and no live HA export actuator has been enabled.

**Earlier result, 15:29 Adelaide:** owner reported saving 5 kW then selecting
**Hard export limit**. The target is readback-confirmed; persistence of the lower
selector after its own Save/reopen is unconfirmed, with no identified address.
A supervised observation adopted the owner's setting without an activation
write, then restored export Off. A separate six-minute functional 0x3650 trial
(1100→303→1100) also failed to reduce solar production. **Curtailment remains
unresolved and not commissioned.** Both workers and host watchdogs finished;
independent double check verifies export [1100,0,0], ceiling 1100, unchanged
TOU/profile/protection guards and healthy generation. The lower app selector
remains the owner's choice; do not claim to have restored Soft. Read
[the current physical test report](docs/HARD_EXPORT_LIVE_TEST_2026-12-27.md).
The earlier [preparation](docs/HARD_EXPORT_TEST_PREPARATION_2026-12-27.md) is
retained with the superseding result. Installed HA remains v0.5.47, hashes
unchanged; learning remains 51 h / 71 historical hours / 44 issued / 42 scored.
257 offline tests discovered: 255 pass, two platform skips. No trial is active.
Do not repeat unchanged target tests or guess missing registers.

The owner's missing forecast learning is now fixed and verified in the live UI:
**51 h / Validated / 42 saved predictions scored / 8.97 kWh MAE**. No learning
store was cleared or restored from an older backup. Read
[the complete failure, correction and verification](docs/FORECAST_VISIBILITY_FIX_2026-12-27.md).
Weather startup DNS failures exposed two bugs: absent metadata displayed as
zero (v0.5.46), then HA suppressing all forecast discovery/learning attributes
because weather made the entity unavailable (fixed in v0.5.47). The combined
metadata entity remains available, numeric forecast unknown on failed weather,
with explicit weather status. Do not remove that availability override.

The routine historical scan subsequently succeeded: 71 eligible historical
hours and 30.8% retrospective improvement; live learned hours remain 51.
All 44 issued forecast records, live hourly factors and layout key match the
preinstall backup exactly. 231 Python tests: 229 pass, two platform skips;
JS smoke/syntax and actual installed-HA outage serialization pass. Controller
only deployment, config check/restart, unchanged full TOU readback, original
monitor/history preserved. Backup: verification-20261227T020144Z.

v0.5.45 also installed read-only export inspection: candidate 0x365A..0x365C
double read [1100,0,0], owner elekeeper app says Off. This confirms mode 0
only; it does not verify the watt scale or active limit control. See
[export preparation](docs/SOLAR_EXPORT_PREPARATION.md). User explicitly requests
actual bounded export/curtailment tests and says active dashboard URL is allowed.
**Subsequent owner-authorized physical trials are now documented in
[the live export test report](docs/SOLAR_EXPORT_LIVE_TEST_2026-12-27.md).** Zero
(two/six minutes) and app-confirmed 3 kW (six minutes), using FC06, saved correctly
but did not reduce actual export. The fourth same-target FC16 one-word-format
comparison also failed: mean export 6.925 kW versus a saved 3 kW target.
**All four trials completed and restored [1100,0,0]**, independently double-read,
with unchanged complete TOU/protection snapshots. All host watchdogs exited;
no trial remains active. Final sample time 13:08:34 Adelaide. Owner screenshots confirm
Soft export limit and timed export limitation Off; Meter A is online. Raw 303
pairs with app 3000 W, but no working physical export actuator is commissioned.
There were 219 power observations, no sampled import/new faults, SOC 100% and
16 verified writes confined to 0x365A/0x365C. The next useful comparison is the
app's own Save/apply operation under a fresh bounded watchdog; actual phone/app
access is needed. This historical next-step note is superseded by the owner-led
Hard observation and functional ceiling test above. Do not guess registers.
Raw evidence and summaries are retained in docs/evidence/solar-export-2026-12-27.
15 new offline pilot tests pass; full suite 246 discovered / 244 pass / two
platform skips. Installed controller hashes and forecast metadata remain intact
(51 h / 71 historical hours / 44 issued records / 42 scored days).
The installed integration remains v0.5.47; test scripts are isolated under
backups and tools/commissioning, not an enabled HA control. No nighttime/paid
max-charge test authorized.
Live manual Stop and full-slot overnight tests also remain pending. Preserve
current zero enabled masks; old Friday schedules in earlier backups are obsolete.

## 2026-12-27 — v0.5.44 automation foundation (historical deployment)

**10:02 Adelaide update:** the owner explicitly added solar curtailment and
adjustable solar/whole-site export limits as future VPP requirements. These are
now recorded in SMART_ENERGY_ROADMAP.md / AUTOMATION_INTERFACE.md. No solar
curtailment, dynamic export-cap action or supporting register is commissioned.
The battery-only TOU export permission must not be mistaken for solar control.

The one-time daytime charge assessment completed read-only: SOC 100%, PV about
9.04 kW, home about 1.36 kW, configured Solar sponge import AUD 0.14146/kWh.
BMS charge-current allowance was zero. No Max charge test was started or test
cost incurred. A hypothetical 9.9 kW grid import for five minutes would cost
about AUD 0.1167 at that saved tariff; this is an estimate, not a live price or
actual spend. Full TOU settings were unchanged. See
[docs/DAYTIME_CHARGE_CHECK_2026-12-27.md](docs/DAYTIME_CHARGE_CHECK_2026-12-27.md).
The completed one-time automation `02eeda2c-b997-4f91-b72e-f95050fbe6aa` was
**deleted successfully**. Mentions of an upcoming 10:00 follow-up below are
historical; do not assume it is still scheduled or create another unasked.
Live Max charge / manual Stop and overnight capacity tests remain pending.

**New persistent owner goal:** easy future interoperability with Amber, other
VPPs, live/upcoming AEMO/other price sources, future EVs/chargers and the existing
Panasonic aircon. Coordinate solar+battery+grid and flexible loads, including
genuinely negative retail import intervals. Routine decisions should run without
interactive warnings/prompts after one-time scope/rule configuration. This request
authorizes preparation, not immediate paid/night operation. Read and preserve
[docs/SMART_ENERGY_ROADMAP.md](docs/SMART_ENERGY_ROADMAP.md) and the concrete
[docs/AUTOMATION_INTERFACE.md](docs/AUTOMATION_INTERFACE.md).

v0.5.44 is installed. `automation_interface.py` provides API v1 discovery,
canonical unique IDs, cached all-slot settings snapshots, restoration semantics,
timezone-aware planned timestamps and signed price unit conversion. Nine new
`SajAutomationSensor` entities reuse the existing coordinator/journal; no extra
polling or Modbus path. Roles: interface, action_status, action_direction,
action_start, action_end, action_duration, action_delay, restoration_status,
tou_settings. Unique ID: `<entry_id>_automation_<role>`. Existing unique IDs remain
unchanged. Actual IDs are registry-resolved so renamed entities still work.

`get_automation_interface` selects one loaded control entry and returns actual
IDs for the new sensors, existing TOU/settings, monitor bridge and forecast;
existing service identifiers/bounds/units; current action; and all seven rows in
each direction with enabled flags. It returns cached state only, explicitly
read_only true / write_sent false, and never refreshes or invokes an action.
Failed readback yields current_settings null; durable journal/action state stays
available. Untrusted journal status becomes review. Disabled rows may retain
invalid/stale raw values. Planned times are not measured physical execution.
Legacy completed journals without exact_restoration retain completed_recorded.

This is **read-only sensors plus existing command services**, not writable
number/select/time/button platforms or a new optimizer. Batch TOU plan/apply
remains the change path; do not introduce competing per-field write controllers.
Existing start/stop and setting services are already callable without browser
dialogs: the automation supplies configured authorization data. Manual dashboard
dialogs remain; fresh checks, command lock, limits and no-blind-retry behavior
remain. Hardcoded capability flags say optimizer/price dispatch/external-load
control are not installed/enabled. Do not describe these as a new working switch.

Price preparation distinguishes retail/wholesale, import cost/export revenue,
currency/unit, timezone-aware interval, issue time and current/forecast kind.
`normalize_price` only converts signed AUD/kWh, c/kWh or AUD/MWh; it does not
calculate retailer fees/taxes/demand charges or turn wholesale into retail.
No feed/adaptor is connected. Future implementation requires fresh covering data,
single-controller ownership/manual override and bounded device-specific adapters.
No EV model, charger or climate entity mapping has been selected. The official
Amber integration/price-component and AEMO pre-dispatch sources are linked in
the interface doc; do not infer specific endpoint payloads from this roadmap.

Validation: **222 Python tests discovered: 220 passed, two POSIX-only Windows
skips**; Node existing graph/control/recovery checks and JS syntax passed. Ten new
tests cover unique IDs, renamed/missing registry IDs, all 14 rows/flags/numbers,
readback failure, timestamp types/timezones, untrusted journal, legacy restoration
semantics, signed unit conversion and absence of a refresh/write path. No frontend
behavior changed except build version; v0.5.43 browser matrix remains relevant.
HA config validation and 78 selectors / 19 services passed.

Controller-only deployment backup:
`/config/.saj-h2-backups/verification-20261226T191813Z`. Independent pre/post full
raw readback matched exactly; both masks 0, mode 0, fallback 1, permission 1.
Installed hashes matched, including new module and sensor.py. Registry read
confirmed nine enabled new entities. Actual HA Tools → Actions call to the
read-only discovery service returned api_version 1, real registry IDs,
read_only true, write_sent false and the expected start/stop service map. An old
saved apply_schedules YAML was replaced by selecting discovery; **only discovery
was performed**, no schedule/action command. Inspection tab closed afterwards.
The ordinary dashboard reloaded successfully as v0.5.44. No battery, EV or aircon
action started; Safe Monitor/Recorder/learning/protection limits preserved.
No credentials, cloud automation or provider connections added. No commits/pushes.

Parent evidence: `v0544-python-tests.txt`, `live-v0544-preinstall-backup.txt`,
`live-v0544-postinstall.txt`, `live-v0544-entity-registry.txt` (actual entity IDs).
Current concrete entry ID is `01M6CT36AKQSZ2DYJWXHDDJJ8N`, but clients should use
discovery rather than hard-code this installation. Pending physical tests and
the existing daytime follow-up remain; never restore the old Friday enabled mask.

## Previous deployment — v0.5.43 reliability improvements

The owner approved draft recovery, clearer active runs, early warnings and a last
result after reviewing the proposed priorities. v0.5.43 is installed and verified.
No live battery action was started; no commits or pushes. Keep all existing
night-charge/cost constraints and the existing 10:00 Adelaide follow-up.

Draft recovery uses `window.sessionStorage` keys scoped to signed-in HA user ID
and control entry ID. This protects reloads in the same tab; closing the tab may
remove its storage. Stored schema 1 retains the original expected active-row
baseline and the edited rows, expires after seven days, validates bounded rows,
slots/times/power/day masks and strips untrusted extra fields. Invalid/oversized
data is discarded. No user identity means no persistence. Storage errors do not
crash the page and give a warning while a draft is dirty. Existing drafts remain
in memory. Successful Save and confirmed discard clear the cache. Valid native
time/power input is captured before blur; sliders and weekday edits persist too.

Recovery is always a draft, never a service call or automatic Save. If active
temporary settings own the inverter, initial recovery waits until they release
it. Changed active-row baselines from elekeeper are retained as a conflict;
the expected baseline is never silently replaced and Save is blocked until the
owner reloads/makes a new draft. The actual backend fresh-read checks remain.

`scheduleIssues` detects within/across-direction overlap on shared weekdays,
missing days, invalid whole-percent/time and overnight slots. Warnings appear
beside affected rows, and invalid drafts disable Save. Overnight splitting and
its midnight-pause behavior remain unchanged. No raw register changes were added.

`VPPDispatch.status()` exposes existing `active_utc` and `cleanup_utc`; a new
waiting job clears old values. The client ignores device deadlines for a queued
waiting job, then uses measured clock-adjusted deadlines once armed. A local
one-second timer updates only the countdown/live-reading nodes; it cannot run
commands, steal input focus or claim restoration before server confirmation.
Timer cleanup occurs on disconnect. Battery stale/unavailable status is refreshed
even without another monitor callback. Waiting/failed restores remain explicit.
The small Last action details show direction, planned date/time, recorded result
and exact-restoration/preserved-foreign-change flags where available. Older
completed journals retain their recorded message without inventing new flags.
The panel does not claim scheduled power was physically achieved.

Validation: 212 Python tests discovered (210 passed, two POSIX-only Windows skips),
Node graph/legend/control/recovery smoke and JS syntax passed. Actual Chrome DOM
matrix passed at 360/800/1450 px. Coverage includes all 14 rows, recovery across
fresh card instances, user/device scope, corrupt/blocked storage, original
baseline conflicts, no service calls, valid input before blur, warnings, focused
editor retention during countdown updates and timer cleanup. Fake-inverter test
checks that delayed jobs do not inherit previous effective timestamps.

Backup `/config/.saj-h2-backups/verification-20261226T190538Z`; no active action
before deployment. Controller-only update, HA config validation and restart;
installed source hashes (including dispatch/accounting) matched, and full raw
inverter settings matched before/after. Both enabled masks remain 0, mode 0,
fallback 1, export permission 1. Safe Monitor, Recorder, learning and protection
limits were preserved. Parent evidence: `live-v0543-preinstall-backup.txt`,
`live-v0543-postinstall.txt`, `v0543-python-tests.txt`, `v0543-browser-result.txt`.

Actual Brave verification: v0.5.43 loaded. A local charge example Monday
08:00–08:30 / 50% survived a full browser reload and displayed Recovered unsaved
edits / Save still required. Adding a same-time discharge showed warnings on
both rows and disabled Save. No Save/action service was invoked. These two test
drafts were then cleared using confirmed Reload from inverter; the page returned
to 0/7 + 0/7 with no unsaved/recovered notice. Last action displayed the recorded
26 December 23:38–23:39 discharge and original-restoration message. Countdown
was tested synthetically rather than by starting a paid/night battery action.

Outstanding physical tests remain daytime Max charge, manual Stop during a
running action, and full-capacity overnight operation. Do not mark them complete
from this UI/synthetic verification. Do not restore the obsolete Friday enabled
mask from older backups. The current baseline has no enabled schedules.

## Previous deployment — v0.5.42 history defaults

Historic Data now initializes `_historyVisible` with solar/home/soc true and
battery/grid false. Both power legends remain interactive; no filtering or
history-fetch behavior changed. The owner explicitly requested these defaults.
Node graph/zoom/SOC/all-five-toggle smoke and JS syntax passed, as did all seven
managed-dashboard migration tests and HA config validation. The installed real
Energy page showed v0.5.42 with both traces hidden; clicking Battery restored its
trace, clicking Grid restored its trace, and both were unticked again after this
check. Do not claim the entire Python suite was rerun for this one-line default.

Backup: `/config/.saj-h2-backups/verification-20261226T185329Z`; parent evidence
`live-v0542-preinstall-backup.txt`, `live-v0542-postinstall.txt`. Installed source
hashes and full unchanged raw inverter configuration verified. Both masks remain
0. No schedule/action command was invoked, and no charge/discharge test was run.
Previous night-charge/cost constraints and outstanding physical tests still apply.
No commits or pushes. The v0.5.41 cycle layout remains installed as described below.

## Previous deployment — v0.5.41 compact cycle editors

v0.5.41 is installed and visually verified in the owner's Brave Control page.
It follows the latest screenshot: one cycle title, inline weekday/power summary
on wide screens, start/end row, grouped grid target/exact-percent/watts row,
slider, aligned weekday buttons, Remove at the bottom. Start/End labels no longer
promise a browser-specific 24-hour rendering; time values remain native, validated
whole-minute HH:MM. Discharging correctly says **Grid export target**, even though
the reference mockup reused the import label. The unchanged saved readback line
is omitted; editing any saved row shows its actual baseline time/%/days. Sunday
execution remains explicitly unverified; Saturday-only rows have no redundant
warning. Overnight splitting and all confirmed-save/ownership guards remain.

Validation: Node smoke/syntax, all seven generated-dashboard migration tests,
and actual Chrome DOM/CSS matrix at 360/800/1450 px passed. Matrix exercises 7+7
rows, expansion, grouped inputs, weekdays, baseline comparison, drafts, navigation,
cancelled actions and no overflow. The previous v0.5.40 full Python result remains
212 discovered / 210 passed / two skips; no backend behavior changed in v0.5.41.
HA config check, 77 service selectors/18 services and installed hashes passed.

Backup: `/config/.saj-h2-backups/verification-20261226T184623Z`. Before this update,
the inverter had **0 charge and 0 discharge enabled**, mode 0, fallback 1 and
export permission 1. The owner had disabled the former Friday row since v0.5.40;
**do not reinstate that old enabled mask from an earlier baseline**. Full raw
configuration matched exactly before/after deployment. No battery action or
schedule-write service was invoked for this UI work. Safe Monitor, historical
storage and protection settings were preserved. No commits/pushes.

During live verification, the owner had two local example drafts (charge slot 1
and discharge slot 1, Monday 08:00–08:30 at 50%). The fresh v0.5.41 page visibly
retained these same two draft values and showed the new compact layout. They
were **left unsaved**, with the Unsaved changes marker; do not treat them as
inverter readback, save them, or discard them without the owner's intent.

Parent workspace evidence: `live-v0541-preinstall-backup.txt`,
`live-v0541-postinstall.txt`, `v0541-browser-result.txt`. The previously scheduled
daytime charge check and pending physical full-capacity/overnight test remain
unchanged; **no night-time or paid grid-charge test**.

## Previous deployment — v0.5.40 installed and verified

This section supersedes the historical stop points below. The approval-review
quota reset; v0.5.39 was installed and its **0 · Now** default verified, followed
by v0.5.40. No commits or pushes were made. No charge/discharge action was started
during the v0.5.40 audit/UI update. Keep the owner's cost constraint: **no Max
charge at night and no paid grid-charge test**. The existing one-time local
follow-up remains scheduled for 10:00 Adelaide on 27 December; do not duplicate it.

The owner's two supplied images are layout references. The final reference adds
current **Operating** and **Outside TOU** badges beside **Connected to inverter**.
v0.5.40 implements that row, one compact quick-action/mode panel, responsive
number/unit timing, live battery watts/SOC, and expandable charge/discharge lists
below. Normal guidance moved into **About these controls**; warnings and live
confirmations remain. Save/discard controls appear when a draft or result needs
them. Existing Energy, cost/forecast pages and graph interactions are retained.

Additional audit fixes:

- `energy_finance.py` now respects `monitor.last_update_success`. Failed HA polls
  retain old data; that old reading must not accrue new energy/cost. Failed polls
  clear interval anchors, so recovery does not bridge missing coverage. Daily
  supply charges remain independent. Existing historical ledger is not rewritten.
- The actual successful callback timestamp feeds `cost_estimate.live_battery`.
  The card accepts only a fresh successful reading (90 seconds); failure/staleness
  displays unavailable. Successful unchanged power samples stay fresh. Tariff
  edits do not fake a fresh sample. Only the live-reading node updates, preserving
  focus and unsaved schedule drafts. No extra Modbus polling was introduced.
- Service minute parsing rejects fractional numbers/strings and booleans instead
  of silently truncating them. Actual installed HA schema validation passed using
  HA's probatio/voluptuous implementation, with no service invocation or Modbus.
- If Stop detects a supported foreign config, it journals that fact, verifies
  only the known mode 1→0 transition, and retains all foreign words/fallback/
  permission. It ends `stopped_with_changes`, reports `exact_restoration=False`
  and `external_changes_preserved=True`, with a visible warning. The original
  baseline stays in the journal. Recovery cannot subsequently restore over it.
  Lost acknowledgements remain review; unsupported modes/profile still send no
  command. Normal Stop/expiry still requires exact baseline restoration.
- A one-minute run entirely inside 23:59–00:00 is rejected with a clear reason
  before any write. General overnight runs still disclose their one-minute pause.

Validation: **212 Python tests discovered: 210 passed, two Windows/POSIX skips**;
Node smoke and JS syntax passed. Chrome actual DOM/CSS matrix passed at **360,
800 and 1450 px**, including 7+7 mixed-day rows, draft retention, focused-input
live updates, action/cancellation payloads and no horizontal overflow. These are
synthetic inverter tests, not new electrical commissioning. HA config check and
77 service selectors/18 services passed. The real Brave Control page visibly
showed both top badges, **0 · Now**, the compact panel, a live ~453 W discharge
reading/80% SOC and the exact original single Friday 20:15–20:20 schedule.

Preinstall backup: `/config/.saj-h2-backups/verification-20261226T182512Z`.
The action journal was completed before installation. Controller files alone
were updated, then HA validated/restarted. Independent postinstall full Modbus
readback matched the preinstall raw words, masks, mode, fallback and permission.
Installed hashes matched local source. Existing Safe Monitor, Recorder, protection
limits, historical ledger and learning storage were preserved. Parent workspace
logs: `live-v0540-preinstall-backup.txt`, `live-v0540-postinstall.txt`,
`live-v0540-service-schema.txt`, `v0540-python-tests.txt`, `v0540-browser-result.txt`.

**Outstanding physical tests:** Max charge (daytime/cost constraint), and a live
overnight temporary run with all 7+7 slots occupied. The prior real five-minute
discharge and automatic exact restoration remain valid evidence. No prepared
overnight fill or midnight action payload was submitted. Sunday-only physical
execution and a firmware-supported fixed battery-watt mode remain unverified.

## Historical stop point — v0.5.37 installed, v0.5.38 prepared

The quota blockage and pending UI deployment below were resolved by the current
v0.5.39/v0.5.40 updates above. The overnight physical test is still pending.

Read [current live evidence and pending procedure](docs/VPP_LIVE_ACTIONS.md)
before any further inverter action. **Do not test Max charge at night**: the
owner cancelled that test due to electricity cost. A one-time local thread
follow-up is scheduled for 10:00 Adelaide on 27 December to check solar/charge
settings and cost. Do not initiate paid grid charging as part of that check.

The real 23:10–23:15 maximum discharge and automatic restore PASSED: approximately
9.5 kW battery, 8.6 kW export, then normal house supply and zero export. Independent
full raw readback matched the exact original baseline. Actual page row appeared
and disappeared automatically. Mode controls also worked without manual Refresh.
A later one-minute action's journal also reached completed/restored.

Installed v0.5.37 has full-slot borrowing, two-window overnight splitting,
integer Minutes/Hours, delayed-start persistence and inverter-clock compensation.
These new overnight/full-capacity paths passed fake-inverter tests, **not a live
overnight test**. All original inverter settings were restored before preparing
that test. No new 7+7 capacity-test schedules or midnight action were submitted.

Local v0.5.38 additionally has Start in **Now / Minutes / Hours**, with Now
disabling/ignoring the integer; Run for **Minutes / Hours** only; server-backed
timing display for an active job; disabled schedule form fields during ownership;
and correct actual slot numbers in expanded headings. User superseded the earlier
Days/Seconds ideas. Bounds are 24 hours; overnight runs disclose a one-minute
23:59–00:00 pause. Preserve this final preference.

**Blocking issue:** automatic approval review rejected the headless Chrome
verification command because the usage quota was exhausted until **03:16 Adelaide,
27 December**. The subsequent UI deployment and live overnight/capacity test were
paused. This was a review failure, not an unsafe-action determination; do not
bypass it with another execution path. Workspace edits/tests continued normally.
Final v0.5.38 Python (204 discovered, 202 passed, two skips), Node and syntax checks
passed. Its final Now/browser-layout check and deployment remain pending. Earlier
Chrome matrix at 360/1450 passed before the final polish. No commits/pushes made.

The workspace parent contains the verified backups/readback logs, deployment helper,
`prepare_overnight_full_slots.py`, the owner's exact `overnight-owner-baseline.json`,
and plan/apply payloads for fill, original-raw restoration and final masks. None of
those prepared overnight payloads was executed. Never assume the old proposed
23:58 time was actually scheduled; re-check time and owner state before continuing.

## 2026-12-26 — v0.5.35 live VPP actions, explicit owner scope change

The owner explicitly requested live timed charge/discharge from VPP quick actions,
automatic TOU list updates, Start in/Run for selectors, Stop and removal of preview,
status-check and rehearsal jargon. The historical rehearsal-only sections below
describe older releases; they do not describe the current visible VPP feature.
See [live actions and verification](docs/VPP_LIVE_ACTIONS.md).

`vpp_dispatch.py` is a separate persistent live-action engine. It uses the existing
commissioned TOU words and mode 0/1 only, with actual profile checks, SOC, clock,
fault, overlap and free-slot checks. Full original raw schedules/mode are persisted
before writes; each single attempt is journaled and verified. Completion/Stop
restores the exact original raw words and mode. Restart cancels and restores an
interrupted action instead of resuming it. Unknown external edits and untrusted
journals block restoration; uncertain writes are never blindly retried. Existing
mode/schedule/fallback/permission writes share the lock and are refused while the
temporary action owns the baseline. No SOC/BMS/grid limits are changed.

The inverter's timed window ends locally, but HA must be online to remove weekly
recurrence. This limitation is shown in the page and confirmation. There is still
no verified hardware one-shot/offline cleanup guarantee. The old read-only
rehearsal engine and journal remain isolated and hidden, not repurposed as live.

v0.5.34 fixed the mode Refresh dependency with awaited `async_refresh()` inside
the shared lock; the frontend reads before confirming and avoids a write for an
already-selected mode. Actual mode round trip verified 3.2/2.8 seconds with exact
schedules preserved. Full schedule rows now have compact expandable summaries.

v0.5.35 offline validation: 199 Python tests (197 passed, two Windows skips), Node
smoke/syntax and Chrome 360/1450 px matrix passed. Controller-only update was
backed up and HA configuration validated before restart. A real UI action has
scheduled Saturday maximum discharge 23:10–23:15 in spare slot 2; its row appeared
automatically below. Add electrical and exact cleanup evidence after observation.

## 2026-12-26 — v0.5.33 power semantics and response speed follow-up

The owner expects a battery-only 5 kW command, distinct from combined grid
export. The actual TOU pricing test tracks approximately 4,950 W grid export
while battery contribution varies with PV/load. SAJ configuration guide p42–43
explicitly distinguishes pricing TOU from BMS TOU; the latter is NOT commissioned
on this device. The owner checked the app and reported Self-consumption, TOU,
Backup and Off-grid, with no confirmed BMS TOU option under Advanced. Never map
Backup/Off-grid or an undocumented numeric mode to a battery-only command.

Local v0.5.33 changes (deploy status/electrical results: see linked report):
grid import/export target labels; first mode/permission readback immediately
after ACK; only subsequent read-only checks wait two seconds; measured mode
command ACK and overall settings-verification durations. One FC06 attempt and
full readback remain; no five-minute reversal cooldown was present in this code.
Multi-register schedule pacing remains. New export permission also validates
live identity `(91,9900,0)` at 0x8F00 and main/control `(5042,2018)` at 0x8F17,
rejecting other profiles even when caller strings claim the known model.
188 Python tests discovered / 186 passed / 2 POSIX skips, plus frontend checks.

The owner explicitly asks for improvements and faster charge/discharge, ideally
instant, without a five-minute break. Do NOT claim instant physical response
from a register ACK or remove firmware/BMS protections. The six-minute scheduled
windows are adjacent, not separated by a five-minute gap. Sampled discharge
response appeared within roughly a minute, including telemetry delay. Documented
BMS limit words read `[300,0]` at 18:24 (30 A discharge, 0 A charge under the cited
protocol); charge operation needs positive allowance before meaningful testing.
See [control/response evidence](docs/TOU_BATTERY_EXPORT.md).

## 2026-12-26 — v0.5.32 TOU export permission follow-up

The earlier unknown `0x3660=0` was subsequently mapped using the primary SAJ
protocol Chinese description: permission for battery export to grid in TOU.
Added an explicit guarded control, deployed only the controller, validated HA
configuration/services, and verified 0→1 via the actual dashboard at 17:22.
This does not establish electrical cycling by itself. The owner reports about
five minutes of app delay: use six-minute live test windows and wait at least
five minutes before judging a change. See [new control evidence](docs/TOU_BATTERY_EXPORT.md).

## 2026-12-26 — Full-capacity TOU verification on v0.5.31

The owner explicitly requested all seven charge and seven discharge test periods
with multiple selected weekdays. The existing HA services/command lock verified
44 changed schedule words, both masks 127 and activation of TOU. The actual
dashboard then saved multi-day edits at full capacity, with verified TOU
pause/restore, and the original test day masks were restored before execution.
All fourteen two-minute windows were observed, followed by a six-minute raw-100
discharge and six-minute raw-50 charge control in slot 7. No day selection or
full-capacity save/readback fault was reproduced. PV fell in every discharge
window and rose in every following charge window, consistent with grid-power
TOU behavior; **the battery stayed at 100% SOC and actual battery energy cycling
was not demonstrated**. Do not call this a successful battery-cycle commissioning
or proof of operation on other calendar weekdays.

Original enabled schedules, mode 0 and fallback 1 were restored through fresh
guarded HA actions and independently double-read; disabled words retain test
contents, so this was not an exact raw-byte restoration of inactive slots. All
temporary monitors ended. No new control register, protection/limit write or
runtime deployment was introduced. Supplemental clock/status/limit reads were
FC03 only; the meaning of raw `0x3660=0` was not independently paired with
elekeeper and is not permission to change it.

New regression coverage executes all 127 non-empty weekday masks in both
directions and full 7+7 add/edit/remove/no-op transactions. Windows discovered
175 tests: 173 passed, two POSIX installer cases skipped. Actual Chrome 360/1450 px
full-capacity editor checks passed against both the working copy and the exact
installed frontend. The installed backend matches the tested source after line
ending normalization. See [full evidence and limitations](docs/TOU_MAX_SCHEDULE_TEST_2026-12-26.md).

## v0.5.30 — Optional standalone SAJ Energy dashboard retirement

Owner requested removal of the old SAJ Energy panel (`saj-safe-monitor/monitor`) while keeping the unified SAJ TOU Control panel as the only SAJ dashboard. The separately installed monitor has grid totals and forecast state that must not be replaced by the older bundled code. The opt-in installer flag `--retire-legacy-dashboard` requires HA stopped and `SAJ_HA_STOPPED=1`. The migration backs up affected files, matches the known older monitor frontend creation function and the exact generated legacy dashboard layout, then disables only that function and removes only the legacy route record. It never removes resources or edits monitor sensors, forecast storage, Recorder, TOU layouts or inverter settings. Unknown/customized code or layout is refused. The old layout file is retained for recovery. Normal installation remains unchanged. See installation guide for offline migration and backup recovery; hardware installation must be verified by the owner.

## v0.5.29 — Preserved dashboard design and release preparation (2026-12-25)

The user-approved design checkpoint is `1cb4baa84a90a317c473133f73acac17cff1bd32` on `checkpoint/2026-12-25-v0.5.29`. The release keeps the live energy diagram, forecast layout and power-history design, all five series legend switches, zoom/pan/inspect interactions and separate SOC percent axis. Versioned frontend registration, exact previous-layout migration and async interval wrappers were corrected for release. The existing read-only monitor, entity IDs, Recorder history and existing guarded inverter write paths remain unchanged. VPP is rehearsal-only.

Field observation on the owner's installation: a manually scheduled evening discharge started and returned to outside-window self-consumption after expiry. This one test does not confirm the cause of the observed power ceiling, the SAPN export envelope, or automatic VPP dispatch safety. No new register addresses, export-limit changes or automatic device writes were introduced. Offline regression tests cover the chart legend/SOC behavior and the versioned migration and scheduler wiring; hardware validation remains installation-specific.

## v0.5.24 — Durable VPP no-write watchdog rehearsal & crash recovery (2026-11-02)

**Request:** Build the recovery/safety supervisor for future wholesale VPP one-tap charge/discharge while preserving the existing inverter controls. Hardware write tests were not authorized in this release, and the inverter's 7+7 schedule periods recur WEEKLY (not one-shot). A software timer cannot guarantee clearing a recurring schedule while the inverter or HA is unreachable; **NO timed hardware writes are enabled**.

**New isolated module:** `custom_components/saj_h2_control_enhanced/vpp_safety_supervisor.py`. `LIVE_INVERTER_WRITES_ENABLED=False` is hard-coded, not configurable. `VPPSafetySupervisor` uses HA `Store` keyed by config-entry ID; save-before-transition journal persists **all** 23 charge and 21 discharge Modbus words, mode/fallback, canonical SHA256, proposed UTC times, dry-run direction, raw percent, an audit trail and explicit `write_sent=False`. API `status()` strips the raw schedule and always reports `can_dispatch=False`. Validates journal schema, per-entry ID, exact full bytes, no-write flags and deadlines on load, quarantining corrupted/unknown data in `review_required` without overwriting evidence. An in-flight dry run on restart becomes `rehearsal_interrupted`, never resumed; no automatic rollback.
- `begin_rehearsal()`: rejects failed preflight, missing current full double-read, unsupported lengths and old/proposed time windows; only commits after Home Assistant's Store confirms save. `tick()`: advance scheduled→running→completed only on exact unchanged readback at end; missing/mismatched readback becomes review required. `cancel()`: cancels *simulation* only, not inverter. `verify_baseline()`: compares fresh double-read full 7+7 raw registers and mode/fallback; an interrupted/review state can be acknowledged only after exact full baseline verified, without any write.
- `__init__.py`: `_fresh_vpp_preflight()` shared by existing preview and new service, under shared `pilot_lock`, fresh `read_full(client)` twice + safe 90-second SOC freshness requirement. Native service endpoints `vpp_rehearsal_status`, `start_vpp_safety_rehearsal`, `cancel_vpp_safety_rehearsal`, `verify_vpp_safety_baseline`, `acknowledge_vpp_safety_warning` all `SupportsResponse.ONLY` and **no write calls**. `async_setup_entry` attaches supervisor to coordinator, loads journal and posts persistent HA notification for interrupted/unknown state; `async_track_time_interval` ticks 20 seconds and on expiry reads full device under shared command lock, then decides verified/unverified WITHOUT restoring or editing any register.
- `frontend/saj-tou-dynamic-card.js`: collapsible **Safety supervisor** panel inside **Control → VPP quick actions**, with Check status, Run dry-run rehearsal (post-green preflight + explicit simulation-only confirmation), Cancel rehearsal, Verify saved schedules and conditional Acknowledge review. Status journal/audit visible without exposing stored raw data. Existing VPP previews and live Return-to-Self-consumption mode action remain unchanged. Energy tab remains read-only.
- `tests/test_vpp_safety_supervisor.py` exercises journals, disk I/O error, 7+7 raw checksum, lifecycle, restart recovery, unavailable inverter, external changes, time validation, cancellation and forbidden live writes. `tests/test_frontend_smoke.cjs` tests service-call routing and no mode/write calls from rehearsal. `.github/workflows/safety-tests.yml` runs both. New service definitions in `services.yaml`. **GitHub CI tests are not hardware commissioning.**

**Next (NOT authorized for automatic use):** staged supervised **low-power** five-minute on-inverter test only with user’s explicit approval, verified one-shot / power-off semantics, supply/export caps, SOC/BMS current/temperature monitoring, manufacturer recovery procedure and hardware-based protection against weekly recurrence. No positive claim that a timer can guarantee recovery during inverter or HA outage. See `docs/VPP_QUICK_ACTIONS.md`.

## v0.5.23 — Separate Energy (read-only) and Control tabs (2026-11-02)

**Owner feedback:** The combined **Energy & controls** page became cluttered and risked accidental interaction with live controls. Requested an additional **Control** tab between **Energy** and **Costs & savings**, preserving **Solar forecast** and strictly separating monitoring from inverter commands.

**Current navigation (single existing `custom:saj-tou-dynamic-card`, no YAML/dashboard migration):** `Energy` (initial `_page="energy"`), `Control`, `Costs & savings`, `Solar forecast`. **Energy** renders readback/refresh (reads only), `_energyOverview()` with Live Energy, Today-so-far table, Historic Data, and read-only `_costOverview()`; returns immediately before any VPP, mode or TOU write controls are constructed. **Control** renders readback status, `_vppQuickActions(group)`, operating mode, outside-TOU controls and the 7+7 schedule editor (exact original write guards, confirmation, draft and lock). Costs and Forecast remain separate pages with their original data/actions. Responsive navigation uses a 2×2 grid on narrow mobile screens. Status on Energy says **Monitoring · read-only**. No new writable backend code, Modbus registers or changes to existing safety policies.

**Important frontend lifecycle fix:** Historic Data is now exclusive to Energy, so short 10-minute Recorder refreshes and any replacement of `.liveHistory` run only while `_page==="energy"`. An energy/forecast/cost sensor update received while `_page==="control"` MUST NOT force `render()` or reset the user's focused time field / draft. `_lastEnergySignature` records the actual `combinedEnergySig` (previously assigned `energySig` on one branch), preventing avoidable re-render loops. Switching pages preserves `_drafts`, `_schedulePlan`, active task feedback and selected entry IDs. The new four-tab navigation never calls `call_service` merely by switching pages.

**Regression:** `tests/test_frontend_smoke.cjs` runs the actual dynamic card with seven fake TOU role entities and verifies tab order/default/active state, presence of read-only data and absence of VPP/mode/schedule controls in Energy, presence of VPP/mode/TOU controls but no Energy chart on Control, unchanged draft while navigating away/back, suppression of Control rerender on solar telemetry updates, and zero extra services from tab navigation. Existing VPP and schedule write tests stay intact. Frontend resource version `/saj-h2-tou/v0523/saj-tou-dynamic-card.js` avoids a stale cached combined page. CI is offline/mock only; the actual HA app and Windows browser still require validation.

## v0.5.22 — Staged VPP quick-action preview (2026-11-02)

**User request:** Offer one-tap max battery charge/discharge for 5min, 10min and 1h, with automatic TOU mode and 7+7 schedule handling; quick self-consumption button; solar curtailment later only after rigorous research and inverter tests.

**Critical safety discovery:** Existing `schedule_transaction.execute_plan` makes **non-atomic, verified sequential Modbus writes with no automatic rollback on uncertainty**. TOU schedule slots recur weekly. A true timed five-minute "one-shot" could persist and repeat next week after HA/network restart, inverter outage, elekeeper change or partial write. Current readback supports a directly paired raw 100 discharge, **not direct evidence of raw 100 charging**. Therefore v0.5.22 adds preview functionality ONLY for timed charge/discharge; **do not claim it can start charging/discharging at max**. The existing self-consumption mode action IS live with the existing explicit confirmation, fresh readback checks, lock and single guarded write.

**Implementation:** `vpp_quick_preview.py` is an importable pure no-write planner, validating 5/10/60 duration, future time, supported weekday bits, non-overnight/DST, free dedicated slot, conflict with enabled charge or discharge slots, outside TOU self-consumption, fresh SOC and conservative reserve margins. `__init__.py` registers `preview_vpp_dispatch` `SupportsResponse.ONLY` service, using existing global `pilot_lock` and `schedule_transaction.read_full` (double Modbus read), returning `write_sent=false`, `can_start=false`, proposed local schedule time and explicit blockers. No new writes, no timers, no automatic restoration and no tariff-triggered commands.

**Dashboard:** `_vppQuickActions(group)` on control page has duration selector (5/10/60), **Preview max charge/discharge** and **Return to Self-consumption** via existing `_requestMode(group,0,"supervised_self_consumption_pilot")` (the same verified path as original operating-mode controls). VPP panels state clearly that previews are read-only. `_previewVpp` rejects unexpected write/authorization responses. No duplicate cards or other repo needed. Mock-browser and pure planner tests under `tests/test_frontend_smoke.cjs` and `tests/test_vpp_quick_preview.py`. CI test and developer details in [docs/VPP_QUICK_ACTIONS.md](docs/VPP_QUICK_ACTIONS.md).

**Future live activation gates:** confirm max charging/hardware limits, ensure schedules cannot repeat weekly, add durable crash-safe intent/status journal + recovery with explicit manual failure alerts, lock conflicting operations, compare-and-swap restoration, user-authorized cancel and emergency self-consumption, full on-inverter test including HA offline and DST/weekend. Do **not** implement PV curtailment by guessing Modbus registers; panel export limit and MPPT curtailment may differ.

## v0.5.21 — Historic Data grid hover shows missing despite visible export (2026-11-02)

**User screenshot at 16:11 on 2 November 2026:** 10-minute Historic Data purple grid curve at roughly **−6.76 kW**, while hover inspection displayed `Grid ±: — no nearby reading`. Solar and house samples were correctly shown; the export line was clearly visible. This was **not** a faulty inverter register or grid sign; the curve already used real `gridExport` Recorder samples and drew it with a negative sign.

**Root cause:** In `_historyChart().showAt()`, historical tooltip used `readings.grid=imp&&exp ? {y:imp.y-exp.y}:null`. Since independent split import/export sensors only produce new HA Recorder events when their state changes (zero may remain unchanged), one direction can lack a recent sample even when the other has a valid sample and is being plotted. Tooltip assumed both existed, creating a false missing reading.

**Fix:** Sample each direction with existing nearest-sample method and existing 45-second 10-minute-window tolerance (or half the cursor interval on longer windows). If both are sufficiently contemporaneous (≤15s), net = import − export; if only import exists use positive import; if only export exists use negative export. When readings are not contemporaneous, prefer the active direction over an inactive zero; if both are nonzero, choose the reading closest to cursor rather than inventing a synchronized net. If neither is recent, show missing instead of falsely displaying zero. Preserve `value.t` for actual sample-time tooltip. Append **importing/exporting/no net exchange** to the grid label. Purple plotting, kW axis, all non-grid series and sensors untouched.

**Regression:** `tests/test_frontend_smoke.cjs` invokes the actual `_historyChart()` and SVG mouse hover for export-only, import-only, synchronized import+export, non-synchronous nonzero readings, actual zero, stale readings and fully missing data. This tests correct timestamps and explicit sign. No new backend, Modbus, PV forecast, accounting, tariff or TOU writes. Frontend cache path bumps from `/saj-h2-tou/v0520/` to `/saj-h2-tou/v0521/`. This is offline/mock HA verification, not physical inverter validation. Do **not** alter Safe Monitor in response to this display-only problem.

## v0.5.20 — Daily cumulative Live Energy row + 10-minute historical analytics (2026-11-02)

**Owner request:** Add one compact fifth row at the very BOTTOM of the original five-column Live energy table. Show **solar generated today (kWh)**, **home consumed today (kWh)**, **battery charged/discharged today (kWh)**, **grid imported/exported today (kWh)**, **solar forecast energy expected so far (kWh)**. Retain original real-time Solar/Home/Battery/Grid/Forecast W/forecast readout and all functionality. Following this, owner requested **past 10 minutes** above 6h in the existing Historic Data dropdown for immediate troubleshooting.

**Implementation:** `frontend/saj-tou-dynamic-card.js`:
- `nativeTodayEnergy(hass,key)` prefers actual `sensor.saj_h2_safe_monitor_<group>_today` kWh states for `solar`, `home`, `battery_charge`, `battery_discharge` (these are produced by the bundled `saj_h2_safe` reader's already existing today-counter keys). It validates finite non-negative readings; if missing, displays **—** rather than treating missing as zero. No backend sensor creation or duplicate Modbus reads. Fallback matching with already published kWh-friendly names only where available. Grid sold/feed-in meter direction is still uncertain: use `_costState().attributes.today.import_kwh/export_kwh` calculated from actual monitored signed grid-power intervals, label estimates and partial coverage. Do not silently treat grid estimate as all-day metered energy or combine with unverified raw SAJ grid total counters.
- Adds `flowDailyTotals` as the last row in existing five-column `flowTable`, with compact per-cell labels, `fmtTodayKwh`, two readings per Battery and Grid cell and forecast `max(0, model.today-model.remaining_today)` for **modeled expected generation up to now**. The forecast-by-now value is **not actual solar generation** and is shown only when forecast model fields exist; preserve header/cell navigation to Forecast. Existing responsive table and graph layout is preserved and no extra bulky dashboard section created.
- Historic Data dropdown has `[1/6,6,12,24,48,168]` hours (first item labeled **10 minutes**). `_loadHistory` uses a real 10-minute Recorder date range, no fabricated samples. `_historyChart` uses 30-second cursor increments with 45-second nearest recorded measurement tolerance, max 90-second gap for separating short-window line segments, and shows original sample timestamps. On new HA state changes in Energy page, short history auto-refreshes no more frequently than every 30 seconds; the existing long-range query/cursor rules remain in place.
- `tests/test_frontend_smoke.cjs` asserts the five-column bottom row, real daily kWh, charge/discharge separate totals, grid estimated import/export, forecast-by-now, missing counter dash, 10-minute selector order and its hoverable short chart. All existing hourly/seasonal forecast learning, costs, inverter TOU, mode handling, file installation and HA Energy alias functionality must stay intact.
- **Verification:** CI mocks and JS syntax are not substitutes for testing the owner's physical Home Assistant UI. After updating, check inverter daily solar/battery counters and HA cost ledger; confirm 10-minute samples appear at actual Recorder cadence and show no invented points. Do not state grid polarity as verified.

## v0.5.19 — Seasonal history backfill, validated calibration and true forward skill (2026-11-02)

**User request:** Enhance existing read-only editable PV forecast to learn from *several months of actual recorded Home Assistant solar data*, recognise season/time-of-day patterns and **evaluate whether future issued forecasts genuinely become more accurate**. Preserve SAJ H2 Control's inverter readback/writes, existing 7+7 TOU schedules, fallback, cost model, HA Energy sensors, existing forecast page and compact dashboard.

**Reference:** [docs/SOLAR_FORECAST_LEARNING.md](docs/SOLAR_FORECAST_LEARNING.md). Historical weather is **hindsight reanalysis**, NOT a published forecast of those past dates. Real previous-day forecast quality can only be tracked after this upgrade starts saving new predictions. Do not conflate these two metrics, claim guaranteed improvement, hallucinate months of data, or fabricate missing Recorder readings.

**Data flow and integration APIs**
1. `forecast_calibration.py` is a **pure offline-testable** library with `season()`, `stats_by_hour()`, `weather_baseline()`, `eligible_samples()`, `score_history()`, `evaluate_issued_forecasts()`. It is *not* connected to Modbus. Hemisphere-aware meteorological seasonal binning uses HA latitude sign. Power model uses configured panel groups/count/wattage/orientation/efficiency with Open-Meteo hourly tilted irradiance; do **not** enforce 10 kW AC as a PV-side cap due DC battery charging. All kW/kWh conversions are explicit.
2. `SajEditableForecast` in `forecast.py` reads `statistics_during_period` from `homeassistant.components.recorder.statistics` using HA's **executor** with `period="hour"`, power unit `W` and `types={"mean","max"}`; selects actual older Safe Monitor solar power / battery SOC statistic entity IDs where available, otherwise current `saj_energy_role` alias IDs. Do NOT directly query SQLite; support Recorder's long-term statistics backend. If there are fewer than 28 of either set or no archive values, store a transparent insufficient-history/failed status and leave existing calibrated model untouched. New entities cannot retroactively restore statistics older than their creation.
3. `_archive_weather()` requests **Open-Meteo Historical Weather API** `https://archive-api.open-meteo.com/v1/archive` with the configured HA coordinates, hourly `global_tilted_irradiance,cloud_cover`, panel-group `tilt` and `azimuth`, UTC epoch times and bounded range 30/90/180/365 days. Atmospheric values are weather **reanalysis**, not user-submitted generation or guaranteed real irradiance. The returned radiation represents the **preceding hour**; align timestamp `t` to HA hourly statistics beginning at `t-3600`. Use the physical-hour **midpoint** (stat start+1800 seconds) for local date/clock/season, important for Adelaide's UTC+9:30 / UTC+10:30 offset and DST. Do not time-shift panel corrections incorrectly.
4. `eligible_samples()` excludes missing SOC maxima, SOC≥97%, cloud cover>25%, expected output<0.7 kWh, negative readings and grossly implausible observed/expected ratios. Hourly mean W /1000 approximates a one-hour kWh value; it **does not prove the full hour was continuously covered**. Account for that limitation; seasonal learning may still be confounded by shading, curtailment, export restrictions or inaccurate reanalysis.
5. `score_history()` sorts qualifying observations chronologically; earlier ~70% **whole local dates** training and later ~30% **whole unseen dates** holdout, minimum 20 training + 8 holdout hours and at least six different dates; never divide different hours from a single weather day between training and testing. Require ≥3 samples in a season-hour bin, regress sparse corrections toward 1.0 and bound every multiplier 0.65..1.15. Only enable historical factors when their holdout MAE is **at least 2% lower than baseline**. If worse/insufficient, status is explicitly `not applied` and factor map remains empty. After passing holdout, refit allowed factors using complete history for future use. Historical corrections blend with, rather than multiply, live-hour learning to avoid double correction; no unsafe inverter commands.
6. `_save_issued_forecast()` records a forecast when Open-Meteo returns **fresh current forecast** for TOMORROW, including issue timestamp, tomorrow's full-day model kWh and **matching local 07:00–18:59 model kWh**. Does not reconstruct past forecast issued times, does not use today's weather to rewrite an earlier prediction, stores at most 90 upcoming/prior records in the same integration store. `evaluate_issued_forecasts()` checks only completed dates with sufficient 07:00–18:59 power stats (≥9 daytime hourly entries with morning/afternoon coverage), using the SAME daytime hours forecast vs observed. Tracks MAE and after at least 10 scored days compares latest five to preceding five. This trend is **indicative**; weather variation and incomplete hours still limit statistical confidence, do not advertise guaranteed predictive skill or exact metered energy.
7. `SajEditableForecast.async_backfill_history(days,force)` is bounded to 30,90,180,365 days, requires qualifying archived samples, coordinates one scan at a time, stores status/errors and data in existing `saj_h2_control_forecast_learning_<entry_id>` `Store` (schema extended compatibly with `seasonal_factors`, `history_calibration`, `history_last_run`, `issued_predictions`, `issued_scores`). Initial nonblocking Home Assistant background scan and weekly `async_track_time_interval` check are wired through `__init__.py`. New `saj_h2_control_enhanced.scan_forecast_history` HA service returns a read-only response, accepts optional `days` and entry_id; never issues a Modbus write.
8. The existing frontend dashboard `saj-tou-dynamic-card.js` shows a compact 3-metric **Forecast learning & accuracy** panel on Solar forecast: live clear-sky learning hours, retrospective calibration approval/eligible hours, and MAE of real issued forecasts. User selects 30/90/180/365-day lookback and clicks **Analyse past readings**; expandable diagnostics show weather-reanalysis holdout metrics, seasonal qualifying hours, source, scan date and caveats. Existing hover-enabled forecast/History graphs and settings editor remain unchanged.
9. Tests in `tests/test_forecast_calibration.py` cover southern/northern seasons, physical PV energy conversion, missing SOC/curtailment/cloud safeguards, chronological improvement promotion and regression refusal, issued-forecast future-date protections, matching daytime windows, incomplete history and strict read-only source. `.github/workflows/safety-tests.yml` runs this alongside existing safe-control Python tests and frontend mocked DOM smoke/Node syntax checks. A second `tests/test_forecast_runtime.py` exercises the actual editable forecast coordinator against a mock Home Assistant with synthetic Recorder history and archived weather, checking approved-factor persistence across restarts, refusal when SOC history is absent, and invalid lookback rejection. `tests/test_forecast_calibration.py` also proves a day cannot leak training data into its own holdout. **No actual HA Recorder data or Open-Meteo archive network request is available in CI**, so runtime/browser calibration must still be verified after installing the update.

**Field test after upgrade:** Open Solar forecast → Forecast learning & accuracy. Confirm an automatic scan completes or use **Analyse past readings**. Record selected HA statistic entity IDs and PV/SOC hourly count; if zero, confirm the Safe Monitor has actually been recording long-term statistics. Check that after several days status and qualifying hour count increase, but DO NOT promise six months if the monitor was only recently installed. Compare holdout MAE and later real issued forecast MAE before claiming improved performance. No need to reset TOU schedules or modify existing Energy dashboard.

## v0.5.18 — Minimal dashboard and interactive forecast instrumentation (2026-11-02)

**Owner-provided real HA screenshots:** On 2026-11-02, the owner confirmed the built-in Energy dashboard shows power-source graphs, energy flows and separate grid/solar/battery totals after the v0.5.17 update. Its visible energy is partial-day because the newly generated Energy statistic entities began recording after installation; **never infer or backfill earlier energy**. The dashboard displayed a correct full daily supply charge component and ~$1.51 net tracking at that instant. These screenshots prove UI presence only, not meter direction, billing accuracy or full HA frontend functional regression.

**UI/interaction requirements from owner:** Clutter-free, easy to understand, no huge list of sensors or permanently open tariff windows; user must be able to **select/copy real HA entity IDs** with mouse, including battery charged/discharged energy entities. **Every graph in the SAJ H2 Control custom dashboard** must support actual mouse hover (also touch/focus/keyboard where feasible), including solar forecast. Existing Historic Data signed kW hover/crosshair behaviour must be preserved.

**Implementation** in `custom_components/saj_h2_control_enhanced/frontend/saj-tou-dynamic-card.js`:
1. **Cost summary stays readable:** today's and this month's net cost plus qualified combined self-supply benefit remain visible. Detailed import/export/tax/supply line items move to collapsed `details.costBreakdown` and full complex multi-window tariff editing to collapsed `details.costEditorShell` after a profile is saved. An unconfigured user sees the editor initially opened. Opening the editor pauses destructive 10s telemetry-driven rerender so input focus and unsaved values survive; adding/removing tariff windows retains editor state; Save/Discard close it. No pricing algorithms, data source assumptions or inverter control services changed.
2. **Energy guide:** `_energySetupGuide()` renders a collapsed `details.energyGuideCompact`, with a responsive grid of Grid/Solar/Battery/Home cards. It dynamically finds `saj_energy_role` and `saj_tou_role=editable_forecast` entries in `hass.states`, prints each actual `entity_id` plus `attributes.friendly_name` in a selectable `input.readOnly` and a per-row Copy button. `_copyEntityId` uses `navigator.clipboard.writeText`, falling back to focusing/selecting and `document.execCommand("copy")`. Disabled unavailable sensors are clearly labelled; no fabricated guessed entity IDs or forced auto-renaming; actual battery charged/discharged kWh, battery SOC and signed W, grid kWh/W and solar power/energy/forecast included. User can simply select/copy a full ID for HA's Energy selector.
3. **Forecast actual vs projected kWh graph:** `_actualProjectedChart(hourly)` adds SVG pointer crosshair/markers and a detail panel; hover, touch pointerdown and keyboard left/right in **5-minute cursor steps**. Displays nearest recorded solar integral sample (within ten minutes) **with its original sample time**, and the forecast hourly cumulative energy at the most recent forecast hour, rather than inventing 5-minute PV predictions. Uses `_loadForecastHistory()` to query the user's separate Home Assistant Recorder solar-power entity for the browser's current local calendar date, rather than implicitly reusing the selected Historic Data 6/12/24-hour window; one fetch per date with a 5-minute freshness threshold and explicit Refresh control. Integrates only ≤30-minute consecutive reliable W samples; excludes unknown/unavailable; new actual segments **break lines on gaps**, clearly warning about missing production and the first recorded sample. Projected data remain read-only Open-Meteo model estimates, not measurements; no fake backfilling. Note **browser-local date/time assumption** in this frontend until an HA-timezone-aware midnight conversion is implemented for users accessing dashboards from other timezones; do not present a timezone-independent guaranteed day total.
4. **Forecast seven-day and hourly bars:** `_bindForecastBar` adds pointerenter, pointerdown, focus and click to every actual forecast bar row, with available day/hour kWh, and cloud % when returned. Hourly list and saved PV group model use collapsed `details` so the forecast page remains short. Existing learning parameters, backend weather endpoints and inverter states unchanged.
5. **New behavioral smoke test:** `tests/test_frontend_smoke.cjs` uses Node's built-in `vm` and a minimal mock DOM/HA to instantiate the REAL JS card, call `_energySetupGuide`, `_costPage`, `_forecastPage`, trigger copying and SVG/pointer/bar events and assert compact display state and discovered battery entity IDs. It is invoked by `.github/workflows/safety-tests.yml`, in addition to Python/Node syntax/Modbus safety tests. This is a mock test, not Playwright, a real HA browser, recorder permission check or inverter hardware validation.

**Preserve:** no change to entity IDs/stats classes, previously saved TOU schedules/forecasts/tariff profiles, live energy table and Historic Data chart. Future changes should keep dashboard states non-destructively open while users edit. Do not assert these new changes are verified on the owner's browser until new screenshot/interaction feedback arrives.

## v0.5.17 — Home Assistant grid power selector and full daily supply charge (2026-11-02)

**Triggering user feedback:** The user supplied a screenshot of Home Assistant Energy → Electricity grid → **Type of power measurement** with radio choices **No power sensor / Standard / Inverted / Two sensors** and a required power statistic selector. They also showed the new Costs & savings UI calculating only around $0.02 with a configured daily supply charge of about $1.4944. The accounting wrongly prorated the supply fee by successful telemetry seconds; a utility daily fixed supply fee does NOT vanish when a monitor starts midday. The UI previously described supply as "prorated" and provided insufficient instructions for selecting grid power statistics.

**HA Energy sensor solution:** `sensor.py` adds stable unique ID `<entry_id>_energy_bridge_grid_signed_power`, friendly name **Grid power • signed (import + / export −)**, source `grid_power` from existing Safe Monitor, unit `W`, `SensorDeviceClass.POWER`, `SensorStateClass.MEASUREMENT`. In **Standard** choose this one signed power statistic. Under **Two sensors**, choose pre-existing `grid_import_power` and `grid_export_power` aliases (renamed friendly names **Power imported from grid • provisional** and **Power exported to grid • provisional**, same original unique IDs), each a nonnegative W measurement with correct HA metadata. **Inverted** only after independently verifying that the signed source uses opposite polarity. Do NOT alter or delete the original energy alias IDs. The integration remains read-only and reuses existing Safe Monitor data; signed grid register direction is provisional, so instruct users to compare against a known import/export condition on the utility meter before trusting costs or Energy. HA Recorder must include a numeric entity for at least one 5-minute statistics cycle before it appears under **Select a statistic**; check Energy/Statistics repair issues if absent. Explain that energy kWh counters and power W measurements are different and both can be configured. Details: [docs/ENERGY_AND_COSTS.md](docs/ENERGY_AND_COSTS.md).

**Supply accounting solution:** `tariffs.py` now supports `full_daily_supply(profile)` and `priced_slice(..., include_supply=False)` / `price_power_interval(..., include_supply=False)`; energy slices accrue energy cost **without** fractional fixed supply. `SajEnergyAccounting._ensure_daily_supply(when)` posts the **full fixed signed daily supply amount once per encountered local calendar date**, plus configured GST/levy/rebate, independently of grid-power readings. The month ledger stores `supply_charged_dates` keyed by local YYYY-MM-DD and corresponding amount/tax/revision; today's ledger also records its own fixed charge. Called at initialise, after saving a tariff, and on monitor updates/day rollover, including cases of missing grid readings. `supply_days_charged` is included in cost sensor details and UI, alongside separate grid energy coverage and tariff-priced interval coverage. If the same tariff is edited mid-day, the already-posted fee stays unchanged and cannot be charged again. If upgrading an older v0.5.16 day ledger with a prorated supply component but no date marker, it is reconciled to a **single full charge for the current day**, not added twice; earlier dates are left as previously recorded. Old flat-rate configurations use analogous `legacy_supply_charged_dates` and `legacy_supply_cost` rather than retaining the prior erroneous partial-day supply. Storage key and current kWh accumulated counters are unchanged. When tariff saved the cost ledger is persisted immediately.

**Billing limitations:** One full fee is posted on each tracked calendar day during operation; **days when HA was wholly offline and never observed are not automatically backfilled**. Even with full supply charges, energy costs may be incomplete during recorder outages and the resulting estimates are not legally or financially equivalent to a retailer bill. DST dates count one whole supply fee, not a fraction of a 23h or 25h day. Taxes on fixed supply use the user's selected signed percentage options. Never change or auto-write inverter operating mode/TOU registers as a side effect.

**Regression coverage:** `tests/test_energy_finance.py` also guards all three Home Assistant grid power aliases and their W/measurement metadata; `tests/test_tariff_accounting.py` tests full no-telemetry supply with $1.4944 example, zero double charge on repeated observations, midday edits using prior and new daily rates, month rollover, store/restart persistence, migration from old partial fee, and legacy flat full supply. Existing time-of-use/negative rate/DST/Modbus guard tests remain. Offline CI is not yet physical-browser verification; request post-upgrade screenshots showing the whole supply charge and the Power measurement statistic selector.

## v0.5.16 — Time-of-use tariffs, export eligibility, GST and accrual (2026-11-02)

**Owner request:** A basic flat electricity price is no longer sufficient. The Costs & savings page must support multi-period Peak (morning and evening), Off-peak, Solar sponge, user-defined extra import categories, editable weekday/weekend/overnight schedules, standard and special high battery-export FiT periods, signed rates, supply fees, GST and other levies/rebates. All features are self-contained in this repository; no separate dependency. Full UX and accounting reference: [docs/TIME_OF_USE_TARIFFS.md](docs/TIME_OF_USE_TARIFFS.md).

**Implementation and preservation contract:**
- **New pure pricing engine** `custom_components/saj_h2_control_enhanced/tariffs.py`: `validate_profile`, `choose_rates`, `tax_adjustment`, `priced_slice`, `price_power_interval`. Schema v1: `default_import_rate`, `import_bands` (id/name/rate/windows start/end/days indexed Monday=0), `export_standard_rate`, `export_standard_windows`, `export_fallback_rate`, `export_high_rate`, `export_high_windows`, `high_fit_eligibility` (`all_exports` or `battery_only_unverified`), `daily_supply`, `gst_percent`, `gst_mode` (`included`/`exclusive`), six `gst_on_`/`other_tax_on_` flags, `other_tax_percent`, `currency` and `configured`. Signed monetary rates ±100 in user-configured HA currency, GST 0–100%, extra levy/rebate −100 to 100%. At most 12 import bands, at most 24 windows each, with automatic reject for overlapping active weekday/minute intervals; fallback handles every uncovered import minute. An overnight window's selected weekdays mean the **starting** day.
- **FiT rules:** configurable standard and special high windows plus signed fallback; without explicit standard windows standard applies outside high periods. High only overrides standard when `high_fit_eligibility=all_exports` is explicitly user-confirmed. For battery-only special tariff, the source of exported electricity cannot be proven from currently available Safe Monitor watts; **use standard FiT**, show a separate possible difference from high FiT, and **do not add that potential amount to the accrued net cost**. Do not represent battery discharging coincident with exporting as proven battery export. A confirmed all-exports high FiT takes precedence over standard during overlaps.
- **State and save safety:** new HA service `saj_h2_control_enhanced.save_tariff_profile` receives a capped JSON payload, validates all fields, records the profile and `tariff_revision` ISO timestamp in the **existing controller config entry options**. Preserve old `save_cost_settings` for compatibility, without deleting a configured new profile. Before applying a new revision, flush the previously accrued ledger and clear the previous live-power sample so an interval cannot be priced half with the old plan and half with the new. This service never invokes Modbus write actions, does not alter inverter operating modes, TOU schedules, battery controls or the Safe Monitor.
- **Actual interval accrual:** extended `energy_finance.py` preserves existing `Store(hass, 1, "saj_h2_control_accounting_<entry_id>")` key, imported/exported cumulative kWh entity aliases, day/month snapshots and source coverage. It integrates only valid read-only grid power samples spaced 0–60s apart; splits an interval at UTC minute boundaries and converts each slice's midpoint into HA's **local timezone** for weekday/overnight/DST rate matching. Linear power changes and within-minute zero-crossings are split into separate import/export energy. Daily/month accumulated cost ledger tracks gross import cost, gross export FiT/fee, supply charge, extra tax adjustment, net expense, potential FiT adjustment, individual kWh+money category breakdown and eligible sample coverage **without retroactive repricing**. **Superseded in v0.5.17:** interval-based supply proration was removed; one full supply charge now applies per tracked local calendar date. Across restarts and tariff edits, previously accrued money stays unchanged. If an older flat-rate install has already recorded energy but no tariff ledger, the detailed-cost view initially shows unpriced energy; users must not assume historic intervals were valued at the new rates.
- **Frontend:** `frontend/saj-tou-dynamic-card.js` retains the previous energy/control, historic graph and forecast. Costs & savings now shows active tariff names/prices using backend HA local time, read-only today/month amount and coverage, full import and export breakdowns, editable multi-window category cards, weekdays and quick-select all/weekdays/weekend, signed rates, high FiT eligibility selector, separate GST inclusive/exclusive and component tax applicability, and a save action. User edits are held in memory without being reset on every 10-second sensor refresh; Save returns backend validation errors for overlapping windows. Do not hard-code the owner's own retailer rates as applicable to everyone; example values explicitly require user review.
- **Testing:** new `tests/test_tariffs.py` covers active morning/evening bands, weekends, overnight week wrap, conflicting schedules, signed import/export/fallback and rebate rates, high FiT eligibility, minute-boundary splitting, DST day-length supply charge and safe-readonly action presence. `tests/test_tariff_accounting.py` also simulates Home Assistant accounting end-to-end using fake HA coordinators and storage to verify that tariff changes do not reprice previous intervals, new rates begin only after a new power sample anchor, cumulative energy persists across reloads, and negative import/export fees have the correct customer-cost sign. Existing `tests/test_energy_finance.py` was updated for pure helpers; CI runs these alongside existing Modbus write policy and frontend syntax tests. These are OFFLINE tests, not proof of a Home Assistant browser end-to-end, a valid retailer bill, correct meter polarity, high-FiT dispatch eligibility or real inverter register writes.

**Known future work:** verify grid import/export direction against utility meter; test on physical HA browser/mobile, validate rate schedules against retailer contract; support explicit seasonal contract changes, demand tariffs, retailer APIs, and possibly confirmed dynamic AEMO-connected rates later. No automatic battery strategy or live pricing is shipped.

## v0.5.15 — HA Energy aliases, signed cost accounting, bounded PV learning (2026-11-02)

**Current implementation / entry point:** All new code lives in **this controller repository**, not in the pre-existing read-only monitor. Consult [docs/ENERGY_AND_COSTS.md](docs/ENERGY_AND_COSTS.md) for end-user setup and limitations. The old SAJ Energy dashboard, `saj_h2_safe` files, config-entry/entity IDs and all live-write Modbus safety functions remain unchanged. These features were added without on-device writes and without changing existing stored inverter schedules.

**Read-only data flow:**
1. `manifest.json` includes optional `after_dependencies: ["saj_h2_safe"]` so a configured monitor normally loads before the controller. `custom_components/saj_h2_control_enhanced/__init__.py` selects the existing `saj_h2_safe` config entry by recorded source entry ID or the same host and attaches listeners to its existing coordinator. No extra Modbus poller, no global YAML, no new external GitHub source. Controller still operates if the monitor is unavailable; after configuring monitor later, reload controller.
2. New `energy_finance.py` has pure `split_grid_energy()`, `estimate_cost()` and `estimate_benefit()`, plus `SajEnergyAccounting` using `homeassistant.helpers.storage.Store` for cumulative **estimated** grid import/export energy and day/month snapshots. It integrates 10-second-class read-only power samples only for gaps ≤60 sec; zero-crossing positive vs negative grid power energy is split mathematically, not cancelled. Gaps, restarts and earlier history are *not* backfilled. **Superseded in v0.5.17:** daily supply is charged in full once per tracked calendar date, irrespective of measured coverage. Grid polarity remains **inferred**: positive import, negative export; user must check meter.
3. New `SajEnergyBridgeSensor` in `sensor.py` provides **new unique IDs**, human-readable native source labels, `SensorDeviceClass.ENERGY` with `SensorStateClass.TOTAL_INCREASING` for energy kWh, `POWER` with `MEASUREMENT` for W, and `BATTERY` with `MEASUREMENT` for SOC %. It **does not rename or replace** existing safe monitor sensors. Native inverter lifetime counters `solar_total`, `battery_charge_total`, `battery_discharge_total`, `home_total` power these energy entities. Estimated grid totals come only from `SajEnergyAccounting`, not ambiguous raw `grid_sell_total` vs `grid_feed_in_total` registers.
4. `SajCostEstimateSensor` exposes daily estimated cost and attributes `today`, `month`, `pricing`, `saj_tou_role=cost_estimate`; UI reads that role in `saj-tou-dynamic-card.js`. New `save_cost_settings` service in `__init__.py` is **read-only to inverter** and writes signed flat rates + `configured` into only the controller's HA config-entry options. Rates: import rate positive expense, negative reward to import; export rate positive retailer payment, negative export fee; supply daily signed. **Superseded in v0.5.17:** estimated net cost includes one full fixed supply charge per tracked local calendar day, in addition to measured imports and exports. Current tariff source is user-editable STATIC; do **not** imply AEMO wholesale prices are imported, used as a retail bill, or influence automatic inverter modes.
5. Dashboard now has **Energy / Control / Costs & savings / Solar forecast** tabs and a compact Cost estimates section under Live energy. UI first prompts owner to review example tariffs, displays tracked today/month costs and coverage hours, combined self-supply & export value, and separately labelled **non-additive** battery discharge potential. Negative monetary numbers are allowed and not silently clamped. Savings are **illustrative** and cannot isolate grid-charged battery energy from solar self-consumption, nor compute an exact retailer bill.
6. `forecast.py` now includes its **own** persistent hourly calibration under `saj_h2_control_forecast_learning_<entry_id>`: clear-sky ≤25% cloud, at least 45 min real power sample coverage, expected ≥0.7 kWh, max SOC below 97% (avoid curtailment), slowly updated factor 0.85 previous + 0.15 observed/expected, clipped to 0.65–1.15. Uses monitor callbacks; no Modbus writes. Factors are retained across restarts and discarded when panel groups/efficiency/AC reference change; no automatic backfill of historical data from before feature install. Existing Safe Monitor solar learning is not modified.
7. `tests/test_energy_finance.py` covers signed prices, positive and negative grid watts, zero crossings, incomplete intervals, coverage prorating and guarded savings. `tests/test_forecast_dashboard.py` and `tests/test_package_and_ui.py` cover structural availability and original write controls. CI tests are *offline* (Python AST/syntax + Node JS parsing + fake-Modbus tests) and do **not** certify browser integration, meter polarity or physical inverter state. Ask owner for screenshots / HA log errors before claiming a live successful deployment.

**Known limitations / follow-ups:** Browser usability and test on the installed Home Assistant 2026 version are still outstanding. The initial integration needs a configured safe monitor; on some setups reload controller after adding one. Reverify grid signed direction against a real utility import/export meter. Extend accounting to time-dependent tariffs, taxes, export penalties, demand charges and AEMO-connected prices only after precise data sources are identified; do not present static model as live AEMO rate or exact billing. Do not merge estimated lifetime totals with true utility counters and never auto-alter inverter TOU schedules from pricing. Keep the last approved Historic Data chart exactly as before (instantaneous kW, crosshair, recorded timestamps).

## v0.5.14 — Confirmed Historic Data semantics and owner UI review (2026-11-02)

**Owner-visible browser evidence:** The owner installed the updated controller, supplied screenshots of the Historic Data graph, and confirmed that the improved display and hover inspection are substantially easier to read. The screenshot at **2 November 2026, approximately 10:30 AM Adelaide time** showed cursor readbacks of **solar production 10.48 kW**, **house usage 2.80 kW**, and **battery −7.67 kW**, with grid reporting **“no nearby reading.”** These are *observed UI values*, not an independent raw Modbus or calibrated-meter verification. Do not claim the grid was zero or that it had a verified direction. The owner said the graph was satisfactory and asked specifically to document the semantics rather than alter the implementation.

### Important: instantaneous power versus cumulative energy

- **Historic Data solar (yellow)** is `sensor.saj_h2_safe_monitor_total_solar_power`, based on the read-only Safe Monitor's instantaneous `total_pv_power` (combined PV strings, **W**, displayed as **kW**). It is **not** daily cumulative solar energy (kWh). A rising morning line can represent increasing irradiance and PV output, not accumulation. The caption **“Solar production”** is power, not a lifetime/daily energy counter.
- **House usage (blue)** is instantaneous `sensor.saj_h2_safe_monitor_home_consumption` (**W**, displayed as **kW**).
- **Battery ± (green)** is instantaneous signed battery power. Existing convention: **positive = discharging**, **negative = charging**. E.g. −7.67 kW indicates battery charging at roughly 7.67 kW at that sampled moment.
- **Grid ± (purple)** uses separate read-only `grid_import` and `grid_export` entities. Historic Data draws import positive and export negative, using a *provisional/inferred* polarity mapping; do not label this as field-verified. The hover summary combines both only when each has a nearby recorded reading; otherwise show unavailable, not an assumed zero.
- Forecast **kWh** is deliberately **excluded from Historic Data**, to avoid mixing cumulative/projected energy with measured instantaneous power. Forecast, actual-versus-projected energy, daily energy and hourly energy estimates belong on the independent **Solar forecast** dashboard page. Do not integrate forecast series into the Historic Data power axis.
- Units matter: **kW = rate of power at a specific moment**; **kWh = energy delivered over an interval**. An approximate instantaneous balance in a screenshot does not independently validate sensor calibration or direction.

### History UI contract — preserve unless explicitly requested

The live `custom_components/saj_h2_control_enhanced/frontend/saj-tou-dynamic-card.js` graph uses Home Assistant's recorded `history/period` states and a **single kW axis** for the four power measurements, with zero baseline and negative battery/grid values below it. It has 6 h, 12 h, 24 h, 48 h and 7 d ranges; four separately selectable lines; legible tick intervals, responsive layout and minimized lines between missing intervals. Historic Data **does not fabricate samples**, does not average cumulative energy into an instantaneous reading, and makes **no Modbus writes**.

Mouse hover / touch tap / focused keyboard left/right arrows select a time and show a vertical guide, colored markers and individual real recorder values with their **original sample timestamps**. Cursor time snaps at **5-minute** intervals for 6/12/24-hour views, **10-minute** intervals for 48 hours and **30-minute** intervals for 7 days. Inspection chooses the closest recorded sample only if it lies within **half the corresponding interval**, otherwise displays *no nearby reading*. This time-step snapping applies **only to cursor inspection**, not to Recorder sampling frequency or the plotted raw state history. **Do not describe the tooltip as an exact reading at the snapped minute**: it is the nearest eligible actual sample, identified by its recorded timestamp.

**Preservation:** Owner-approved layout, interactive hover/touch/keyboard behaviour, one-axis kW semantics, separate forecast page, TOU operating-mode controls, editable 7+7 schedules, fallback/Standby confirmation, and all established safety/verification gates must remain intact. No live Modbus write test or new hardware verification occurred during this documentation change.

## 0. Single-repository packaging and installation (2026-11-02)

**Owner requirement:** A complete installation must obtain all needed source exclusively from `userdc-dev/saj-h2-control-enhanced`, with a short copy/paste Docker command. The existing `scripts/install.sh` already downloads one repository archive and installs both `saj_h2_control_enhanced` and bundled `saj_h2_safe` (monitor only if missing) by default. The old text describing `--with-safe-monitor` and fetching a second repo was inaccurate and has been superseded.

**Public-facing generic example (replace the configuration path and container name before running):**
```bash
curl -fL https://raw.githubusercontent.com/userdc-dev/saj-h2-control-enhanced/main/scripts/install.sh -o /tmp/install-saj-h2.sh &&
bash /tmp/install-saj-h2.sh /home/USER/compose-files/homeassistant/config &&
docker restart homeassistant
```

`/home/USER/compose-files/homeassistant/config` is a placeholder, not an automatic discovery mechanism; other Docker layouts may have a different path entirely. For the recorded owner's host, replace it with `/home/kamrui/compose-files/homeassistant/config` (and use `homeassistant` as its known container name). This Docker command is not portable to HA OS or arbitrary container names. The monitor retains its own domain/config entry for compatibility. **HACS-only controller installation does not presently deploy `bundled_components/saj_h2_safe`**; never claim it does. Do not auto-write Modbus, change existing monitor entity IDs or overwrite an already installed monitor. Treat this packaging/docs fix as non-runtime: no inverter-control code was changed and no new hardware verification was performed. The single authoritative user guide is [docs/INSTALLATION.md](docs/INSTALLATION.md).

## v0.5.12 — In-dashboard forecast and recorded history (2026-11-02)

The control integration now includes **its own read-only weather forecast coordinator** in `custom_components/saj_h2_control_enhanced/forecast.py`. Do **not** confuse it with, delete, rename, or overwrite the pre-existing `saj_h2_safe` SolarCast monitor. Forecast settings are stored in the existing control entry's `options`: `forecast_groups`, `forecast_efficiency`, `forecast_ac_limit_kw`, and `forecast_configured`. The read-only `save_forecast_settings` HA service validates 1–8 panel groups and only updates this configuration data and requests new weather; **never any Modbus writes**. The separate sensor entity with `saj_tou_role=editable_forecast` publishes its daily modeled kWh and attributes (`daily`, `hourly_today`, `settings`).

Earlier dashboard JavaScript offered **Energy & controls / Solar forecast** page navigation (now superseded by v0.5.23’s four tabs) inside the existing dynamic card (no migration of customized Lovelace layouts). The Live energy forecast header and values open the forecast page. It shows weather-driven today/remaining/tomorrow/seven-day and hourly forecast, actual-vs-projected chart sourced from HA recorder history, and an editable 9/15/6 × 440 W group model (azimuth 29°/27°/299°, tilt 25°, efficiency 87%, AC reference 10 kW) as defaults. Show a visible owner-customization warning until settings have been saved. The AC limit is a reference, **not a hard cap on PV-side energy**, because DC battery charging may coexist with AC load. The old Safe Monitor's adaptive learning is not silently changed; this new editable weather model currently does not inherit its proprietary self-learning adjustments.

The Live energy section has a history graph using Home Assistant's `history/period` API with six-hour through seven-day windows, selectable Solar, House, Battery, Grid import/export magnitude and Forecast history; power plotted using the left axis (kW) and forecast energy using the right axis (kWh). Do not fabricate missing data; each time series comes from recorded HA states. When a customized forecast is enabled, its numeric kWh sensor is used for forecast history, so its historical chart may initially be empty. Real weather responses, HA recorder permissions, mobile UX and full interactive operation **still require testing on a live HA instance**. The CI contains offline syntax and structural tests, not real inverter/hardware or end-to-end browser tests.

**Safety preservation:** No changes were made to legacy `supervised_write.py`, `supervised_fallback.py`, `schedule_transaction.py`, `tou_protocol.py` or existing saved TOU control entries. The new settings action is read-only relative to inverter hardware. The installer preserves old Safe Monitor files on upgrade.

## 1. Goal, scope, and user requirements

There is already a stable, independent **read-only** Home Assistant integration, domain `saj_h2_safe`, and an owner's dashboard **SAJ Energy** showing solar, house consumption, battery state and energy forecast. This repo provides both the **separate-domain** writable control layer and a bundled copy of the read-only monitor for installations missing it. It must NEVER overwrite, merge, rename or break the read-only monitor, and it must not modify the existing SAJ Energy dashboard without a specific request.

The end goal is a polished dark/grey Home Assistant experience providing:

- Clear **operating-mode** controls, Self-consumption (raw mode 0) / Time-of-use (raw mode 1), with verified device readback.
- Editable **Outside TOU windows** behaviour, Self-consumption (raw fallback 1) / Standby (raw fallback 0). When Standby is selected, **one clear confirmation popup** must warn that battery use/grid behaviour may change. Confirm once; **NO extra prompt to type confirmation phrases**.
- Up to **seven charging** and **seven discharging** scheduled periods; editable start/end 24-hour times, weekdays, power setpoints, enabled slots; add/remove; saved vs unsaved clearly separated; automatic readback and conflict detection; one intuitive **Save** button. Slider must show **raw % AND estimated W simultaneously**.
- A helper for **midnight-crossing** requests: elekeeper cannot store one 23:00–01:00 slot; owner explicitly explained it requires separate 23:00–23:59 on the original weekday and 00:00–01:00 on the following weekday; UI supports **Split overnight into two schedules** when another free slot exists.
- Read-only contextual graphics and compact tables based on the earlier SAJ Energy **Live energy flow** card; never invent sensor data. Preserve the existing monitor and dashboard; integrate the graphics in this project's UI rather than editing the owner's safe-monitor code.
- Later, short-term forced charge/discharge with custom minutes, countdown, cancel, watchdog, stop and verified recovery; price/solar automation, OCPP EV charging and HVAC orchestration. **These last features are NOT shipped** and should not be described as working.

User prefers concrete coding and short copy-paste setup commands over long reassurance, standalone full replacement config where appropriate, no repeated questions about already-known hardware, and rapid iteration with careful actual testing.

## 2. Exact known hardware, software and topology

| Property | Recorded evidence |
|---|---|
| Inverter | **SAJ H2-10K-S3-A**, 10 kW class |
| Control board | **v2.018**, confirmed by owner's elekeeper screenshot |
| Display board | **v5.042** |
| Battery | SAJ B2 nominal **40.96 kWh** reported by owner; older SAJ app capacity displays also refer to 40.00 kWh. Never use this difference to infer writable limits |
| Solar | Approximately **13.3 kW** PV (30 × 440 W bifacial panels) |
| HA environment | Docker container **homeassistant** on a Debian-based Kamrui N95 mini PC; HA config is a host-mounted bind directory |
| Inverter protocol | **Modbus TCP**, TCP port **502**, slave / device ID **1** |
| Connection | Config flow can reuse the independent `saj_h2_safe` monitor config entry or use manually supplied IP/port |
| Dashboard | Independent **SAJ TOU Control** sidebar; path `/saj-tou-control/tou`, one custom `saj-tou-dynamic-card` |
| Integration domain | `saj_h2_control_enhanced` |
| Frontend URL (v0.5.10) | `/saj-h2-tou/v0510/saj-tou-dynamic-card.js` |
| Normal readback interval | Default **120 seconds** (configurable 60–3600 seconds) |
| Python dependency | `pymodbus>=3.6.9,<4` |
| Separate monitor | `saj_h2_safe` — never overwrite or remove |
| Independent old dashboard | `SAJ Energy` — never overwrite or remove |

Do **not** place the owner's private IP address, street address, SSH credentials, device tokens or private screenshots in the public repository. Use live configuration / user's current SSH session for host-specific commands.

## 3. Implementation status: what is genuinely verified

**Differentiate these four levels:** (a) source implemented, (b) unit tests passed with fake Modbus, (c) a command/readback succeeded on the actual inverter, (d) elekeeper later displayed the same saved setting. Only explicitly recorded owner evidence supports (c)/(d).

| Feature | Source/CI | Owner hardware evidence |
|---|---|---|
| Full TOU register readback; 7+7 slots, mode, fallback | Implemented / tests | **Confirmed** against multiple elekeeper screenshots |
| Switch mode 0→1 | Implemented / tests | **Confirmed**: backend returned `VERIFIED_BY_MODBUS` and elekeeper showed TOU |
| Switch mode 1→0 | Implemented / tests | **Confirmed**: backend returned `VERIFIED_BY_MODBUS` and elekeeper showed Self-consumption |
| Dashboard live mode buttons | Implemented / tests | **Confirmed** at least one live TOU switch through card |
| Schedule editor (time/day/power/add/remove) | Implemented / tests | Multiple screenshots show editable UI and saved readbacks. **Do not claim every write combination hardware-tested** |
| Full schedule save `apply_schedules` | Implemented / fake transport tests | Screenshot showed `Applying & verifying…`; later device had changed active schedule values (Sunday charge and no discharge), but **complete successful service response / all edits' provenance not captured** |
| Save while TOU active (temporarily mode1→0→1) | Implemented / fake tests | **Not individually confirmed as complete hardware transaction** |
| Outside-window Standby/Self-consumption write `0x365F` | Implemented in **v0.5.2** / fake tests | **Readback semantics observed**. New live write **not yet independently confirmed** by owner |
| Standby warning popup | Implemented in card / backend tests | **Not yet verified by owner's screenshot after installation** |
| Mode/fallback interaction when Standby selected | Code supports raw fallback 0/1 | End-to-end hardware testing outstanding |
| Mon–Fri day mask | Decoder/tests | Confirmed by paired app/readback, including Tue+Thu |
| Sat+Sun combined mask `96` | Decoder/tests | Combined app/readback confirmed; standalone Sat=32 and Sun=64 inferred |
| Raw charge/discharge power mapping | Display/tests | Specific elekeeper pairs support **99 W per raw percent**, not actual delivered electrical power |
| Crossing midnight in one device slot | Deliberately unsupported | Owner explicitly confirmed elekeeper uses **two separate slots** |
| Timed forced charge/discharge, watchdog, EV/HVAC automation | **Not implemented** | No hardware test |

**Historical first schedule known to be correct:** Friday charge 22:00–22:40 at raw70 = 6,930 W; Wednesday discharge 22:00–22:40 at raw50 = 4,950 W; charge/discharge enable masks = 1, fallback = 1. **DO NOT ASSUME THIS IS STILL SAVED:** the user's subsequent screenshot showed **Sunday charge 08:00–08:30 (raw low power), no discharge periods**. Always read the actual device before planning a write.

## 4. Authoritative Modbus TOU layout and encodings

**Read full device snapshot:** charge registers `0x3604` count **23**, discharge registers `0x361B` count **21**, mode `0x3647` count 1, outside fallback `0x365F` count 1. Compare **two complete readbacks** for consistency.

| Register(s) | Meaning | Encoding |
|---|---|---|
| `0x3604` | Charging slot enable mask | bit 0→slot1 through bit6→slot7; 0–127 |
| `0x3605` | Discharging slot enable mask | same mask |
| `0x3606–0x361A` | Charging slots 1–7 | 3 words per slot |
| `0x361B–0x362F` | Discharging slots 1–7 | 3 words per slot |
| `0x3647` | Inverter operating mode | 0 Self-consumption; 1 TOU; **2 Backup / 3 Off-grid-Passive blocked** |
| `0x365F` | Outside TOU fallback | **0 Standby**, **1 Self-consumption** |

Each slot comprises: first word **start clock**; second word **end clock**; third word **(weekday mask << 8) | raw percent**. Hour is high byte and minute low byte; `22:00` = `0x1600` = 5632; `22:40` = `0x1628` = 5672; `21:30` = `0x151E` = 5406. Valid schedule times are 00:00–23:59. Do not put 24:00 in a Modbus word.

Weekday mask: Monday=1, Tuesday=2, Wednesday=4, Thursday=8, Friday=16 **paired confirmed**; Saturday=32, Sunday=64 **individually inferred**, combined Saturday+Sunday=96 **observed**. Don't claim individual weekend mapping was experimentally verified until it actually is.

**Example raw schedule words:** Friday charge at raw70 = `0x1046`; Wednesday discharge at raw50 = `0x0432`. Expected watts for UI labels = **raw percent × 99 W** (e.g. 50→4,950 W; 70→6,930 W; 98→9,702 W; 100→9,900 W). Specific samples were paired to elekeeper. Other values are **display estimates**, **not** measured AC power or proof of delivered rate.

Disabled slots can retain stale time/day/power words. Always trust the **enable mask**, not all nonzero stored words. The read-only decoder's `Config.summary("charge"/"discharge")` returns **enabled** slots only.

Elekeeper does not accept an overnight period such as 23:00→01:00 as a single slot; create **23:00→23:59 original weekday** plus **00:00→01:00 following weekday**. The card has a split helper. Whether there is a true gap at the 23:59–00:00 boundary depends on device interval semantics and has not been electrically measured; don't promise seamless operation.

## 5. Source tree: what to edit for which change

### Installed HA integration: `custom_components/saj_h2_control_enhanced/`

| File | Responsibilities / danger |
|---|---|
| `manifest.json` | Domain, version, Python dependency |
| `const.py` | Port, ID, scan period |
| `config_flow.py` | Owner-confirmed HA setup; reuse safe monitor settings; no LAN sweep |
| `__init__.py` | HA read coordinator, async services, shared `pilot_lock`, lifecycle; changes here affect live services |
| `tou_protocol.py` | Data decoder: full 7+7 layout, modes/fallback, power words, slot state/change detection |
| `sensor.py` | Read-only *state reporting* and attributes; setting actions do not mean sensor values become speculative |
| `frontend_setup.py` | JS static URL and independent dashboard creation; **increment versioned URL when JS changes** |
| `frontend/saj-tou-dynamic-card.js` | Card UI, device auto-binding by `saj_tou_role` / `saj_tou_entry_id`, state vs local drafts, mode buttons, outside-window dropdown, Standby warning, full schedule Save, time picker, overnight split, %/W sliders |
| `supervised_write.py` | Single FC06 mode write at `0x3647` with pre/post whole device readback, only raw modes 0/1 |
| `supervised_fallback.py` | Single FC06 fallback write at `0x365F` with explicit Standby confirmation and unchanged mode/schedule verification |
| `schedule_transaction.py` | Complete 7+7 schedule plan, changed-word writes, masks committed last, optional temporary mode 1→0→1, full readback after every write |
| `schedule_preview.py` | Legacy read-only single-slot plan |
| `supervised_schedule_write.py` | Legacy hard-coded Friday charging pilot, **not current general Save flow** |
| `services.yaml` | Developer Tools service definitions, legacy descriptions may lag current functionality |
| `strings.json` | Config flow localization |

### Other directories

- `control_core/` holds **earlier disabled design prototypes**; e.g. its `supervised_mode_engine.py` has a no-write gate. **Do not mistake this for the installed live runtime**.
- `tests/` has fake-Modbus unit tests and protocol fixtures.
- `docs/SAJ_APP_TOU_OBSERVATIONS.md` contains the detailed step-by-step paired elekeeper evidence and timing.
- `docs/DEVELOPER_HANDOFF_HISTORY_THROUGH_V040.md` is the historical development diary. Earlier entries saying **NO WRITE IMPLEMENTED** were accurate *then* and are **no longer current**.
- `docs/FUTURE_SMART_LOADS.md` covers proposed OCPP/HVAC work.
- `.github/workflows/safety-tests.yml` runs Python compile, JS syntax, simulated tests. Its legacy “Reject Modbus write implementations” step is a simplistic regex check and **does not certify that this repo has no write paths**.

## 6. Data flow and backend service contract

HA startup registers the dynamic static card and initializes its independent dashboard. The coordinator polls the inverter via Modbus and publishes seven sensor roles: `operating_mode`, `outside_schedule`, `charge_count`, `discharge_count`, `charge_schedules`, `discharge_schedules`, `sync_status`. Each has `saj_tou_role` / `saj_tou_entry_id` attributes. The JS card selects the correct device by these attributes, not hard-coded entity IDs.

**Important:** a user editing a draft changes **only frontend local state**. The real inverter doesn't change until the backend confirms a write. Browser hard refresh discards unsaved edits. Once the write is verified, the frontend requests fresh coordinator state and displays saved new values.

### HA services, domain `saj_h2_control_enhanced`

| Action | Effect / response |
|---|---|
| `preview_mode_change` | Fresh readback only, `DRY_RUN_ONLY` |
| `supervised_tou_pilot` | Authorized `0→1` single mode write, `VERIFIED_BY_MODBUS` |
| `supervised_self_consumption_pilot` | Authorized `1→0` single mode write, `VERIFIED_BY_MODBUS` |
| `supervised_outside_tou_fallback` | New v0.5.2 `0x365F` one-word write, `FALLBACK_VERIFIED_BY_MODBUS`; required arguments `target_fallback`, `expected_fallback`, `expected_mode`, model, firmware, and `standby_confirmation` when target 0 |
| `plan_schedules` | Full 7+7 expected-vs-current validation **without write**, `SCHEDULE_PLAN_ONLY` |
| `apply_schedules` | Full 7+7 live write and verification, `SCHEDULE_VERIFIED_BY_MODBUS` |
| `preview_schedule_change` | Legacy single-slot preview, **not** Save |
| `supervised_friday_charge_time_pilot` | Earlier hard-coded Friday pilot; keep for backwards compatibility until audited |

The full editor passes **both** expected and proposed charge/discharge arrays to the backend. An original enabled slot is shaped like:

~~~json
{"slot":1,"start":"22:00","end":"22:40","day_mask":16,"percent":70}
~~~

A proposed enabled slot is shaped like:

~~~json
{"slot":1,"start":"21:30","end":"22:00","days":["Fri"],"percent":70}
~~~

The frontend passes the backend's fixed confirmation field **after the one user-visible popup**, not an additional phrase-entry window. Such frontend strings are **not real authorization/security controls**; HA access permissions and network boundaries are crucial.

## 7. Safety contract and transaction order

1. **Explicit user action only**. Never write on startup, polling, dashboard render or background forecast updates.
2. Confirm exact device profile: H2-10K-S3-A control firmware v2.018. Code uses asserted profile strings; it is **not an independent hardware identity attestation**.
3. Disallow operating modes **2 and 3**, unsupported fallback codes, invalid active-slot content or masks outside 0–127.
4. Use read-only double snapshots before any write. Compare complete charge/discharge blocks, mode, fallback; abort if changed.
5. Check the owner's **entire current enabled schedule baseline** against the draft. External elekeeper/VPP edits can occur and invalidate the draft.
6. One HA-process `pilot_lock` serializes write paths; it doesn't prevent commands from outside HA.
7. **Function-06 one-register writes**, **no automatic retries**, **no blind rollback**. A timed-out write might have succeeded despite missing acknowledgment.
8. Schedule writes: write only changing words, put new slot words before enabling its mask; update enable masks **last**; read full state after **every** write. Existing active start/end word ordering is chosen to avoid transient backwards intervals where possible.
9. If schedule Save begins in Time-of-Use mode 1, code temporarily switches to mode 0 for the multi-register update and restores mode 1 **only after all words verify**. A failure can leave device in mode 0 and schedule partially changed. **This full transaction has simulated tests but is not fully field-validated**.
10. Fallback write to `0x365F` is a separate one-word action. Selecting Standby must show a popup explaining likely battery/grid impact. Verify **only fallback** changed; mode, both schedule blocks are unchanged.
11. If any command might have been sent and the readback is ambiguous: **STOP, do not click Save again**. Inspect both schedule groups, operating mode and fallback in live Modbus/elekeeper first.

**Not atomic:** HA + Modbus cannot offer transactional rollback of multiple 16-bit registers. The hardware can be left partially modified by network loss, HA reboot, inverter reboot or external control. Avoid describing an error response as proof nothing changed.

**Competing control:** The owner's elekeeper screenshots have shown an **“Under third-party control”** banner following past VPP connection. The exact status/revocation is unresolved. A cloud or VPP controller may overwrite writes. If mode/settings change unexpectedly, investigate instead of trying to win a repeated write race.

**Do not touch** SOC reserve, BMS safety, inverter backup/off-grid mode, off-grid load backup toggle, AC coupling, voltage/export parameters or any other unsafe setting as a side effect.

## 8. Live UI behaviour to preserve

- **Operating mode** buttons reflect **readback state**, not just last button pressed. Disabled when current/unsupported/stale; with confirmation popup; elekeeper overview may lag direct Modbus for minutes. Standby outside-TOU may coexist with TOU; warn on mode change.
- **Outside TOU windows** selector shows `Self-consumption` and `Standby`; selection resets visually until confirmed from Modbus; Standby asks **one confirmation popup**. No phrase prompt. This is distinct from setting the operating mode itself.
- **Charging/discharging** 0–7 rows each; native HTML `type=time` inputs; Mon–Sun checkboxes; power slider **1–100% with both % and approximate W**; saved values always labeled separately.
- **Save schedule changes to inverter** is the only necessary user workflow: internally plan, show **one confirmation**, write and verify; no mandatory manual dry-run button.
- **Split overnight into two schedules** when row start > end and another slot exists. Follow-weekday rollover includes Sunday→Monday. A single overnight slot must remain rejected.
- **Discard edits/reload inverter** intentionally discards local edits (with warning) and reloads saved settings. A browser refresh also loses local drafts.

**Current source sometimes contains older strings (e.g. service names with “pilot” or config-flow title “read-only”).** Modernize only with entity-ID-safe migration; do not delete/recreate working integrations.

## 9. Tests, release and installation

At handover, v0.5.2 passed offline GitHub workflow **41319913554**. CI includes:

- Python compile and Node `--check` on dynamic card.
- Unit tests covering `tou_protocol`, reading, telemetry, reconciliation, old mode model.
- `tests/test_schedule_transaction.py`: add/change/remove; masks last; no-op; invalid overlap/time/power, failure no retry; mode1→0→1 fake transport.
- `tests/test_supervised_fallback.py`: one register only, standby authorization, reverse to Self-consumption, competing mode, stale preflight, missing acknowledgment.
- **No direct physical inverter/network I/O in CI.** Browser JS checks syntax, not DOM behaviour, mobile layout, or real HA WebSocket responses.

Example local commands from repo root:

~~~bash
python -m compileall -q control_core custom_components tests
node --check custom_components/saj_h2_control_enhanced/frontend/saj-tou-dynamic-card.js
python -m unittest discover -s tests -p 'test_schedule_transaction.py'
python -m unittest discover -s tests -p 'test_supervised_fallback.py'
~~~

### Update the installed HA integration

Owner uses SSH into the host and Docker. **Do not delete the integration or dashboard entities**.

~~~bash
# Set the actual HA configuration directory on the owner's host.
HA_CONFIG="/path/to/homeassistant/config"
cp -a "$HA_CONFIG/custom_components/saj_h2_control_enhanced" "$HA_CONFIG/custom_components/saj_h2_control_enhanced.backup"
tmp="$(mktemp -d)"
curl -fL https://github.com/userdc-dev/saj-h2-control-enhanced/archive/refs/heads/main.tar.gz -o "$tmp/repo.tar.gz"
tar -xzf "$tmp/repo.tar.gz" -C "$tmp"
cp -a "$tmp/saj-h2-control-enhanced-main/custom_components/saj_h2_control_enhanced/." "$HA_CONFIG/custom_components/saj_h2_control_enhanced/"
docker restart homeassistant
~~~

**Caution:** `main` moves; for reproducibility use a known tag/commit SHA in production. If JS changes, increment the versioned URL in `frontend_setup.py` (v052→v053 etc), restart HA and refresh browser. If the old card still appears, inspect browser cache and registered HA JS resource.

Restoring the backed-up **code** does **not** revert already-saved inverter settings. Always check live readback separately.

## 10. Troubleshooting — first safe checks

| Symptom | Likely cause / action |
|---|---|
| Old UI after update | Cached JS asset; verify static URL version, HA restart, hard browser reload |
| Grey mode button | Stale device readback, local unsaved draft, action busy or unsupported mode; check displayed blocker; refresh inverter state |
| Save disabled | No changed draft, unsupported operating mode, or control busy |
| Unsaved edits revert on page refresh | Local draft wasn't saved; source of truth remains device |
| Schedule saved in elekeeper but old dashboard values | Coordinator polling interval; force readback and check full masks/slots; app can lag |
| “Validation blocked: stale draft” | An external controller or elekeeper changed current settings; discard/reload, do not override without seeing differences |
| `SCHEDULE_PLAN_ONLY` | A read-only preview, **not** proof a write was sent |
| “Applying & verifying…” never finishes | Check HA logs, WebSocket response and full Modbus status; never blindly repeat potentially sent command |
| Timeout/missing ACK | Command might have succeeded; check device first. No automatic retry |
| A schedule edit leaves mode Self-consumption | Multi-register transaction may have paused TOU and failed before safe restoration |
| Weekend checkbox saves wrong day | Individual Sat/Sun mask still needs independent paired app testing; source code currently accepts inferred bit32/64 |
| Standby dropdown visually reverts | Deliberately uses authoritative readback; inspect HA action result and `0x365F` |
| Unexpected battery imports after Standby | Standby may alter battery participation outside slots; owner must be warned before change |
| Shown wattage differs from actual delivered watts | Stored raw setting ×99 W is a calibration **label**, not measured output |
| elekeeper overview lags mode | App overview delay observed approximately five minutes; detailed operating mode view and direct Modbus update sooner |

## 11. Known gaps and highest-priority next work

**P0 — complete proof and safety:**

- Confirm owner has actually installed v0.5.2; **GitHub commits do not install updates**.
- Controlled live testing of `supervised_outside_tou_fallback` with Standby popup; verify final Modbus status, unchanged both schedule groups, and matching elekeeper display. Reverse test Standby→Self-consumption; do not retry ambiguous commands.
- Capture full **successful schedule Save response** plus final elekeeper schedule snapshot; code is functional/offline-tested but not independently field-certified for all 7+7 combinations.
- Test Sat-only and Sun-only bit behavior against the mobile app and no unintended weekday.
- Review standby interactions with mode-switch checks, schedule writes, concurrent external VPP commands, HA restarts, loss of connection, DST and midnight.
- Add persistent operation/journal status and crash-recovery guidance; a simple in-process lock is not a durable transaction.

**P1 — usability and maintenance:**

- **DONE in v0.5.4:** Integrated a read-only **Live energy flow** table and compact power/SOC graphics into the *separate* SAJ TOU Control card using existing Safe Monitor sensors. The original SAJ Energy dashboard and `saj_h2_safe` source remain unchanged. A built-in HA historical line graph is **not yet included**; the graphics show current comparative watts and SOC, not recorded 24-hour trends.
- **Verify on owner's browser** that source sensor values and mobile layout match expectations; absent/unavailable sensors should display "—", never invented zeros.
- Add browser interaction tests (time inputs, weekends, split overnight, one-confirmation popup, Save, fallback selection). CI currently only validates JS syntax.
- Update stale descriptions in `services.yaml`, `config_flow.py`, `docs/SAFETY_AND_ROADMAP.md`, `CHANGELOG.md`. Some are historical and should be marked archived rather than silently rewriting prior evidence.
- Fix any confusing “read-only” UI wording without breaking sensor unique IDs. Preserve older pilot service names only as backwards-compatible aliases until migrations are checked.

**P2 — explicitly requested future capability (not currently shipped):** on-demand charge/discharge with minutes and cancel/watchdog, OCPP EV charging, HVAC coordination, forecast/tariff automated optimisation, optional history visualization.

## 12. Handover instructions for the next developer or AI assistant

1. Read this guide first; read `tou_protocol.py`, `__init__.py`, `schedule_transaction.py`, `supervised_write.py`, `supervised_fallback.py`, `frontend/saj-tou-dynamic-card.js`. Use the archived development diary only when tracing the *historical source* of a mapping or decision.
2. **Inspect actual GitHub main and its CI** before editing; verify whether version numbers have advanced beyond 0.5.2. Do not claim this date/version is current forever.
3. If creating a new UI feature, **do not alter the separate `saj_h2_safe` repo or SAJ Energy**. Reuse its existing HA sensor states as read-only data sources.
4. Preserve exact model/firmware profile assumptions; never guess write register meanings beyond 0x3647/0x365F and known schedule layout.
5. Provide owner one concise copy-paste update command only after CI success; avoid asking previously answered questions.
6. Record whether a feature is coded, simulated, verified by real Modbus, or independently confirmed by elekeeper. They are **not equivalent**.
7. Keep all new user-visible text using **elekeeper** lowercase. Preserve a single confirmation popup for dangerous writes. Distinguish a *standby fallback* from *backup/off-grid operating mode*.
8. After meaningful commits, **update this handover** and entrypoint README; retain all historical facts and unresolved risks.

---

## 13. v0.5.4 combined dashboard: real Live energy flow data contract

The user shared the earlier SAJ Energy **Live energy flow** panel screenshot and explicitly requested those **graphics and 5-column table be combined with the advanced TOU controls**, *after* completing this full handover. Implementation is in `frontend/saj-tou-dynamic-card.js`, and this stays in the **SAJ TOU Control** sidebar; the separate read-only SAJ Energy dashboard is **not** edited.

The new section is **read-only**, above the control panes. It shows:

- A responsive, horizontally scrollable five-column table: **☀️ Solar | 🏠 House | 🔋 Battery | ⚡ Grid | 🔮 Forecast**.
- Rows for current W/kW, generating/using/charging/discharging/import context, SOC + estimated stored kWh, grid export W, today's total solar outlook, forecast remaining today and tomorrow.
- Compact *relative instantaneous-power bars* for Solar, House, Battery magnitude and Grid magnitude. These **are not historical charts**, nor an assertion of actual physical energy route.
- Separate battery SOC progress bar and estimated stored energy.
- Device mode/flow summary and warnings that grid polarity remains provisional and forecasts are estimates.
- Clean "—" placeholders when read-only sensors are missing/unavailable; the chart must never hallucinate measurements.
- Energy value updates refresh **only** the energy section when TOU device config is unchanged; avoid discarding or unfocusing an in-progress time input/local draft.

**Source entity IDs** are grounded in the separate safe monitor's existing `dashboards/saj-energy.yaml`. Defaults:

| Metric | HA entity |
|---|---|
| Solar watts | `sensor.saj_h2_safe_monitor_total_solar_power` |
| House watts | `sensor.saj_h2_safe_monitor_home_consumption` |
| Battery signed watts | `sensor.saj_h2_safe_monitor_battery_power` |
| SOC | `sensor.saj_h2_safe_monitor_battery_state_of_charge` |
| Stored energy estimate | `sensor.saj_h2_safe_monitor_estimated_battery_energy` |
| Grid import provisional | `sensor.saj_h2_safe_monitor_grid_import_direction_unverified` |
| Grid export provisional | `sensor.saj_h2_safe_monitor_grid_export_direction_unverified` |
| Today measured+remaining outlook | `sensor.saj_h2_safe_monitor_today_s_solar_outlook_actual_remaining` |
| Remaining forecast today | `sensor.saj_h2_safe_monitor_solar_forecast_remaining_today` |
| Tomorrow's forecast | `sensor.saj_h2_safe_monitor_tomorrow_s_solar_forecast` |
| Safe monitor mode label | `sensor.saj_h2_safe_monitor_operating_mode` |

**Battery power sign** from read-only monitor: **positive = discharging**, **negative = charging**. Treat near-zero magnitude as idle. Grid sign has not been independently paired at nonzero import/export, so the UI explicitly labels direction as provisional. Forecast numbers are not controls and are subject to weather/model uncertainty.

**Current limitations:** exact default entity IDs may change if user has manually renamed sensors; if optional Safe Monitor sensors are absent, visualize available values and display "—" for others. This feature should remain *optional* and must never prevent TOU controls from loading. A true recorder-backed 24-hour history graph would require its own tested implementation and is not implied by these instantaneous power bars.

## 14. v0.5.4 visual redesign — annotated owner feedback

Owner reviewed the combined energy/TOU screenshot and marked out duplicate headings and the redundant selector, and circled the two separate Mode and Outside-TOU cards with a large **“Join”** annotation. The explicit intent is **a cleaner unified control panel**, not changing Modbus semantics.

Changes to `frontend/saj-tou-dynamic-card.js`:

- The Home Assistant dashboard already has **Time of Use** as a native navigation header. Removed the card's duplicate **Battery time-of-use** heading and **Mode & schedule control** badge. The native HA view title is not manipulated by JS.
- Hid the **Detected TOU device** chooser when only one TOU integration is present; if multiple integrations are detected, a compact **Inverter** selector still appears. Auto device discovery and source entity mapping remain unchanged.
- Replaced the two neighbouring standalone panes with one full-width, rounded **Inverter controls** section. Operating mode and Outside TOU windows appear as aligned **columns within one border**, separated by a subtle internal divider. On narrow screens they stack vertically.
- Improved selected mode-button contrast even while disabled (already active), richer tabular readings and softer spacing, captions, responsive energy bars and saved schedule action emphasis.
- Refined read-only **Live energy** table with larger numerical values, subdued header row, better border rhythm, thin relative power bars, and legible SOC. Did not modify or reconnect `saj_h2_safe` or existing SAJ Energy dashboard.
- Added a clear schedule section title and visually distinguished the primary **Save schedule changes to inverter** button.
- **No Modbus register addresses, service commands, authorization prompts or write paths were changed in this styling release.**

**Verify on the owner's browser:** one configured device should show no redundant chooser, one unified controls panel, readable energy data, responsive stacking on mobile, and unchanged mode/fallback/schedule functions. Existing unsaved drafts, selected statuses, Standby confirmation and stale-readback rules remain in effect.

## 15. v0.5.5 native dashboard title and device selector — owner request

**User request:** In the screenshot the top Home Assistant navigation title said **Time of Use**. Replace that with a device-oriented name such as **SAJ H2 Control**. When more than one SAJ inverter exists, present a chooser in the same general header area, not buried inside the schedule table.

**Implemented:** Existing and newly generated Lovelace views use **SAJ H2 Control** in the native Home Assistant header. Since a custom Lovelace card does **not** have a supported API to inject interactive controls into Home Assistant's global navigation toolbar, the multi-inverter chooser appears as the **first row immediately underneath** that native toolbar, and only when multiple compatible SAJ TOU devices are detected. A single inverter has **no redundant selector**.

**Migration:** The one-off helper `dashboard_title.py` has a pure `migrate_generated_view_title(config)` function. On integration setup the frontend code checks the existing storage dashboard at path `saj-tou-control`, calls `LovelaceStorage.async_load(False)`, and saves a copy with a single view-title change **only** for exact old autogenerated configuration (dashboard title `SAJ TOU Control`; exactly one panel view `tou`; view title `Time of Use`; sole card `custom:saj-tou-dynamic-card`). No additional card, dashboard, sidebar title, entity ID or URL path is modified. If user altered their view title or cards, migration skips it. The migration is idempotent; reruns do not rewrite. New dashboards are created with title `SAJ H2 Control` from the outset. This uses Home Assistant's Lovelace storage API, not direct editing of `.storage` JSON.

**Multi-device selection:** Dynamic card uses `findDevices(hass)` and exact `saj_tou_entry_id` per group, readable HA friendly names, duplicate disambiguation `Device 1/2/...` and a labelled native HTML select. Selecting a different device resets transient success/error messages and keeps per-device local draft records isolated; all backend calls continue passing the correct `entry_id`.

**Tests:** `tests/test_dashboard_title.py` covers one-view title migration, idempotency, invalid configs, preservation of other fields, and refusal to overwrite customized layouts; added to CI. JS syntax checks also run. **Still to verify:** the user's currently installed dashboard must be restarted/reloaded once to see the migration and selection UI. Other older or customized dashboards may require the user to rename the view title manually using Home Assistant's dashboard editor. v0.5.5 introduces no new Modbus writes or hardware risks.

## 16. v0.5.6 visual alignment and release numbering policy

**Owner's specific version policy:** Keep all iterative releases **below v1.0.0**, advancing with small patch numbers (e.g. **0.5.6 → 0.5.7**) instead of jumping to v0.6 or v1 before the project is actually stable. **v1.0.0 is reserved for the final stable version** after on-device verification and sufficient polish. Do not call patch changes “final”.

**Screenshot reference (2026-11-02):** The owner supplied a dark UI screenshot explicitly showing one “Inverter controls” header bar, **Refresh inverter state on the far right of that header**, and two side-by-side cells, Operating mode and Outside TOU windows. Their active device states are inline with each section heading; beneath them are the two mode buttons and fallback dropdown. Their prior v0.5.5 screenshot was less aligned and displayed Refresh underneath mode buttons.

**Implemented in the custom card v0.5.6:**
- Moved the same existing **Refresh inverter state** action into the shared header. The callback still uses the read-only refresh service. Disabled while concurrent inverter commands or another refresh are in progress.
- Made each cell's heading and current device value a single compact horizontal row, which wraps on smaller screens. Both panels remain inside one rounded card with a subtle divider; narrow screens stack.
- Refined section rhythm, muted descriptions, selected-mode contrast, dropdown/button heights, hover/focus-visible treatment, and device state typography. Preserved accent colors through HA CSS variables and small conservative fallbacks.
- Kept existing Standby confirmation, mode and schedule service calls, masks, readback freshness requirements and source-of-truth behaviour unchanged; **this is a UI-only patch**.
- Frontend resource cache-bust version **`/saj-h2-tou/v056/saj-tou-dynamic-card.js`**. Backend manifest v0.5.6.

**Testing/limits:** GitHub CI validates JavaScript syntax and Python tests. The appearance must still be viewed in the owner's actual Home Assistant browser. No simulated test represents a live inverter command. Do not change the user-specified layout in future releases without referring to the screenshot and this requirement.

## 17. v0.5.7 energy UI, dark fallback dropdown, and top data refresh

**Owner screenshots / requests (2026-11-02):** Windows/Brave rendered the native Outside TOU HTML select popup with a white background and poorly contrasted text. The combined Live energy table was too tall and not visually dense enough. User supplied compact reference with battery SOC first, four power bars and the five-column energy table below. Additionally, they explicitly asked for a **REFRESH/RELOAD DATA** icon/button beside the top "Last verified" timestamp.

**Implemented UI:**

- Native fallback `<select>` replaced by an **accessible dark in-card menu**, styled within this card's shadow DOM. The trigger has `aria-haspopup=listbox` and `aria-expanded`; the options have `role=option` and `aria-selected`, plus keyboard Escape and ArrowDown/ArrowUp/focus handling. Selected option and popup theme remain dark regardless of OS-level native dropdown rendering. The same backend `supervised_outside_tou_fallback` is called; selecting Standby continues to show **one** warning popup. Real device state is authoritative; the menu doesn't pretend a write succeeded.
- Live energy reordered to **battery SOC with mode label**, then four **instantaneous power bars** (Solar, Home, Battery magnitude, Grid magnitude), then the five-column **Solar / House / Battery / Grid / Forecast** table. Reduced spacing, simplified read-only forecast disclaimer and removed a repeated grid/mode summary line. Grid table now shows either provisional import or export status instead of always labelling zero watts “Import”; grid power value uses whichever absolute direction is available.
- A compact `⟳ Refresh / reload data` button appears **beside Last verified** at the very top. Existing redundant control-panel refresh button was replaced by a plain panel subtitle to avoid two actions for the same task. The button is disabled while busy or during a write/validation.
- User-triggered refresh is **read-only**. It invokes `saj_h2_control_enhanced.preview_mode_change` for a fresh TOU coordinator read, then calls Home Assistant's built-in `homeassistant.update_entity` on **at most one** representative Safe Monitor live sensor (solar/home/battery/SOC) and **one** forecast sensor. The Safe Monitor uses separate coordinator instances for live Modbus and forecasts. This prevents redundant update requests for every individual monitor sensor and preserves its read-only implementation. No command to change solar, battery or TOU settings is sent by refresh.
- The top status line displays a concise refresh-in-progress/success/partial-failure message, without falsifying the Last verified timestamp. Original readback remains authoritative and changes as updated HA states arrive. Unsaved schedule drafts are not discarded by refreshing.
- CSS remains dark, uses HA theme variables and responsive wrapping. Live data **keeps polling independently**; manual refresh is an extra request, not a replacement for normal updates.

**Safety/test status:** No backend Modbus write semantics, confirmation phrases, writable registers, hardware protections or separate `saj_h2_safe` code changed in this release. GitHub CI checks JS syntax and existing simulated backend tests. **The in-browser popup appearance and actual HA update_entity refresh must be visually/live checked by the owner; CI is not a browser test or a real inverter test.** If update_entity fails, the card reports a partial refresh; do not show a false success.

**Version policy:** Continue only patch increments `0.5.7 → 0.5.8` and reserve `1.0.0` until stable and hardware-verified.

## 18. v0.5.8 minimal header cleanup

Owner explicitly requested removal of the redundant **“● Read-only telemetry”** badge from the top-right of the Live energy section, shown crossed out in their screenshot. The card now renders the Live energy heading and category subtitle without any redundant badge. All numerical readings, source sensors, inverter controls, single-confirmation workflows, refresh action and Modbus write logic remain unchanged. Frontend URL cache-busted to `/saj-h2-tou/v059/saj-tou-dynamic-card.js`. Reserve v1.0.0 for final stability; continue 0.5.x patches.

## 19. v0.5.9 Live energy update cadence caption

Owner asked to show how frequently the live energy readings refresh after reviewing the clean v0.5.8 layout. The Live energy title row now contains a small **↻ Updates ~10 sec (default)** text label (not a separate badge). This reflects the separate safe monitor's `live_scan_interval` default of 10 seconds; the interval may be configured, and solar forecast updates are independent. The label has a tooltip explaining both limitations. This is **display-only**. No polling rates, sensor processing, dashboard refresh action, write controls, or other integrations were altered. Frontend cache URL is `/saj-h2-tou/v059/saj-tou-dynamic-card.js`; release v0.5.9. Browser visual verification remains needed.

## 20. v0.5.10 final screenshot polish and GitHub-only no-YAML distribution

### Owner's explicit requirements

On 2026-11-02 the user supplied two annotated screenshots and requested:

1. In the **Inverter controls** header, remove the meaningless static text **“Live mode · Outside TOU”** and **show actual live values instead**. Both section bodies repeated these same values as **“Device: Self-consumption”**; move them to the unified header for a clear at-a-glance summary.
2. Condense the bottom **Charging & discharging schedules** layout. The two 0/7 cards repeated counts in header and badge, spread their empty state vertically, and showed a large always-on paragraph about validation, weekend bits, midnight, partial writes and approximate power. Shorten the cards, make controls discoverable, and make the warnings less intrusive without concealing risk.
3. Make this a real repo-ready, updateable integration **from GitHub alone, without manual `configuration.yaml`, Lovelace YAML, or JS resources**, with complete install/update instructions and durable developer handover. The independent Safe Monitor and existing **SAJ Energy** dashboard must remain untouched.
4. Preserve the version policy: **0.5.x patch releases until genuinely stable; 1.0.0 reserved for a fully field-verified final version**.

### Completed in v0.5.10

**Live Inverter controls summary.** The card now renders a right-aligned, compact two-value **Operating: [current HA operating mode]** and **Outside TOU: [current HA fallback state]** header, both sourced directly from the integration's latest Modbus-read sensors. The redundant static pill and two separate “Device: …” captions have been removed. The mode buttons and fallback selector remain beneath their respective clear headings in the existing two-column panel. Status values change only as readback states change, not as speculative optimistic writes.

**Condensed schedule section.** Section heading **Charging & discharging** shows a compact “7 slots available per direction” descriptor or **● Unsaved changes** indicator; each charging/discharging panel has a **n/7** count and an **+ Add charging/discharging** button *in its top row*. Removed duplicate “configured on inverter” count badges and empty-state buttons below the text. For empty schedules, only a short **No charging/discharging periods set** line is shown. Saved slots retain all time/day/%/estimated W controls. The footer has **↶ Reload from inverter** on the left and the primary **Save schedule changes to inverter** on the right. A concise line below notes that power W is estimated, that saves verify, and that interrupted writes require manual elekeeper inspection. **Important risks still appear in the actual Save confirmation modal and error responses; no safety check was removed.**

**UI-owned, no-YAML installation.** Repo root now has `hacs.json` (name **SAJ H2 Control Enhanced**), valid one-integration layout, and [`docs/INSTALLATION.md`](docs/INSTALLATION.md). For HA versions supporting HACS/Marketplace custom integration repositories, users add **this exact GitHub repository** and install, then use **Settings → Devices & services → Add integration**. The integration config flow takes an existing read-only monitor source or manually entered Modbus host/port; it automatically registers `saj-tou-dynamic-card.js` via Home Assistant's frontend and creates a standalone **SAJ TOU Control** dashboard with the native **SAJ H2 Control** view title. It does **not** need `configuration.yaml`, custom Lovelace YAML, or a manual frontend JS resource.

**Bundled monitor / HACS constraint (2026-11-02):** All monitor source is included under `bundled_components/saj_h2_safe` in **this repository** and `scripts/install.sh /path/to/config` installs it by default if absent, preserving existing monitor files. Do **not** direct users to the independent monitor repository or mention obsolete `--with-safe-monitor` flag. HACS installs only `custom_components/saj_h2_control_enhanced`, so standard HACS alone does not deploy the bundled monitor on a new system. Recommend the one-command installer for a complete Linux/Docker deployment. Each HA integration domain still needs its own config entry; existing entries are preserved. See `docs/INSTALLATION.md`.

**Further offline installer verification:** `tests/test_install_script.py` runs the actual shell installer against a fake GitHub archive and temporary HA configuration directory. It tests first installation of both components, reinstallation and backup of changed control code, **preservation of an existing Safe Monitor**, exact source folder placement and unchanged `configuration.yaml`. Included in the passed CI run linked above. This is still not a physical HA environment test or an actual inverter read/write test.

**Included one-repo CLI installer.** `scripts/install.sh /path/to/homeassistant/config [--control-only]` downloads **this repository only**, backs up existing controller code under `.saj-h2-backups/` (outside `custom_components/`), and updates control code. By default it also installs bundled `saj_h2_safe` if absent; if present, its code is left untouched. `--control-only` skips monitor installation. Users restart HA and configure Safe Monitor (if needed) and the controller via HA Settings → Devices & services. No YAML edits or second repository needed. Script does not silently create config entries or change inverter settings.

**Corrected new-entry title:** `config_flow.py` no longer creates new control config entries titled **“(read-only)”**; now **SAJ H2 Control Enhanced**. Existing config entry IDs and previously installed sensor unique IDs are not migrated or removed. `__init__.py` / `frontend_setup.py` comments now accurately describe current control behavior.

**CI:** New `tests/test_package_and_ui.py` verifies `hacs.json`, one integration folder, config flow, bundled frontend, versioned URL matching manifest, automatic Lovelace creation, and screenshot-requested concise UI/status content. Workflow now checks this suite and `bash -n scripts/install.sh`. The obsolete “Reject Modbus write implementations” grep, written for an earlier planning-only project and incapable of describing the real supervised write paths, has been retired. The **existing simulated** readback, mode, schedule, fallback and title migration tests continue running. **No CI test connects to the owner's inverter or executes an end-to-end browser/HA session**.

### Remaining limitations (do not call v1 stable yet)

- New v0.5.10 layout still requires screenshot validation on the owner's browser; GitHub JS syntax and packaging tests are not equivalent to a browser visual regression test.
- Tested model/profile is still SAJ **H2-10K-S3-A, control firmware v2.018**; writes are intentionally not universally enabled for arbitrary SAJ models or firmware.
- The first full broad 7+7 schedule write, Standby fallback write and all Sat/Sun individual bit combinations lack complete owner-confirmed live-hardware evidence. Old user screenshots show the app's current saved schedule and some completed operations but are not comprehensive certification. **Never blindly repeat or rollback an ambiguous write.**
- The standalone Live energy graphs require the separate Safe Monitor to expose its existing HA sensors. The new installation guide is self-contained and can bootstrap the monitor code, but **automatic entity/config creation is not promised** for a missing monitor; each integration is configured through HA's normal UI.
- HACS/Marketplace behavior changes between HA releases; `hacs.json` and repo structure follow the current publisher format but cannot guarantee approval in the official catalog. Custom repository support varies by installation. The shell script is the documented fallback and **does not edit HA YAML**.
- Future force-charge timers, OCPP, HVAC automations, 24-hour recorder charts, persistent cross-reboot write journal, and broad hardware compatibility are not yet shipped.

### Next developer checklist

1. Run the complete GitHub CI and verify the manifest tag **0.5.10** matches frontend cache asset **`/saj-h2-tou/v0510/saj-tou-dynamic-card.js`**.
2. Follow **docs/INSTALLATION.md** on a fresh HA test instance using only this repository (with its bundled Safe Monitor). Confirm custom repository installation, Settings → Devices & services config flow and automatic dashboard/card creation **without any YAML edits**.
3. Verify single-device and multi-device headers show the correct **Operating / Outside TOU** values from distinct readbacks. Ensure switching devices never sends a write.
4. Verify empty schedule panels have the add button in their header; edited drafts show a marker; Save still uses one confirmation and does complete preflight/post-write checks.
5. Record actual on-device confirmation for remaining unverified schedule/fallback write combinations and document device firmware and elekeeper evidence before considering v1.0.0.
6. Keep the separate `saj_h2_safe` integration and old SAJ Energy dashboard **unchanged**.

## 21. v0.5.11 — self-contained Safe Monitor bundle and easiest installation

**User requirement (2026-11-02):** No instructions that send users to a second GitHub repository to obtain required Live energy monitoring. **Every required code file must live in `userdc-dev/saj-h2-control-enhanced`** and installation should prominently offer the short copy-paste shell command used for the owner's Kamrui system.

### Authoritative source layout

- `custom_components/saj_h2_control_enhanced/`: existing controller, Modbus TOU services, frontend card, config flow, dashboard registration and settings readback.
- `bundled_components/saj_h2_safe/`: **complete, local snapshot** of the read-only SAJ H2 Safe Monitor: `__init__.py`, `config_flow.py`, `const.py`, `manifest.json`, `sensor.py`, `solar_forecast.py`, `solar_model.py`. This has the same `saj_h2_safe` HA domain, so existing sensor IDs and HA automations remain compatible. Do not rename the domain, and never overwrite already-installed monitor code. This is the actual monitoring/forecast code, not an online link or a placeholder.
- `scripts/install.sh`: downloads **one archive of this controller repository**, copies bundled monitor `bundled_components/saj_h2_safe/` to `custom_components/saj_h2_safe/` **only when missing**, and installs/updates controller `custom_components/saj_h2_control_enhanced/`. Before replacing controller code, backs up old code to `<HA_CONFIG>/.saj-h2-backups/` outside `custom_components/`. `--control-only` is the optional skip-monitor flag; `--with-safe-monitor` is obsolete and must not appear in current instructions. Installer never executes Modbus writes, edits YAML, deletes entities or restarts HA on its own.
- `docs/INSTALLATION.md`: contains both the owner's exact copy-paste command and generic installation instructions. It explains first-time setup of the **two separate HA config entries** (monitor, controller) through Settings → Devices & services, no YAML or JS resources required. Controller auto-creates the dashboard after HA restart and config flow.

### Single command for existing Kamrui deployment

```bash
curl -fL https://raw.githubusercontent.com/userdc-dev/saj-h2-control-enhanced/main/scripts/install.sh -o /tmp/install-saj-h2.sh &&
bash /tmp/install-saj-h2.sh /home/kamrui/compose-files/homeassistant/config &&
docker restart homeassistant
```

For any other installation change the HA config path and use its own HA restart mechanism. Users should review any downloaded script before execution. This installs code from only this GitHub repository; no second GitHub source is fetched at runtime.

### Why keep two HA domains?

Existing `saj_h2_safe` entities already feed the Live energy chart and may be referenced by the owner's other dashboards, energy statistics and automations. Moving their sensor IDs into the controller domain risks breaking that system. **Packaging both from one GitHub source does not require merging them into a single HA config entry.** New users configure each bundled component through HA's UI once; upgrades preserve all existing entities/config entries.

### HACS limitation explained accurately

The root `hacs.json` makes the **controller** installable as a HACS custom Integration repository. HACS normally copies **only one `custom_components/<domain>` integration folder**, not a second independent `bundled_components/` tree. Therefore **HACS-only installation is not a full first-time Live energy installation**; recommend the one-command script above for complete deployments or copying both folders from this repository through supported file management. This is a HACS limitation, not a missing external dependency. No other GitHub repository is needed.

### Regression tests and release policy

- `tests/test_install_script.py`: runs the actual installer offline using **one simulated repository archive**, verifies first install of **both** integrations, preservation of existing Safe Monitor, backup of controller before update, no external repo URL and no change to `configuration.yaml`. It also rejects obsolete `--with-safe-monitor` flag.
- `tests/test_package_and_ui.py`: checks all bundled monitor files, root HACS/main integration layout, frontend version parity and that the installer refers to the bundle rather than a second download.
- CI: Python compile, JS syntax, simulated Modbus write/readback safety, installer shell syntax, and the offline install tests. **These are not proof of live inverter compatibility.**
- Current version is **0.5.14** and frontend cache-bust is `/saj-h2-tou/v0514/saj-tou-dynamic-card.js`. Earlier v0.5.11 packaging release details are preserved above. Reserve **v1.0.0** for completed hardware validation.
- **No changes** to the existing control write services, Modbus register mappings, permissions, confirmation dialogs or the user's current Safe Monitor installation were needed for this packaging release.

**Historical appendix:** The full earlier handover is retained unabridged at [docs/DEVELOPER_HANDOFF_HISTORY_THROUGH_V040.md](docs/DEVELOPER_HANDOFF_HISTORY_THROUGH_V040.md); it contains original 2026-11-01 experiments, paired screenshots, previous mode-control iterations, firmware discovery, dashboard cache fixes, and repeated user feedback. Its early “planning-only” language was true at the time but is no longer a current feature status.

## 2026-12-27 task switch before endpoint activation
Owner switched to Google Photos organization. The announced one-minute zero-output endpoint comparison was NOT started, prepared remotely, or armed. No inverter writes occurred in that investigation turn. New root zero_output_endpoint_trial.py and tests/test_zero_output_endpoint_trial.py are unfinished local work: the first test invocation failed because the copy command used the repository cwd with a root-relative source. Fix the paths and pass tests before considering any later activation. No test worker/watchdog is active; preserve the owner's manual configuration. Public elekeeper web assets were inspected locally without login/device API calls; the site uses server-supplied form metadata and configurable save hooks, but no S3-A apply command was established. Native Brave UI inspection timed out twice; no browser changes were made.

