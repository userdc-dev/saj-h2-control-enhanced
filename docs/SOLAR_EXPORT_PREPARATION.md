# Solar/export control preparation — 27 December 2026

The HA interface includes on-demand readback, a stable status entity and an
inspection action. **No working general PV-curtailment/export actuator is
enabled in HA.** Subsequent owner-authorized isolated physical trials have now
written the candidate export words: zero and 3 kW settings reached the app but
did not reduce actual export in the completed FC06 tests. See
[the live test report and restoration evidence](SOLAR_EXPORT_LIVE_TEST_2026-12-27.md).

## What the sources establish

The [manufacturer's H2-(5K-10K)-S3-(A) AU manual](https://au.saj-electric.com/hubfs/Guides%20and%20Manuals/H2/H2-(5K-10K)-S3-A/H2-(5K-10K)-S3-A_User_Manual_en_AUS.pdf#page=27),
section 6.4.2(d), PDF page 27 / printed pages 47–48, identifies a separate export
limitation setting. That supports investigating export control on this family;
it does not specify this firmware's Modbus write scaling or prove its response.

The [older S3 AU manual](https://au-img.saj-electric.com/file/30302834_H2-%285K-10K%29-S3%20User%20Manual_en_AU_V2.1-20240314052916177.pdf#page=29)
separates export limiting at the grid from limiting inverter generation. Neither
should be confused with the battery-only TOU export permission at `0x3660`.

The previously obtained SAJ H2 protocol (2 December 2022, H2 S2 family; local
`reference-docs/saj-h2-protocol-2022.pdf` in the parent workspace), printed Chinese
45–46 / English 55–56, identifies candidate words:

| Address | Documented candidate meaning | Current interpretation |
| --- | --- | --- |
| `0x365A` | Anti-reflux power limit | Raw only; watts conversion unverified |
| `0x365B` | Anti-reflux current limit | Raw only; not used as a current target |
| `0x365C` | Mode: 0 disabled, 1 total power, 2 phase current, 3 phase power | Documentary mapping, not field-commissioned |

The older protocol's power scale must not be transferred blindly to the installed
H2-10K-S3-A / control v2.018. Do not interpret raw 1100 as 1100 W, 11 kW or a
particular percentage without paired verification. No direct PV-generation-limit
register was identified/commissioned in this work. No broad register scan occurred.

## Actual hardware evidence

At 2026-12-27 01:37:34 UTC (12:07 Adelaide), two FC03 reads returned
`[1100, 0, 0]` for `0x365A..0x365C`. Profile identity was `[91,9900,0]`, firmware
`[5042,2018,65535,2100,1001,1001]`. The complete raw TOU/profile before and after
matched. The final zero agrees with the older document's disabled-mode code;
this does not field-verify a working cap. No power/export/PV setting was written.
Parent evidence: `live-export-raw-inspection-2026-12-27.json`.

The owner then viewed elekeeper's current Export Limitation Settings and reported
**turned off**. This pairs raw mode 0 with the app's off state on this device.
No value/type/units were supplied, so active-mode behavior and watts scaling are
still unverified. The owner was not asked to enable the setting.

## Installed interface

Use `saj_h2_control_enhanced.inspect_export_control` with optional `entry_id`
(required to select one of multiple inverters), capturing its response. This
on-demand action shares the command lock, verifies the commissioned profile,
double-reads the three candidate words and verifies unchanged complete TOU/profile
snapshots. It contains no write or retry path and adds no automatic polling.

The stable role `export_control`, unique ID `<entry_id>_automation_export_control`,
is exposed as **Solar export control readiness**. This is additive to the prior
nine entities; their unique IDs remain unchanged. Readiness states:

- `not_verified`: no inspection result this HA process.
- `readable_unverified`: a consistent candidate read succeeded, but control
  semantics/units are not commissioned.
- `unavailable`: the last attempted inspection failed.

Attributes retain the timestamp and raw report. This is the **last inspection**,
not continuous live polling. It resets after HA restart, and a failed new request
does not leave an older success masquerading as a current inspection. Discovery
includes the inspection action, last result and explicit false capabilities for
`site_export_limit_control` and `pv_curtailment_control`. `export_limit_w` remains
null; readable does not mean writable. No new dashboard control was added.

## Original inspection-stage gates (superseded by the bounded trials above)

1. Read the current elekeeper Bluetooth/local Export Limitation page without
   saving: enabled/off, selected type, displayed value and units. Compare it to
   this exact device's repeated readback. A view-only question was sent to the
   owner, who confirmed only turned off. Do not assume the other fields or
   change their settings to create evidence.
2. Obtain an applicable S3-A/v2.018 control/register definition or sufficiently
   explicit paired manufacturer evidence for units, limits and command behavior.
   The existing power/phase limits and approved site cap must be known separately.
3. Prepare a bounded, owner-visible commissioning plan: fresh baseline, correct
   meter sign, high PV with full battery, low PV/load changes, restricted target
   inside approved limits, actual meter/PV/battery response, exact restoration,
   timeouts and competing-controller handling. A read-only status or consistent
   raw number is not a passed power-response test.
4. Keep grid/protection/country/BMS settings unchanged. Do not select unsupported
   modes, guess units, enable export-limitation mode or lower solar production as
   part of this inspection step. Physical tests need separate verified scope.

The subsequent owner explicitly authorized testing and supplied paired screenshots:
mode 1 / target raw 0 shows All Day On / Total Power / 0 W; raw 303 shows
3000 W. Soft export limit is selected and timed export limitation is Off.
The map therefore has app confirmation at these settings, but physical limiting
has not passed. Do not leave the old statement "no export write has happened"
as the current status, and do not mistake these app pairings for commissioning.

The daytime charge assessment remains separate: it found SOC 100% and no charge
test was run. Its completed follow-up was deleted; no new test is scheduled.
