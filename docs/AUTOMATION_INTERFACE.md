# Automation interface v1

This is the stable preparation layer for future Amber/other VPP, electricity
price, EV and Panasonic aircon integrations. It does not connect a provider,
install an optimizer or start any automated battery/appliance commands.

## Discover the actual IDs

Call this read-only Home Assistant action from a script/automation:

```yaml
action: saj_h2_control_enhanced.get_automation_interface
data: {}  # Supply entry_id when more than one SAJ control entry is loaded.
response_variable: saj_interface
```

The response contains `api_version: 1`, the control `entry_id`, actual registry
entity IDs, action names/parameters, cached settings and capabilities. It performs
no refresh, networking or writes. Check `current_settings.verified_at`; a null
`current_settings` means live readback failed. Start commands perform their own
fresh checks. A missing registry entity has an ID of null. A disabled registered
entity may still have an ID but no available HA state; consumers must check it.

Use returned IDs, not a guessed `sensor.saj_...` name. Home Assistant lets owners
rename entity IDs. Existing unique IDs and readback entities are preserved.

| New automation role | State / meaning |
| --- | --- |
| `interface` | `v1`; points to the discovery action |
| `action_status` | Durable engine state: idle, waiting, arming, scheduled, running, stopping, recovering, review, completed, stopped, stopped_with_changes, unavailable |
| `action_direction` | charge / discharge / none; may describe the last action |
| `action_start` | Planned start timestamp, timezone aware |
| `action_end` | Planned end timestamp, timezone aware |
| `action_duration` | Requested run duration in whole minutes |
| `action_delay` | Requested start delay in whole minutes |
| `restoration_status` | pending / restored / external_changes_kept / needs_attention / not_started / completed_recorded / stopped_recorded / idle / unavailable |
| `tou_settings` | Total enabled rows; attributes contain all seven slots in each direction |
| `export_control` | Last inspection: not_verified / readable_unverified / unavailable; no live limit control |

Unique IDs are `<control_entry_id>_automation_<role>`. These are stable across
patch versions, not a promise across deletion/recreation of the integration.
All include `saj_automation_api_version`, `saj_automation_role` and
`saj_tou_entry_id` attributes. The TOU sensor includes numeric power percentages,
enabled flags/masks, weekdays, times, mode and battery-export permission. Disabled
slots may retain old or invalid raw settings; do not execute them as active rows.

These are read-only state entities. Timing/TOU changes use the existing action
services; no independent number/time entity writes were introduced. Complete
schedule changes are planned, freshly checked and applied as one logical update
through `plan_schedules` / `apply_schedules`. See `services.yaml` for their fields.
This avoids competing per-field controllers creating partially configured cycles.

Action timing is planned, not a measurement of battery power. The action-status
attributes also expose measured-clock-adjusted `active_utc` / `cleanup_utc`.
Read actual signed battery watts separately. Journal state remains visible when
readback fails, with `readback_available: false`; it does not make stale settings
fresh. An untrusted journal becomes review / needs_attention.

`restored` requires `exact_restoration: true`. `completed_recorded` is an older
completed journal without that new flag; no new verification is invented.
`external_changes_kept` is explicitly a partial restore. Check action state and
restoration together, not one timestamp or status word alone.

## Commands and unattended operation

Existing commands are `start_vpp_action`, `stop_vpp_action`, full schedule plan /
apply, mode, outside-TOU and battery-export actions. Discovery lists their exact
service identifiers; `services.yaml` defines authoritative fields. Services
requiring responses need a `response_variable` in an HA automation/script.

Automation calls do not open browser confirmation dialogs. The start action's
static `confirmation` field records configured authorization; it is supplied by
the automation, not a new human approval on every run. Manual dashboard dialogs
remain. Faults/stale reads/conflicts still return an error instead of retrying or
silently overriding limits. No provider or price automation is enabled by this
release. Future one-time configuration chooses scope, priorities and limits.

The temporary-action engine serializes commands with manual controls, journals
the complete baseline, supports bounded 1–1440-minute runs and 0–1440-minute
delays, and restores original settings. Now starts at a whole inverter minute.
Crossing midnight pauses for one minute. HA must remain online for cleanup; an
uncleared weekly row can repeat. Normal TOU sets a **grid** target, not fixed
battery watts. Protection/SOC/BMS/grid settings are not optimization controls.

## Price adapter contract (preparation; no feed is connected)

Adapters must identify `source`, `basis` (retail / wholesale), currency, explicit
unit, interval start/end with timezone, issue time and current/forecast kind.
Import cost and export revenue are separate channels. All quotes normalize to
AUD/kWh; `normalize_price` supports signed AUD/kWh, c/kWh and AUD/MWh without
changing wholesale into retail or adding fees. Missing is never treated as zero.

Negative import means an energy credit before excluded charges. Negative export
means a cost to export. Forecasts are not actual settled/current prices. Future
dispatch requires fresh data covering the requested interval, known tariff
coverage/taxes/fees, separate demand-charge treatment and verified grid polarity.
Stale or missing prices must not start new price-based dispatch.

The official [Amber HA integration](https://www.home-assistant.io/integrations/amberelectric/)
already exposes channels and a forecast action; an adapter can consume those
entities/responses. [Amber's price components](https://help.amber.com.au/hc/en-us/articles/360045697631-What-do-the-prices-shown-in-my-app-include)
include costs beyond the AEMO energy quote and exclude some demand charges.
[AEMO pre-dispatch](https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/market-management-system-mms-data/pre-dispatch)
distinguishes forecast intervals/products and quotes excluding GST. Provider
access and permitted data use must be configured for the actual adapter.

Future development and the owner's intent are recorded in
[the smart energy roadmap](SMART_ENERGY_ROADMAP.md).

## Explicit future requirement: solar curtailment and export limits

The owner added PV curtailment and adjustable whole-site/solar export limits to
the VPP roadmap. They require separate supported controls and stable HA capability,
target, effective-limit, expiry and ownership identifiers after hardware
commissioning. The additive `inspect_export_control` action double-reads candidate
registers on request, and the `export_control` role exposes the last result.
See [the actual findings and limits](SOLAR_EXPORT_PREPARATION.md). API v1 does not currently expose a working PV-curtailment or
dynamic site-export-limit action. Missing capability is not implicit support.

The existing `set_tou_battery_export` action only controls battery export during
TOU. It does not implement solar curtailment or whole-site zero export. Likewise
normal TOU's grid power target must not be advertised as a verified dynamic export
cap. Future requests must stay within the installation/network's approved limits,
use a verified meter, and coordinate with battery/loads under a single controller.
No protective/grid settings should be repurposed or guessed for this feature.
