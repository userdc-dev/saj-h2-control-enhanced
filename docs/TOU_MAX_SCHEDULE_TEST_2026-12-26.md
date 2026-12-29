# Maximum TOU schedule test — 26 December 2026

Owner requested an actual full-capacity test: seven charge and seven discharge
periods, multiple selected weekdays, and observation of every period. Times below
are Australia/Adelaide. This report separates saved settings from electrical response.

**Later follow-up:** the owner reported approximately five minutes of app delay.
The initial short windows below are insufficient to rule out delayed electrical
response. Primary SAJ protocol evidence subsequently clarified `0x3660` as TOU
battery-to-grid permission, and an explicit guarded control was added in v0.5.32.
See [the subsequent permission fix and longer test](TOU_BATTERY_EXPORT.md).
The historical observations below remain unchanged.

## Setup and verified writes

- Fresh backup of controller code, existing monitor, HA storage/configuration and
  complete raw TOU blocks was created on the owner's HA host before any writes.
- Starting readback: mode 0 (Self-consumption), fallback 1 (Self-consumption),
  no enabled charge periods, discharge slot 1 Friday 20:15–20:20 at raw 100%.
- The existing HA `plan_schedules` returned 44 changed registers. The existing
  `apply_schedules` service, under the shared HA command lock, successfully wrote
  and double-read all 44 words. Both enabled-slot masks were 127; mode and fallback
  were unchanged. No direct ad-hoc Modbus writes were used.
- The existing supervised mode service switched 0→1 and verified unchanged schedules.
- At full 7+7 capacity, the actual dashboard added Sunday to charge slot 1 and Tuesday
  to discharge slot 1, then saved successfully. Independent full double-read confirmed
  masks 97 and 35 respectively, with the other twelve slots unchanged.
- Restored those two test masks to 33 using the guarded HA schedule service. Its
  response verified two schedule writes plus mode pause/restore (four writes total),
  unchanged fallback and both masks 127. This tests schedule editing while TOU is active.
- A separate read-only monitor double-reads the complete schedule configuration and
  samples battery watts/current/SOC/temperature, PV, house and grid about every 21 seconds.
  It checks all fourteen time/day/power settings against the planned matrix.

| Slot | Discharge | Charge | Weekdays | Raw day mask |
| --- | --- | --- | --- | --- |
| 1 | 12:25–12:27 | 12:27–12:29 | Mon, Sat | 33 |
| 2 | 12:29–12:31 | 12:31–12:33 | Tue, Thu, Sat | 42 |
| 3 | 12:33–12:35 | 12:35–12:37 | Wed, Fri, Sat | 52 |
| 4 | 12:37–12:39 | 12:39–12:41 | Sat, Sun | 96 |
| 5 | 12:41–12:43 | 12:43–12:45 | Mon, Wed, Fri, Sat | 53 |
| 6 | 12:45–12:47 | 12:47–12:49 | Tue, Thu, Sat, Sun | 106 |
| 7 | 12:49–12:51 | 12:51–12:53 | Every day | 127 |

Each period uses raw 50% (4,950 W calibrated display setting, not a promise of
delivered power). The battery started at 100% SOC under approximately 10 kW of solar.
Discharge runs before charge in each pair to create battery headroom.

## Offline regression evidence

- Python: 175 tests discovered, 173 passed, two POSIX-only installer cases skipped
  on Windows. The added tests execute saves for all 127 non-empty weekday masks in
  both directions, and fill/edit/remove/re-save all 7+7 slots with TOU pause/restore.
- Actual Chrome DOM/CSS fixture at 360 and 1450 px passed: all fourteen rows, exact
  multi-day checkbox selections, blocked eighth slot, full payload with preserved
  expected baseline, unchanged opposite-direction days and draft retention on navigation.
- Existing frontend Node smoke and JS syntax checks passed.
- The installed `schedule_transaction.py` and `tou_protocol.py` match the local
  tested versions after normalizing Windows line endings. The installed frontend
  differs from the current local working copy, so its exact file was copied read-only
  and tested separately: the same 360/1450 px browser matrix passed against it too.
- These simulated checks do not establish inverter electrical operation.

## Electrical response and cleanup

The main 12:25–12:53 matrix is complete. All fourteen windows have 5–6 observed
samples each (78 samples total). Every sampled window retained the exact planned
settings, mode 1 and fallback 1. Battery SOC remained 100%; measured battery power
was between **−80 and −31 W** (near idle/trickle charging), with no demonstrated
scheduled discharge or substantial charge. Stored masks and calculated active
periods are not proof of electrical execution.

| Slot | Discharge samples | Battery W range | Charge samples | Battery W range |
| --- | --- | --- | --- | --- |
| 1 | 5 | −64 to −52 | 6 | −57 to −38 |
| 2 | 6 | −69 to −46 | 6 | −79 to −44 |
| 3 | 5 | −74 to −46 | 5 | −66 to −38 |
| 4 | 6 | −67 to −54 | 6 | −64 to −43 |
| 5 | 5 | −72 to −53 | 6 | −77 to −46 |
| 6 | 5 | −68 to −31 | 6 | −80 to −43 |
| 7 | 6 | −64 to −40 | 5 | −70 to −43 |

