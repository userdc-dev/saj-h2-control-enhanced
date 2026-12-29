# Hard export comparison — preparation and subsequent tests

**Subsequent owner action:** the owner enabled the all-day setting at **5,000 W**,
first reporting the third Soft/Hard generation option and then **Hard export
limit**. This supersedes the pending phone step below. The controller observed
0x365A..C = **[505,0,1]**. The separate lower selector has no identified register;
whether Hard remained selected after its separate Save/reopen is still awaiting
confirmation. Do not describe this as a confirmed saved-Hard firmware test.

A supervised observation adopted this already-active owner setting without an
activation write. It restored export **Off [1100,0,0]** and verified unchanged
TOU/profile/protection settings and healthy generation. One telemetry timeout
ended the observation shortly before its deadline; cleanup succeeded and the
host watchdog subsequently returned zero. Solar remained around 10.2 kW while
household demand rose toward 6 kW, naturally bringing export below 5 kW. That
drop does **not** demonstrate curtailment. No inverter trip was observed.

A separate bounded test of documented functional 0x3650 is recorded in the
subsequent test report. These commissioning scripts remain isolated from HA
services; installed integration is still v0.5.47. Never infer that a writable
register is physically effective from acknowledgement/readback alone.

The owner subsequently explicitly asked to make curtailment work and **test hard
limits**. This authorizes a bounded hard-export comparison; the earlier note
not to change to Hard as an unasked workaround is historical. It does not
authorize arbitrary register guesses, protection/country changes, paid grid
Max charge, or leaving a hard limit active indefinitely.

No hard-limit setting has been changed by the assistant so far. The four prior
Soft trials are complete and restored. Current installed HA remains v0.5.47.

## Findings before asking for the phone step

- The owner's app shows a separate Soft/Hard selector and Save button.
- SAJ's [H2 S3 manual](https://downloads.osw.energy/au/downloads/2143/docs/SAJ%20Installation%20Manual%20-%20SAJ-H2-S3.pdf#page=29)
  describes choosing this control in the app, but supplies no Modbus address.
- The available 2022 H2 register map and inspected public H2 integrations map
  0x365A/B/C but do not identify the separate Hard/Soft selector. No address or
  bit has therefore been guessed for it.
- SAJ's [HS5 manual](https://www.saj-electric.com/hubfs/Guides%20and%20Manuals/HS5/HS5-T/EK90_HS5-%288K-20K%29-T3-X_User_Manual_V0_en.pdf#page=41)
  describes hardware-assisted limiting that can enter standby and restart.
  This is a different product family: its numerical trip/restart timings are
  **not verified for this H2/control 2018**. Do not mistake an inverter trip for
  successful smooth 3 kW regulation.
- An actual relevant HA registry inspection found only read-only export/grid
  sensors and the readiness entity; no existing writable Hard/Soft control.
- Native app inventory found no connected phone-control app. It is not possible
  to tap this phone-only selector with current tools. No unrelated desktop app
  was opened or modified. Plugin discovery found no relevant SAJ/elekeeper
  control connector; no plugin was installed or suggested.

## Concrete read-only capture, prepared 15:01 Adelaide

Remote directory:
`/config/.saj-h2-backups/hard-selector-inspection-20261227T043059Z`.

`baseline.json` was saved at 04:31:04 UTC / 15:01:04 Adelaide. Export block
**[1100,0,0]**, running state 2, all eight fault words zero, SOC 100%, battery
-52 W, PV 10088 W, load 2475 W, grid -7575 W. Full TOU/profile snapshot retained.

`hard_export_observer.py` reads only the documented fixed settings page
**0x3644..0x367C (57 words)** and named telemetry blocks. It captures a consistent
double-read page between unchanged full commissioned-profile snapshots. It is
not a broad address sweep and has no Modbus write method. A ten-minute detached
read-only observer logs timestamps, exact changed addresses/bits and power in
`observations.jsonl`; it expires on its own. If the owner responds later, use
the saved baseline and a fresh `compare`, or restart observation from that
baseline; do not assume the old observation process is still running.

Workspace files: hard-selector-capture-location.json,
hard-selector-capture-prepared.txt, hard-limit-existing-access.json,
hard-limit-current-power-readonly.json. Observer source is retained in
tools/commissioning/hard_export_observer.py. Its syntax/no-write contract and
actual baseline capture passed; no unnecessary fake test was added for this
reversible diagnostic reader.

## Historical proposed manual step (superseded by owner's 5 kW action above)

Ask the owner to keep **All Day Export Limitation Off**, change **only** the
separate **Soft/Hard generation limit mode** selector to **Hard export limit**,
and press **Save beside that lower setting**, leaving the upper Save alone.
Then report Saved. If the selector is inaccessible while All Day is Off, stop
and obtain that UI state instead of telling the owner to enable an unknown cap.

This is a phone-only setting operation, not another request for permission: the
owner already authorized hard testing. Read the resulting saved settings and
telemetry, preserve any outside edits, and establish what the app actually
changed. Do not claim the selector's address is identified unless the paired
change supports it. The bounded documented page may not contain the selector;
if so, do not expand into an arbitrary register scan or invent a setter.

The originally proposed next comparison was a timed **3 kW** hard
comparison begin, with fresh full baseline, independently supervised cleanup,
meter and household supply observation, an early stop on the first trip or
unexpected behavior, and exact return to original Off/Soft settings. Normal
household import during a brief hard-limit standby is distinct from a battery
Max charge test. The existing Soft trial engine aborts on non-running status;
do not reuse it unchanged and report an expected hard trip as a smooth power
cap. Preserve the existing SOC/BMS/country/installer protections and all forecast
learning. See the subsequent observation above; saved selector identity remains
unconfirmed, and no Hard selector address has been invented or written.
