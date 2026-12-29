# Owner's smart energy goal — recorded 27 December 2026

The owner wants this SAJ integration to become a provider-neutral home energy
controller, easily connected through Home Assistant to Amber, other VPPs, AEMO /
other live and upcoming price sources, future EVs/chargers, and the existing
Panasonic aircon. A motivating case is using genuinely negative retail import
prices to charge or run flexible loads, while coordinating solar, battery,
house demand and grid flows. This is an explicit future product requirement.

The owner subsequently explicitly added **solar curtailment and adjustable solar /
site export limits** as requirements for progressing to proper VPP operation.
Preserve these alongside battery dispatch, not as optional cosmetic extras.

After one-time configuration, ordinary automated decisions must run unattended
without repeated popup confirmations or approval prompts. Routine status should
be understandable and compact. Invalid data, faults and conflicts must halt the
affected commands and expose a machine-readable reason; do not remove firmware
protections or silently retry uncertain commands to achieve a prompt-free flow.

## Preparation implemented

- Versioned API v1 discovery with actual HA registry entity IDs.
- Nine read-only automation entities for action state, planned timing, requested
  duration/delay, restoration and all 14 TOU slot values/enabled flags.
- Existing service actions are callable unattended; manual UI uses the same
  engine and command lock. No provider-specific write path was added.
- Provider-neutral price schema and tested signed unit-conversion helper.
- Capability flags explicitly say price optimizer / external load adapters /
  automatic price dispatch are not installed or enabled.

See [the actual interface](AUTOMATION_INTERFACE.md). The following phases are
planned, **not implemented**, and should not be represented as working support.

## Next phases

**Physical export testing update, 27 December 2026:** four supervised zero/3 kW
trials have now been completed, including a six-minute wait and an alternate
write format. Saved settings reached elekeeper, but actual export remained near
7 kW. Exact restoration succeeded in all cases. This phase is therefore tested
but still uncommissioned; do not enable price automation on those controls.
See [the measured results](SOLAR_EXPORT_LIVE_TEST_2026-12-27.md).

1. **Finish commissioning and ownership.** Complete daytime Max charge, manual
   Stop during a running action, and full-slot overnight hardware tests. Verify
   grid meter sign. Establish one controller owner/lease, manual override,
   expiration, idempotent request IDs and precedence between an external VPP,
   local price optimizer and user commands. Do not let two controllers compete.
   Restarts, provider loss and external app edits must preserve recoverability.
2. **Configure price adapters.** Select actual HA entities / forecast responses
   from Amber or another source, with per-channel units, currency, retail versus
   wholesale basis, region/timezone, interval boundaries, issue time and expiry.
   Use retailer import/export rates for household economics. Distinguish current,
   forecast and settled data, taxes and demand charges. Never assume a negative
   AEMO quote guarantees a negative retail rate or net profit.
3. **Configure flexible loads.** Discover actual existing HA devices before
   selecting commands. An EV adapter needs plugged-in/available state, target
   energy/SOC, departure deadline, charge limit, charger capabilities and current
   limits. A Panasonic climate adapter needs supported modes, comfort temperature
   bounds, occupancy preferences, minimum on/off intervals and manual override.
   Models vary; a generic interface is not automatic support for every car,
   charger or aircon. No car model or HA entity IDs have been chosen yet.
4. **Commission solar curtailment and export control.** Verify documented,
   firmware-supported controls for limiting PV generation (W or %) and limiting
   whole-site export at the grid connection (W), including zero export where
   supported. These differ from the existing battery-only TOU export permission;
   blocking battery export does not prove solar export is blocked. Expose stable
   HA capability/target/effective-limit/owner/status identifiers once commissioned.
   Keep provider requests inside the existing approved installation/export limits;
   never raise or bypass installer/network limits or alter protection/country
   settings. Verify actual grid-meter response, inverter lag, command expiry,
   restoration and behavior with a full battery, changing PV and household load.
   Coordinate PV+battery+loads under one owner; prevent a VPP and local optimizer
   fighting. Define behavior on missing meter data/provider loss and preserve a
   manual override. Negative export prices may warrant reduced solar generation,
   subject to the owner's configured policy. No curtailment/export-limit registers
   or live controls are commissioned by the current preparation release.
5. **Build and evaluate plans.** Coordinate household demand, solar forecast,
   battery reserve, losses/wear, EV deadlines, HVAC comfort and site import/export
   limits. Avoid demand peaks and rapid cycling. Initially show a read-only plan
   with explanations and estimated energy costs; compare with actual outcomes.
   Expose normalized inputs and decisions without overwhelming the main page.
6. **Enable bounded unattended execution.** One-time opt-in chooses controlled
   devices, permitted directions, operating hours, reserve and spending/import
   limits. Then execute approved rules without interactive dialogs. Evaluate
   forecast revisions with a deadband/minimum dwell time. Expire missing/stale
   price/control requests; log reasoned outcomes. Keep a simple Pause automation
   / manual override and an actionable failure state. Do not promise guaranteed
   earnings or fixed battery wattage on normal SAJ pricing TOU.

## Current constraints that persist

- The owner cancelled night Max charge tests because of cost. The existing
  daytime follow-up completed read-only at 10:02 Adelaide on 27 December (battery
  100%, no charge action) and was deleted. No new test is scheduled. This future
  goal does not authorize immediate unattended paid operation or a paid grid
  charge test without new scope.
- No vendor credentials, EV or climate entity mappings have been requested or
  selected, and no price/provider subscription has been configured.
- Keep installed Safe Monitor, Recorder, user dashboards, historical learning,
  existing entity unique IDs and battery/grid protections intact.
- Preserve the compact Control UI and default Historic Data series selection.
  Normal automation is separate from manual browser confirmations.
