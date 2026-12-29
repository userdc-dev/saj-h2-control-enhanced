# v0.5.31 verification, 25 December 2026

Installed starting candidate: `8706f8a8baab9fe8f902e75c9358d587da86b70c`.
This report distinguishes observed hardware reads, synthetic tests and pending live writes.

## Live read-only evidence

- SSH and the owner's Brave browser were accessible. The installed manifest reports 0.5.31. Installed `__init__.py`, services YAML and frontend SHA-256 values match the candidate's Git blobs.
- Home Assistant's configuration check exited 0. All 57 selectors in 14 service descriptions were constructed successfully using the installed HA selector validator.
- A direct complete double-read of the documented TOU blocks returned mode 1, fallback 1, charge mask 0, discharge mask 1. Active discharge slot 1: Friday, 20:15–20:20, raw 100%, calibrated display 9,900 W. No register writes were sent.
- Startup/recent logs contained no SAJ watchdog thread-safety or service schema exceptions. Unrelated calendar/MQTT errors were present. Absence of errors does not prove every watchdog failure path.
- Energy, Control, Costs & savings and Solar forecast were opened in the live desktop dashboard and at a 360 px responsive browser viewport. This is Chromium mobile emulation, not an Android companion-app field test.
- Created two local Monday 08:00–08:30 charging drafts. Save's read-only planning step rejected their overlap and displayed “No writes sent.” Discarded these test drafts; original settings remained displayed.
- Live mobile testing reproduced a collapsed forecast plot and a stale validation error after discarding drafts. Both are corrected by this follow-up and covered by real-browser regressions.
- Standalone Safe Monitor dashboard route/sidebar was already absent. Its dashboard creation function is already a no-op. The old layout file remains preserved; no additional retirement or data deletion was needed.
- Recorder database and Safe Monitor totals exist. Learning storage retains 45 learned hours and 42 issued predictions. Existing issued scores report 35 days, MAE 8.97 kWh, previous-five 8.77 vs recent-five 10.09 kWh. Historical calibration's 22.3% holdout improvement is a reanalysis result, not evidence of improved issued forecasts.
- Existing VPP journal reports `rehearsal_interrupted`. It was preserved, not acknowledged or cleared. Live timed VPP remains disabled.

## Regression evidence

- Exact starting candidate: Linux Python 3.13, 165 tests passed; Node smoke and real Chrome historic SVG tests passed.
- Follow-up: Windows Python 3.11, 173 tests discovered, 171 passed and two POSIX installer tests explicitly skipped. Linux installer tests must pass separately.
- Real Chrome runs exercise actual DOM/CSS at 360/1450 px: all four tabs, forecast chart height, slot allocation, charge/discharge drafts, exact power edit, weekday selection, navigation preserving drafts, conflict response, cancelled Save making no write call and draft reload clearing stale feedback.
- Expanded simulated transport tests: lost ACK after application, timeout after application, cancellation after application, connect/read failures, short readback, competing elekeeper changes before and after a write, masks last and TOU pause/restore. No simulation is a physical write test.

## Specifically approved four-write test

The owner approved exactly four writes after the above checks and backups. Each action ran through the live dashboard's existing HA service/lock and confirmation. Direct full double-read snapshots were collected independently after each result:

| Stage | Mode | Discharge slot 1 packed day/power word |
| --- | --- | --- |
| Backup | 1 | 4196 (Friday, 100%) |
| Switch to Self-consumption | 0 | 4196 |
| Test power 50% | 0 | 4146 |
| Verified planned power restoration | 0 | 4196 |
| Return to TOU | 1 | 4196 |

Final raw charge block, raw discharge block, mode and fallback exactly match the backup. All charge words and fallback remained unchanged throughout. No unapproved writes, retries, forced failures or automatic rollback were performed. The past Friday window did not execute as part of this test; this verifies writes/readback, not delivered electrical power or an export cap. elekeeper cloud parity was not independently checked.

The hardware test exposed an additional UI issue: the server clock is about 270–277 ms ahead of Windows. Rejecting any negative readback age disabled controls immediately after a fresh HA update. A regression reproduces this at a one-second skew. Permit at most five seconds of future skew while keeping the three-minute stale limit; larger clock discrepancies remain blocked. Backend full-read preflight remains unchanged.

## Remaining limitations

Specific owner approval is required before live operating-mode or schedule writes. Before those tests, back up both raw TOU blocks, mode/fallback, controller code and relevant HA configuration/learning stores. Do not retry uncertain writes or automatically restore partial transactions. Inspect direct readback and elekeeper after any interruption.

The bounded four-write test is complete. Individual weekend bits, all possible time/day/multiple-slot live edits, achievable electrical power, BMS/inverter/SAPN constraints, interrupted live transactions and Android companion behaviour are not certified by these checks. Do not induce physical communication failures.
