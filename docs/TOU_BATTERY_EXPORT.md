# Battery export during TOU — v0.5.32

The Control page now displays **Battery export during TOU: Allowed / Blocked**
from the inverter, with a confirmed button to change that permission. Saving
schedules never silently changes it. A saved discharge period and TOU operating
mode alone do not grant battery-to-grid export permission.

The SAJ H2 communication protocol dated 2 December 2022 identifies `0x3660`
(`TimeBatdischar`) as permission for battery discharge **to the grid** during TOU:
0 blocks it, 1 allows it. The Chinese description on printed page 46 is clearer
than the English translation on printed page 56. Source: [SAJ protocol PDF,
shared on Photovoltaikforum](https://www.photovoltaikforum.com/core/file-download/438403/).
That document is for the H2 S2 family. Field evidence for this owner's
H2-10K-S3-A / v2.018 is separate; do not assume universal compatibility.

## Explicit control and verification

`supervised_tou_battery_export` shares the command lock with existing supervised
controls and schedule saves. It requires the exact hardware profile, opposite
current permission, current mode, fallback and complete active schedule baseline,
plus target-specific authorization. Two full raw snapshots must agree before one
FC06 attempt. Readback verifies the changed permission and unchanged mode,
fallback and every raw schedule word, including disabled slots. There is no retry
or automatic rollback after an uncertain result.
The live raw identity (`0x8F00`: 91, 9900, 0) and main/control firmware
(`0x8F17`: 5042, 2018) must also match the commissioned device. The full firmware
readback must remain unchanged; valid caller-supplied profile strings alone are
insufficient.

The button is disabled for unknown/stale readback, unsaved schedules or another
command in progress. Cancel sends no command. The UI reports permission only
from HA readback, with no optimistic state change. Devices without this optional
read retain ordinary schedule monitoring; their export control stays unavailable.

This does not change SOC reserve, BMS protections, power caps or inverter export
limits. Existing limits and available solar/load affect actual battery watts.
The configured schedule percentage does not guarantee delivered battery power.

### Grid target versus battery-only power

The owner correctly challenged whether a 4,950 W setting meant 4,950 W from the
battery alone. The live pricing-mode test showed grid export near 4,950 W while
battery contribution changed with PV and house demand. This is not a fixed
battery-watt control, and enabling `0x3660` does not convert it into one.

The [SAJ configuration guide, pages 42–43](https://it.saj-electric.com/hubfs/Guides%20and%20Manuals/HS3/H2_HS2_HS3_AS2_AS3_Configuration_Instructions_V1.0_en.pdf#page=42)
distinguishes TOU pricing (grid import/export) from TOU (BMS), which controls
battery power. Availability and register mapping of the latter on this exact
v2.018 device remain unverified. The owner initially saw normal pricing mode and
then noted that BMS might be under Advanced settings; do not conclude it is absent.
No unsupported mode or automatic solar/load compensation is introduced.

v0.5.33 relabels the dashboard controls **Grid import target (TOU)** and **Grid
export target (TOU)**, including saved watts and accessible slider descriptions.
This corrects the misleading implication that the displayed setting is battery
power. A supported battery-only controller is still an outstanding requirement.
The owner subsequently checked the app: the working modes listed are
Self-consumption, Time-of-use, Backup and Off-grid. Advanced Modbus/Bluetooth
settings did not reveal a confirmed BMS TOU option. Do not map Backup/Off-grid to
battery-only dispatch or guess another numeric mode.

### Response speed

The six-minute test windows are adjacent; there is no five-minute break between
them. No five-minute cooldown was found in the live mode/schedule write paths.
Normal mode confirmation previously waited two seconds before its first read.
v0.5.33 checks immediately after acknowledgement, then waits two seconds only
between additional read-only checks if needed. Exactly one FC06 attempt remains.
It returns measured command acknowledgement and overall settings verification
durations. The dashboard labels this as settings verification, not battery motion.

The existing one-second pacing and full verification for each multi-word schedule
transaction remain. BMS limits, inverter behaviour and telemetry caching cannot
be removed by shortening a software wait. The owner's approximately five-minute
app delay remains relevant when comparing cloud display to local observations.

Allow at least **five minutes** after changing settings before concluding that
the inverter/app has not responded, following the owner's observed app delay.
Saved-value readback and electrical response are separate checks. The follow-up
field test uses six-minute windows.

## Field evidence, 26 December 2026

- Before installing: permission double-read 0; mode 0, fallback 1, no charge
  periods and Friday discharge slot 1, 20:15–20:20, raw 100%.
- Controller-only v0.5.32 update passed HA configuration validation and restarted.
  All 15 services and 67 selectors validated in the installed HA runtime.
- At 17:22 local time, the actual dashboard confirmation changed permission 0→1.
  Fresh readback displayed **Allowed**, verifying preserved schedules and mode.
- A complete 7+7 six-minute matrix ran 17:40–19:04, using day masks
  33, 42, 52, 96, 53, 106 and 127 in both directions, raw 50. All fourteen
  windows were sampled and the configured matrix stayed correct before the
  separately planned mask-53 recheck. There were three read errors; no sampled
  fault words or protection/power-limit changes were observed.
- At 18:24 local, a supplementary FC03 read of the documented BMS limit words
  `0xA036–0xA037` returned `[300, 0]` (30.0 A discharge limit, 0.0 A charge limit
  under the referenced protocol). Battery SOC reported 99%; charge periods were
  still near idle. This provides a separate reason not to certify charging from
  the schedule readback alone. These limits were only read, never changed.

| Slot | Discharge window | Peak battery discharge W | Charge window | Charging evidence |
| --- | --- | ---: | --- | --- |
| 1 | 17:40–17:46 | 547 | 17:46–17:52 | Near idle, SOC 100% |
| 2 | 17:52–17:58 | 1,247 | 17:58–18:04 | Near idle, SOC 100% |
| 3 | 18:04–18:10 | 1,805 | 18:10–18:16 | Near idle, SOC 100% |
| 4 | 18:16–18:22 | 2,289 | 18:22–18:28 | Near idle, SOC 99% |
| 5 | 18:28–18:34 | 2,822 | 18:34–18:40 | No substantial charge, SOC 98% |
| 6 | 18:40–18:46 | 3,213 | 18:46–18:52 | Actual charging, up to 7,041 W |
| 7 | 18:52–18:58 | 2,604 | 18:58–19:04 | Actual charging, up to 6,789 W |

Grid export during discharge tracked approximately 4.95 kW; battery contribution
rose as solar declined. Slot 7 discharge intentionally included mode 0/1 response
comparisons, so its peak is not from an uninterrupted six-minute run.

C5 still had no substantial charging despite a later 24.7 A BMS charge allowance;
SOC alone does not explain all idle windows. To specifically retest multiple days,
C7 was changed from Every day to **Mon/Wed/Fri/Sat (53)** and extended to 19:08.
Twelve recheck samples showed sustained **6,676–6,781 W battery charging**, with
the exact intended configuration. This reproduces successful charging with a
multi-day selection; no packed-weekday failure was demonstrated. Other calendar
days, including Sunday, were not physically executed, and all seven charging
positions are not independently electrically certified from this full-SOC test.

Afterwards mode 0, fallback 1, zero enabled charging periods and the original
Friday 20:15–20:20/raw-100 discharge period were restored and verified. Permission
was explicitly tested Allowed→Blocked→Allowed and final readback confirmed Allowed.
Inactive stale test words remain disabled; they do not indicate active test periods.
The later VPP action engine restores even those inactive raw words to its own saved
baseline. See [live VPP actions](VPP_LIVE_ACTIONS.md) for that separate test.

Offline validation: 188 Python tests discovered, 186 passed and two POSIX-only
installer tests skipped on Windows; Node frontend smoke and syntax checks passed.
Actual Chrome fixtures at 360 and 1450 px passed, including 7+7 day selections,
confirmation cancellation and disabling the permission button for unsaved drafts.