This demonstrates full-capacity saving/readback, not successful battery cycling.
The full battery, substantial concurrent PV, possible grid-power target semantics
and short windows limit the electrical conclusion. It does not establish a
weekday-encoding defect, and other calendar weekdays were not physically run.

There was a repeatable **PV/grid power-flow response**, despite the idle battery:
PV power fell from the first to last sample in every discharge window and rose
in every subsequent charge window. Signed grid power generally followed that
pattern; house load changed substantially during slots 6–7. These are measured
first/last differences, not weather-normalized causal estimates.

| Slot | PV change during discharge (W) | PV change during charge (W) |
| --- | --- | --- |
| 1 | −2,317 | +2,909 |
| 2 | −2,636 | +3,281 |
| 3 | −2,462 | +2,947 |
| 4 | −3,049 | +2,830 |
| 5 | −2,447 | +3,150 |
| 6 | −1,437 | +1,541 |
| 7 | −2,098 | +1,354 |

This pattern is consistent with the pricing TOU controlling grid power while
available PV covers the target. It supports investigating power-setting semantics
and PV/AC headroom before blaming weekday selection. It does not establish that
every selected weekday will execute correctly, or that the battery can deliver
the displayed setpoint independently of PV, load and inverter limits.

Read-only supplemental checks during the test:

- Device clock registers `0x4000–0x4003` show the correct date and local minute,
  approximately 20–30 seconds behind the HA observation timestamp (the communication
  module may cache readings). Later samples include the device clock and classify
  windows against it. There is no demonstrated hours/day offset.
- `0x4004=2`; all six fault words `0x4005–0x400A` read zero.
- `0x4022=1` agrees with configured mode `0x3647=1`.
- Existing SOC settings read 15% on-grid floor, 10% off-grid floor and 100% charge
  ceiling. Existing four power limits `0x364D–0x3650` all read 1100. These were
  inspected only, never changed.
- During weekend-only discharge slot 4, the raw command/status words beginning at
  `0x4022` were `[1, 0, 0, 0, 0, 512]`. Raw `0x3660` was 0. Community documentation
  labels this last register a TOU battery-discharge permission, but its exact
  semantics on this firmware have not been paired with elekeeper. It must not be
  changed based solely on that label.

SAJ's current [configuration guide, page 42](https://it.saj-electric.com/hubfs/Guides%20and%20Manuals/HS3/H2_HS2_HS3_AS2_AS3_Configuration_Instructions_V1.0_en.pdf#page=42)
distinguishes TOU pricing grid import/export power from a separate BMS TOU mode.
That distinction is a diagnostic hypothesis for this older firmware, not proof
of its operating algorithm. The [community register overview](https://github.com/stanus74/home-assistant-saj-h2-modbus/blob/main/register_overview.md)
supplied supplemental read-only register labels; no new writable register was added.

After the main matrix, a longer every-day control pair was saved in slot 7:
discharge 12:55–13:01 at the previously paired raw 100%, followed by charge
13:01–13:07 at raw 50%. Other six slots remain saved, already expired today.
The existing HA plan returned five changed words; apply verified five schedule
writes plus TOU pause/restore (seven writes total), unchanged fallback and both
slot masks 127. This checks a higher discharge setting and gives more time than the two-minute
matrix; prior owner observations mention possible five-minute propagation.
The longer pair is complete: **17 samples per window**, with all settings unchanged.
Battery watts were −15 to −9 W during discharge and −67 to −35 W during charge;
SOC remained 100%. PV stayed near 10 kW. No meaningful battery cycling was
demonstrated by this longer control either. Across the main and extended tests,
there are 112 window-classified observations; none showed positive battery discharge.

## Verified cleanup and conclusion

After the final post-window read at 13:08, the existing HA supervised service
verified mode 1→0 with schedules/fallback unchanged. A fresh full-schedule plan
then proposed five words: original discharge slot 1 start/end/day-power and both
enable masks. Apply verified all five writes in mode 0, with unchanged fallback.
An independent complete double-read and the live dashboard both confirmed:

- Operating mode 0: Self-consumption.
- Outside fallback 1: Self-consumption.
- Charge mask 0: no enabled charging periods.
- Discharge mask 1: only the original Friday 20:15–20:20, raw 100% period.
- The inspected SOC settings remain 15/10/100, four power limits remain 1100,
  and `0x3660` remains 0. Six inverter fault words remain zero.

**Disabled slot words retain test data**, as this integration normally preserves
inactive registers. The original **enabled schedules, mode and fallback** are
restored; this is not a byte-for-byte restoration of every inactive word. No test
period remains enabled, and both temporary read-only monitoring processes ended.
The original full raw backup remains available on the owner's HA host.

No dropped weekday selection or full-capacity save/readback fault was reproduced
in this run. Every pair showed the described PV/grid response, but actual battery
energy cycling and execution on other calendar weekdays are **not certified**.
No inverter control code was deployed, no new writable register was introduced,
and no SOC, BMS, export-limit, backup/off-grid or other protection setting was changed.
