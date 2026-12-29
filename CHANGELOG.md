## Unreleased — Isolated physical export commissioning tools

- Add bounded zero/3 kW pilot, independent host recovery watchdog, named
  read-only meter diagnostics and measured-response analysis. Every write is
  journaled and restricted to the two export words; existing HA control remains
  v0.5.47 and exposes no new writable export capability.
- Owner app confirms raw 0 / mode 1 as 0 W / Total Power / On and raw 303 as
  3000 W. Timed export limitation is Off and the meter is online. Completed
  FC06 and FC16 trials failed to reduce actual export; exact restoration succeeded
  in all four trials. No test remains active.
  [Evidence and current comparison status](docs/SOLAR_EXPORT_LIVE_TEST_2026-12-27.md).

## v0.5.49 — Searchable standalone live power-flow card

- Add **SAJ Live Power Flow** as a standalone Lovelace card that appears in the
  dashboard card picker after the integration loads its frontend.
- Discover live power and energy entities by `saj_energy_role` metadata, with an
  optional explicit entity map for multi-inverter dashboards. The card is
  read-only and makes no service, WebSocket, or Modbus calls.
- Publish recorded today totals on the energy-bridge entities, including
  read-only battery charge and discharge estimates used by the diagram.

## v0.5.47 — Keep saved learning visible during weather outages

- Fix the HA availability boundary that still hid the forecast sensor's
  discovery role, settings and saved learning after v0.5.46. Weather failures
  leave numeric energy unknown and explicitly mark weather unavailable while
  keeping independent saved metadata accessible.
- Verify the live page shows 51 h / Validated / 42 predictions scored, preserve
  all 44 issued records, and test real installed-HA attribute serialization.
  [Details and evidence](docs/FORECAST_VISIBILITY_FIX_2026-12-27.md).

## v0.5.46 — Separate saved calibration from weather availability

- Publish learning snapshots independently of weather, avoid fabricated zero
  hours for missing metadata, and retain validated models after failed or
  insufficient rescans. HA's unavailable-entity filtering required the follow-up
  v0.5.47 fix; v0.5.46 alone did not resolve the owner's live page.

## v0.5.45 — Read-only inspection of candidate export controls

- Add inspect_export_control and an export-readiness automation sensor. Read
  the candidate register block twice and retain full settings/profile guards.
  Installed inverter reads [1100,0,0], matching elekeeper Off. Active control
  and power units remain unverified; no limiting write was made.

## v0.5.44 — Stable automation identifiers and provider-neutral preparation

- Add nine read-only automation entities with stable unique IDs for API version,
  action state/direction/timing/duration/delay, restoration and all 14 TOU slots.
- Add response-only `get_automation_interface`: resolves actual HA registry IDs,
  lists existing action services/units/capabilities and returns cached settings.
  No networking, refresh or inverter command occurs in discovery.
- Preserve existing entities/unique IDs and command services. Document unattended
  service calls, explicit configured authorization and the existing shared lock.
- Define price-adapter metadata and tested signed AUD/kWh / c/kWh / AUD/MWh
  conversion without confusing wholesale with retail or forecasts with actuals.
- Record the owner's Amber/other VPP, AEMO/current/upcoming prices, future EV and
  existing Panasonic climate-control goal. No price/provider/load optimizer is
  installed or enabled; no appliance or battery action was started.
- 222 Python tests discovered: 220 passed / two skips; Node/syntax and HA config
  checks passed. Live registry contains all nine entities; actual HA discovery
  response returned API v1, real IDs, read_only true / write_sent false. Source
  hashes and unchanged complete inverter settings verified.

## v0.5.43 — Draft recovery, schedule warnings and clear action results

- Recover validated unsaved drafts from tab session storage, scoped to HA user
  and inverter. Keep the original expected baseline; never auto-apply or rebase.
  Show recovered/conflicting state and retain confirmed Save/discard behavior.
- Flag shared-weekday overlaps across both directions, missing weekdays,
  invalid power/time and overnight slot requirements beside the affected row.
  Block Save before an unnecessary service call when local issues are present.
- Add a once-per-second local countdown without rerendering focused editors,
  using measured inverter-clock deadlines. Await actual restoration confirmation.
  Refresh stale battery-readout status even if monitor callbacks stop.
- Expose existing effective action timestamps and clear a previous run's clock
  deadlines when queuing a new delayed action. Add compact Last action details.
- 212 Python tests discovered: 210 passed / two skips; Node/JS checks and real
  Chrome 360/800/1450 px matrix passed. HA config validation passed; installed
  hashes and unchanged complete inverter settings verified. Live tab reload
  recovered an unsaved row; overlap warnings disabled Save; test drafts cleared.
- No live battery action was started. Remaining physical tests retain the
  owner's daytime/no-paid-grid-charge constraints.

## v0.5.42 — Cleaner Historic Data defaults

- Default Battery power and Grid power to hidden. Solar, House usage and Battery
  SOC stay selected; all five existing interactive legend toggles remain usable.
- Installed and verified on the actual Energy page: both hidden initially,
  separately enabled to show their traces, then returned to the clean view.
- Node graph/legend smoke, JS syntax, seven dashboard migration checks and HA
  configuration validation passed. Installed hashes and full unchanged inverter
  readback verified. No inverter commands or schedule changes.

## v0.5.41 — Compact charging/discharging schedule editors

- Follow the owner's reference: remove repeated cycle heading, inline summary
  metadata where space allows, group exact percentage/watts above the slider,
  align weekday controls and move Remove to the bottom.
- Show the saved baseline only for an edited row; retain overnight splitting,
  direction-correct grid target labels, whole-minute input and draft/save guards.
- Installed after backup/HA validation. Node, seven migration checks and actual
  browser matrix at 360/800/1450 px passed, including all 14 rows and weekday edits.
  Real Control page visually verified with one unsaved example row per direction.
  No inverter schedule or operating setting changed during this layout update.

## v0.5.40 — Compact Control page and recovery/accounting fixes

- Show current Operating and Outside TOU badges beside connection status.
  Combine quick actions/mode controls in one compact responsive panel, retain
  expandable schedules below, and move normal explanations into About.
- Show fresh battery power/SOC using existing monitor callbacks. Update only
  the readout when those readings change, preserving focused inputs and drafts.
- Do not count retained old power values as fresh energy during monitor failure;
  break outage intervals without changing historical ledgers or daily supply fees.
- Preserve outside-app edits on Stop with a verified mode-only stop and explicit
  partial-restoration warning. Persist that intent across uncertain ACK/restart.
- Reject fractional/boolean timing input instead of truncating it. Explain the
  entirely-midnight-pause edge case before any write.
- Installed with backup, HA validation and unchanged complete inverter readback.
  Python/Node and 360/800/1450 px synthetic browser tests passed; live UI verified.
  Physical Max charge and full-slot overnight testing remain pending.

## v0.5.39 — Zero / Now defaults installed

- Default Start in to **0 · Now**; Now ignores/disables its number. Run for stays
  5 minutes by default. Only Minutes/Hours duration options remain.
- Deployed and verified on the actual page after the earlier quota reset.

## v0.5.38 — Now option and final timing UI (prepared locally)

- Start in uses integer + Now / Minutes / Hours. Now disables and ignores the
  integer; Run for keeps integer + Minutes / Hours. No Seconds or Days options.
- Show the saved action's actual timing after browser reload. Disable schedule
  editing while a quick action owns settings and use the actual slot number.
- Python/Node/syntax tests pass. Final browser verification, owner-host deployment
  and the live full-slot overnight test are pending an approval-review usage reset.

## v0.5.36–v0.5.37 — Occupied slots, overnight runs and timing

- Temporarily borrow required slots and pause usual schedules even at 7+7
  capacity; restore exact original raw schedules/masks/mode afterwards.
- Split overnight windows across 23:59/00:00, disclosing the one-minute pause.
- Journal longer delays without early inverter changes; rebase against fresh
  settings near the start. Cancel missed starts without commands.
- Account for measured inverter-clock offset before automatic cleanup. Avoid
  duplicating the already double-verified snapshot read around every command.
- Actual five-minute discharge and automatic exact restoration passed on v0.5.35;
  new full-capacity/overnight paths are offline-verified, awaiting the live test.

## v0.5.35 — Live temporary battery actions and simple VPP controls

- Owner explicitly requested working VPP actions from this page. Replace visible
  previews/rehearsals with Start in, Run for, Max charge, Max discharge and Stop.
- Journal and verify a real temporary TOU row; normal sensors automatically show
  it below. Restore the exact raw schedule baseline and mode after completion/Stop.
- Recover interrupted actions after restart, refuse unknown external changes,
  retain uncertain-command evidence and prevent concurrent manual writes.
- Keep existing battery/grid protections. Explain plainly that HA must be online
  to remove weekly recurrence; no hardware one-shot/offline-cleanup claim.
- Add live-action transport/persistence tests and simplify the responsive page.
  See `docs/VPP_LIVE_ACTIONS.md` for installed and electrical verification.

## v0.5.34 — Automatic live checks for mode buttons

- Mode buttons await a real inverter scan automatically before confirmation;
  stale browser readings no longer require Refresh. Already-selected mode is a
  verified read-only no-op; cancellation sends no mode command.
- Compact expandable summaries make all 7+7 schedules easier to scan.
- Fix obsolete read-only rehearsal baseline recovery without inverter writes;
  preserve prior evidence and refuse stale fingerprints or untrusted journals.
- Live mode checks verified TOU in 3.2 s and Self-consumption in 2.8 s, with
  unchanged schedules/fallback. These are settings timings, not battery response.

## v0.5.33 — Faster local confirmation and honest TOU power labels

- Relabel schedule power as Grid import/export target (TOU), including accessible slider descriptions and saved-value labels. The paired watts are elekeeper settings, not a promise of battery-only power.
- Explain that solar, home load, SOC and inverter limits affect battery watts. Normal TOU pricing and battery-controlled BMS TOU are distinct in the manufacturer guide; support for the latter is not verified on this firmware.
- No new inverter writes or automatic power compensation. Upgrade exact generated dashboards to v0533 while preserving custom layouts.
- Check mode and export-permission readback immediately after acknowledgement;
  wait only between later read-only checks. Preserve exactly one command attempt,
  full verification and no retry/rollback. No five-minute command cooldown exists.
- Return measured mode command-acknowledgement and settings-verification durations;
  show the latter separately from actual battery response. Do not promise instant
  actuation or override BMS limits.
- Require the commissioned live raw identity and main/control firmware before an
  export-permission write; caller-supplied model strings alone do not authorize it.

## v0.5.32 — Explicit TOU battery export permission

- Read and display the separate TOU battery-to-grid permission at `0x3660`.
  The Control page offers one confirmed, guarded setting change; saving schedules
  does not enable it automatically. Unknown/stale readback and unsaved drafts block it.
- Verify unchanged full raw schedules, mode and fallback around a single write;
  share the existing command lock, with no retry or automatic rollback.
- Add eight transport/safety tests and frontend confirmation/readback regressions;
  migrate only exact generated dashboards to the versioned v0532 resource.
- Record manufacturer protocol evidence, the owner's five-minute app delay and
  installed verification in `docs/TOU_BATTERY_EXPORT.md`. Actual battery cycling
  remains a separate field check.

## v0.5.31 — Service selector and TOU conflict safety fix

- Add all-127-weekday-mask and full 7+7 schedule save/edit/remove regressions plus full-capacity browser checks. Record the owner-authorized live 7+7 test, measured PV/grid response, limits of battery-cycle verification and verified cleanup in `docs/TOU_MAX_SCHEDULE_TEST_2026-12-26.md`; no new control writes or runtime changes.
- Field verification follow-up: keep the mobile forecast graph at a readable height; clear obsolete schedule errors when discarding drafts; correct the TOU pause/restore validation message.
- Fix controls incorrectly disabling immediately after fresh HA updates when the server clock leads the browser slightly. Allow up to five seconds of future skew; retain stale-data blocking and direct backend preflight.
- Normalize schedule transport failures into actionable manual-review errors, log interrupted/cancelled write attempts without retries or restoration, and reject malformed weekday data cleanly.
- Add real-browser all-tab/editor regressions at 360/1450 px, additional simulated transaction failures, Linux/Windows CI and LF packaging rules. Full hardware write verification remains approval-gated.
- Correct both VPP duration selectors to use string-valued YAML options, matching Home Assistant's service selector schema. Backend duration validation still accepts only 5, 10 or 60 minutes.
- Reject overlapping charge and discharge periods on a shared weekday before any schedule writes or temporary mode switch; adjacent windows and different weekdays remain supported.
- Preserve existing dashboard design, all graph series, legacy dashboard retirement, sensors, forecast learning, and async watchdog fixes. No new inverter commands or live VPP activation.

## v0.5.30 — Retire legacy SAJ Energy dashboard (opt-in offline migration)

- Preserve v0.5.29 design and all five history legend switches. Upgrade only exact generated dashboard layouts from v0.5.28/v0.5.29.
- Add `--retire-legacy-dashboard`: with HA stopped, back up affected files, disable the known legacy standalone dashboard creation function and remove only the original `saj-safe-monitor` dashboard route record. Preserve the backed-up original layout and all other dashboard records/resources; reject customized or unknown layouts/code.
- Preserve existing monitor sensors, code, grid totals, forecast state, Recorder, TOU settings and inverter protections. No Modbus operations. Normal installation remains unchanged.
- Add offline tests for idempotence, backup, exact-only migration, unknown/customized refusal and no recreation.

## v0.5.29 — Live energy and historic graph design (2026-12-25)

- Preserve the approved live power-flow diagram, revised forecast tiles and historic graph. Solar, House, Battery, Grid and Battery SOC have independent legend switches; SOC uses a separate 0–100% axis and preserves explicit unavailable gaps. Zoom buttons, drag, pan, pinch, keyboard and actual sample inspection remain.
- Match the manifest, card tag and static resource to `0.5.29` / `v0529`; migrate an unmodified v0.5.28 generated dashboard while preserving customized dashboards and the legacy card alias.
- Fix the weekly forecast-learning and 20-second read-only VPP watchdog interval wrappers to await their coroutines on Home Assistant's event loop. No new inverter writes, live VPP dispatch, protection changes or schedule changes.
- Expand offline regression tests for SOC gaps/held states, all legend switches, exact dashboard migration and async callback wiring. The bundled read-only monitor and Recorder history are unchanged.
- Owner-observed evening TOU discharge and return to outside-window self-consumption are encouraging field evidence for one manual schedule, not a verified SAPN limit, BMS current cap or universal hardware certification.

## v0.5.25 — Reliable VPP battery SOC preflight (2026-11-02)

- Fixed the message **Recent battery state of charge is unavailable** when the Control dashboard was otherwise connected. The old preflight depended on a single assumed Home Assistant sensor ID and a 90-second sensor timestamp.
- The preflight now double-reads SAJ battery SOC holding register `0x406F` on its existing connection, validates raw 0–100% values and refuses inconsistent/invalid replies. Both preview and supervisor rehearsal use this verified reading.
- Expanded preflight details show the verified percentage or a clear readback error. The 95% charging ceiling and 10% discharge reserve remain unchanged. No new inverter writes or timed dispatches are enabled.
- Added direct Modbus SOC regression tests and frontend display coverage. Frontend URL updated to `/saj-h2-tou/v0525/`.

## v0.5.24 — Persistent no-write VPP safety supervisor & recovery tests (2026-11-02)

- Added an isolated **safety supervisor** under the existing Control → VPP quick actions panel. Collapsed by default to maintain a clean uncluttered UI; inspect the persistent journal, run a **simulation-only** charge/discharge rehearsal for 5/10/60 minutes, cancel the simulation, compare saved baseline and acknowledge interrupted sessions after exact readback verification.
- Per-inverter Home Assistant Store persists complete raw 7+7 TOU blocks, mode, fallback, checksum, journal audit, proposed UTC start/end and session metadata. Save-before-state transition, strict schema validation, simulation-only flags and failed-storage safeguards are **fail closed**. No raw register data is sent to the browser status interface.
- Home Assistant's 20-second safety heartbeat progresses simulated windows. At expiry it double-reads all original TOU registers under the existing command lock; unchanged permits rehearsal completion, while communication failure, partial/stale schedules or external modifications produce **review_required**, not a false success. Restart with a pending rehearsal becomes **rehearsal_interrupted** with a persistent HA notification; no blind resume or automatic writes.
- Added native services `vpp_rehearsal_status`, `start_vpp_safety_rehearsal`, `cancel_vpp_safety_rehearsal`, `verify_vpp_safety_baseline` and `acknowledge_vpp_safety_warning`. All services are read-only with respect to inverter Modbus; the existing `preview_vpp_dispatch` now reuses the shared double-read helper and command lock with freshness-checked SOC.
- Added **9 persistent-supervisor tests** covering schedule snapshot, time bounds, restart, baseline verification, failure/unknown state, disk save failure and cancel, plus mock-browser service routing and no-write assertions. All existing controls, read-only Energy tab, cost tariffs and solar forecast are unchanged.
- **Important:** No real battery maximum charging/discharging, no physical automatic restoration, and no PV curtailment are enabled. TOU windows recur weekly; on-inverter commissioning and a proven fail-safe cancellation method remain mandatory. [VPP safety roadmap](docs/VPP_QUICK_ACTIONS.md).
- Versioned frontend URL `/saj-h2-tou/v0524/` avoids stale browser app caches.

## v0.5.23 — Separate Energy (read-only) and Control dashboard tabs (2026-11-02)

- Replaced combined **Energy & controls** page with four clear tabs, in order: **Energy** (default), **Control**, **Costs & savings**, **Solar forecast**.
- The **Energy** tab is monitoring-only: existing five-column Live Energy table, Today-so-far kWh totals, hoverable Historic Data, read-only Cost estimates summary and links to forecast/cost details. No operating mode, outside-TOU, TOU schedule editors, VPP previews or schedule Save controls render on Energy.
- The **Control** tab has the existing compact VPP Quick Actions, verified Self-consumption/TOU and outside-TOU controls, full 7-charge/7-discharge editor, Save and recovery feedback. **No new inverter writes or changes to any existing safety preflight.** Mode confirmation, write lock, readback freshness and VPP read-only limitations are unchanged.
- Moving between tabs does not reset unsaved schedule edits. Cost, forecast and read-only power updates no longer re-render focused Control editors; the 10-minute history refresh now runs on Energy, not Control. Preserved independent Costs & savings and Solar forecast pages.
- Added mobile two-column navigation, explicit monitoring/read-only label, and regression tests covering full tab isolation, draft persistence, service-call absence during navigation and editor focus protection.
- Cache-busted the frontend resource URL to `/saj-h2-tou/v0523/`; existing dashboard configuration and sensor IDs remain intact.

## v0.5.22 — Wholesale VPP quick-action safety foundation (2026-11-02)

- Added a clean, minimal **VPP quick actions** section on Energy & controls with **5 / 10 / 60 minute** selector, read-only **Preview max charge / discharge** buttons and a confirmed **Return to Self-consumption** button using the existing verified self-consumption mode action.
- New `preview_vpp_dispatch` service performs fresh double-read of 7 charge + 7 discharge TOU slots, checks no overlaps / free slot / already-configured outside-TOU self-consumption / fresh battery SOC reserve / verified weekday / midnight / DST rules, and returns a precise proposed window with blockers. Returns `VPP_PREFLIGHT_ONLY`, `write_sent:false`, `live_activation_supported:false`, `can_start:false` in all cases.
- **No live timed charge/discharge writes**. TOU slots recur weekly and the existing multi-register schedule-write engine has no safe, restart-proof automatic rollback. The owner's raw 100% discharge display has direct paired observations, but 100% charge readback is not yet verified; no power, SOC or export-rate guarantee is offered.
- Kept inverter write services, all 7+7 existing slots, fallback modes, price estimates, forecast, read-only graphs and Home Assistant Energy aliases unchanged. Solar curtailment is intentionally deferred pending exact firmware registers and hardware tests.
- Added [VPP Quick Actions safety roadmap](docs/VPP_QUICK_ACTIONS.md), standalone Python preflight tests and dashboard-service interaction smoke test. CI remains hardware-free and cannot certify a VPP dispatch.
- Changed frontend cache-busting path to `/saj-h2-tou/v0522/`.

## v0.5.21 — Fix incorrect Grid ± Historic Data hover (2026-11-02)

- Fixed the **10-minute and longer-range Historic Data** tooltip incorrectly reporting **Grid ±: — no nearby reading** while the graph clearly plotted negative (exporting) purple power. Root cause: tooltip required `gridImport` **AND** `gridExport` Recorder events near the same hover time, even though split sensors update independently and unchanged zero states may have no fresh Recorder events.
- Now displays the actual available direction: **export-only = negative signed kW**, **import-only = positive signed kW**, both recent/contemporaneous = signed net; no nearby samples in either direction = unavailable rather than inventing zero. Genuine zero shows as `0.00 kW · no net exchange`. Staggered nonzero samples are not incorrectly subtracted as synchronized readings. Retains exact sample timestamps, mouse/tap/keyboard interactions and current plotted lines.
- Expanded the real-card Node frontend regression test with export-only/import-only, simultaneous, asynchronous, zero, stale and absent grid samples. No changes to Modbus, Home Assistant sensor IDs, backend accounting, tariff calculations, inverter modes, charge/discharge schedules or the Safe Monitor integration.
- Frontend cache-busted from `/saj-h2-tou/v0520/` to `/saj-h2-tou/v0521/` so browsers retrieve the corrected card. Offline automation verifies the JS and interactions; on-device visual confirmation remains required.

## v0.5.20 — Daily energy totals in Live Energy and short Historic Data window (2026-11-02)

- Added a neat fifth **Today so far** row to the existing five-column read-only Live Energy table: actual inverter **solar generated today**, **house consumed today**, **battery charged and discharged today** (all kWh), measured-period **grid imported and exported estimate** (kWh, direction still provisional), and the **forecast expected by now** (current-day forecast minus remaining estimate, not a meter reading).
- Uses daily total sensor values when available; distinguishes recorded grid kWh from whole-day inverter counters, and missing data from valid zero. Leaves live W readings, bar graph and clickable Forecast cells intact. No extra new integration, database tables or Modbus operations.
- Added **10 minutes** as the first Historic Data time range above 6 hours. Chart retains original full-resolution Recorder points, shows 30-second hover/tap/keyboard inspection with actual timestamp, avoids connecting data across gaps longer than 90 seconds, uses a suitable 45-second nearest-reading tolerance, and refreshes after 30 seconds when new HA live state changes. Long-range history options still supported without altered smoothing.
- Frontend smoke regression checks daily row values, battery charge/discharge, missing-data dash, five aligned table columns, and 10-minute selector/hover. Forecast calibration, cost accounting, HA Energy entities and TOU inverter controls unchanged.

## v0.5.19 — Seasonal solar backfill with verified holdout and real forecast skill (2026-11-02)

- Added **pure historical learning engine** `forecast_calibration.py` to reconstruct expected PV production from archived Open-Meteo tilted irradiance and compare it to existing Home Assistant Recorder **hourly long-term solar power + battery SOC statistics**. Supports up to 30/90/180/365 days of available history, without inventing past readings. Uses Home Assistant local time, physical-hour midpoint (including Adelaide's half-hour timezone) and hemisphere-appropriate seasons.
- Excludes cloudy/low-output hours, missing SOC, high battery SOC and strong outliers; missing or unsuitable history leaves the existing forecast unchanged. Historical weather is **reanalysis**, not an archived issued forecast; hour mean W/1000 is an approximate hourly energy estimate.
- Uses chronological **whole-day** earlier-training/later-holdout validation, preventing within-day weather leakage,, bounded hour/season correction factors (65–115%), sparse-bin shrinkage and a required **≥2% improvement in held-out MAE** before enabling historical corrections. Rejected calibration is never applied. Live-hour calibration remains as fallback; the two factors are blended, not multiplied.
- Stores new prior-day forecasts when issued, then scores them **only after the target day** with sufficiently complete matching daytime recorded solar statistics (07:00–18:59 local). Tracks real forward MAE, number of scored days and a descriptive previous-five vs latest-five trend after 10 scored days. No false historical forecast backfilling or non-matching daytime-vs-full-day comparison.
- Adds read-only `scan_forecast_history` HA service, initial bounded background scan, weekly rechecks and manual **Analyse past readings** selector on the existing Solar forecast page. Shows calibration status, observed hours, seasonal sample counts, backtest accuracy, forward MAE and clear caveats in an expandable detail panel.
- Calibration/state and issued predictions persist in the existing HA `Store`; changing the solar layout resets incompatible calibration. Adds [Solar forecasting & historical-learning guide](docs/SOLAR_FORECAST_LEARNING.md), offline pure calibration tests and simulated HA-runtime backfill/persistence tests covering southern hemisphere seasons, filtering, backtest rejection, genuine forecast timestamps and missing data.
- No new inverter writes, no automatic TOU modifications, no separate GitHub repository and no YAML configuration. Existing Live energy, historic data, editable solar model, costs and safety logic preserved. Real HA Recorder and Open-Meteo archive integration still require owner field validation.

## v0.5.18 — Minimal dashboard, selectable sensor IDs and interactive solar forecasts (2026-11-02)

- Restructured Costs & savings to show three meaningful headline values first, with **Cost breakdown** and the long **Edit electricity tariffs** interface in separate collapsed panels. Existing time windows, user tariff selections, backend calculations, and ability to edit/switch rates remain unchanged. When no tariff has been saved, the editor opens for first-time setup.
- Rebuilt the Home Assistant Energy sensor reference as a concise collapsed section with four responsive groups (**Grid, Solar, Battery, Home**). Every actually discovered sensor exposes its **friendly name and exact entity ID** in a selectable, read-only field with a **Copy** button; never synthesise IDs. Includes signed grid power, separate import/export kWh/W and battery **energy charged**, **energy discharged**, signed power and SOC. Clipboard API falls back to selecting/copying the input for local HTTP/unsupported browsers.
- Added mouse-hover, touch and keyboard-accessible inspection to the **cumulative Actual vs projected solar chart** with a crosshair, forecast hour value, nearest actual Recorder point and actual sample time. Loads local-day solar history separately from the Historic Data range, refreshable on demand. Displays a partial-recording warning and **gaps in historical actual data as broken lines**, not continuous invented energy.
- Added hover/tap/focus inspection to seven-day and hourly forecast bars, showing precise available kWh and reported cloud percentage; collapsed the lengthy hourly list and saved PV model editor. Existing Historic Data signed-power graph and all prior hover behaviour remain in place.
- Added dependency-free **Node mock-DOM frontend smoke test** to GitHub Actions, checking actual dashboard methods and copy/hover interactions. No new Modbus write path, external repository, YAML configuration, or changes to existing sensor unique IDs.
- Full browser/mobile integration, meter polarity and forecast model accuracy still require owner testing.

## v0.5.17 — Energy power-measurement selection and true daily supply charge (2026-11-02)

- Added new distinct **Grid power • signed** (W, device class POWER, state class MEASUREMENT) for HA Energy **Standard** grid power measurement; retained and clarified the two existing import-only and export-only W sensors for HA Energy **Two sensors**, with a precise in-dashboard setup guide. Grid sign remains provisional until checked against the utility meter.
- Fixed the accounting error where the **daily supply charge was prorated by 10-second-class telemetry coverage** and thus showed only cents after a short monitoring period. The entire configured signed fixed supply charge (and selected taxes/levies) is posted **once per local calendar date**, even if no instantaneous power samples arrive.
- Preserves month-to-date daily charges, upgrades today's older v0.5.16 prorated amount to one full charge without counting it twice, prevents a mid-day tariff edit from charging supply twice, persists changes on setup, and keeps import/export energy charges limited to actual recorded intervals. Old flat-rate configurations also receive a full fixed daily supply charge.
- Provides separate **supply days counted** and **meter/tariff coverage hours** in Costs & savings; clarifies that days entirely offline before tariff tracking are not auto-billed, and the estimator is not a retailer invoice.
- Added offline regression tests for no-telemetry supply billing, legacy flat rates, month rollover, tariff edits, storage/restart persistence and v0.5.16 current-day migration. Existing TOU controls, forecast, dashboard, historical graph and Modbus write safety unchanged.

## v0.5.16 — Full signed time-of-use tariff schedules, special FiT and taxes (2026-11-02)

- Replaced the single flat-rate editor with editable multi-window import pricing: up to 12 user-defined rate categories (Peak, Off-peak, Solar sponge and additional), up to 24 windows per category, weekday selection, overnight wrapping, and a priced fallback for uncovered hours. Overlapping import windows are rejected.
- Added independent standard FiT windows, special high/battery FiT windows and separate fallback export price, all signed. Users must explicitly confirm that high FiT applies to all exports; battery-only/unverified eligibility uses conservative standard credit and shows potential high-FiT adjustment separately.
- Added GST-inclusive or GST-exclusive calculation, individual tax application flags for import/export/supply, user-defined signed additional tax/levy or rebate percentage, and negative or positive daily supply charge.
- Corrected billing model: interval-level, time-zone-aware pricing as recorded, split at minute/hour/night and local DST boundaries, 23/25-hour day supply-charge proration, unrounded stored running costs, separate coverage counters, per-band kWh/amount breakdown. Changes apply only to future observations; older monetary totals are never silently repriced.
- Added current active local import/export rate display on the Costs & savings tab and summary. Preserved original Home Assistant Energy aliases, existing estimated lifetime counters, TOU controls, live historical graph and solar forecast calibration.
- Added [Time-of-use tariff guide](docs/TIME_OF_USE_TARIFFS.md), safety notes, and offline regression tests for negative pricing, tax, weekend/overnight overlaps, interval splitting and DST.
- **Limit:** grid polarity and battery export origin remain unverified; estimates do not reproduce retailer settlement bills. No live AEMO feed, no automatic battery dispatch, no inverter writes introduced.

## v0.5.15 — Home Assistant Energy, signed electricity costs and measured forecast learning (2026-11-02)

- Added new read-only, clearly named HA Energy compatible solar production energy/power, battery charging/discharging energy, battery SOC/power and home energy/power aliases with correct device classes and long-term statistics state classes.
- Added **estimated** cumulative grid import/export kWh from conservatively integrated existing signed grid power; handles sign crossings, skips missing intervals, persists lifetime/day/month totals, and flags unverified polarity. Does not reinterpret ambiguous SAJ raw grid counters or rewrite the separate Safe Monitor.
- Added **Costs & savings** dashboard tab and summary with signed editable import/export tariffs and supply charges, today/month partial-period net cost, and carefully qualified combined self-supply value plus non-additive battery discharge potential. Future AEMO live pricing remains unimplemented.
- Added independent editable forecast self-calibration learned from at least 45 min of actual clear-sky power observations with SOC curtailment guard, per-hour bounded factors, and persisted history; resets calibration on changed model settings.
- Added [docs/ENERGY_AND_COSTS.md](docs/ENERGY_AND_COSTS.md) with manual Energy setup steps and warnings about duplicate meter inputs, assumed grid direction, incomplete coverage and price assumptions.
- Maintained all original TOU modes, fallback, 7+7 schedules, user confirmations, readback checks and no automatic Modbus writes. Offline CI is **not** browser/hardware verification.

## v0.5.14 — Inspect Historic Data with mouse, touch or keyboard (2026-11-02)

- Added crosshair and nearest-recorded-value detail panel to Historic Data. Hover or tap on the graph, or focus the graph and use left/right arrow keys to step through history.
- The cursor snaps to five-minute intervals for 6/12/24-hour views, ten minutes for 48-hour views, and thirty minutes for seven-day views; actual sensor readings retain their original timestamp and are never fabricated.
- Tooltip values show solar, house, signed battery and inferred signed grid (import minus export). Missing readings within half an interval show unavailable instead of stale or invented values.
- Kept the existing real-data graph, independent forecast, controls and Modbus safety measures untouched.

## v0.5.13 — Historic Data readability refresh (2026-11-02)

- Replaced the cramped Live energy history chart with a clearer **Historic Data** chart using a single kW scale, round-number ticks, subtle gridlines, better timeline labels and selectable 6h/12h/24h/48h/7d ranges.
- Removed cumulative solar Forecast (kWh) from this power-only chart; detailed forecasts remain available on the separate Solar forecast page.
- Kept signed battery power (positive discharge, negative charge) instead of losing direction through absolute values. Grid import is plotted above zero and export below zero using their existing separate read-only sensor entities; direction remains inferred until field-verified.
- Added decimation preserving within-bucket minimum/maximum points, and kept missing recorder intervals as gaps. No inverter write code or previously installed monitor files changed.

## v0.5.12 — Editable dashboard solar forecasts and Live energy history (2026-11-02)

- Added an in-dashboard Solar forecast page opened from the Live energy forecast column or Forecast details button, without affecting the TOU control screen.
- Added read-only Open-Meteo forecast computation from editable panel groups (9/15/6 panels, 440 W each; azimuth 29°/27°/299°, tilt 25°), efficiency (87%) and AC nameplate (10 kW) as *reviewable defaults*.
- Added editable settings service and HA forecast sensor. Settings save to the control integration configuration entry only, with backend validation; they do not write inverter registers or alter the previously installed Safe Monitor.
- Added day/hour forecasts, actual-versus-projected graph, and five selectable Home Assistant recorder histories in Live energy. Forecast uses its own energy axis; power series display magnitudes.
- Preserved existing control mode, TOU schedules, fallback, dashboard, original SAJ Energy and safety logic. The initial implementation requires real HA/browser checking; no inverter writes are used for forecast features.

# Changelog — SAJ H2 Control Enhanced

## 0.5.11 — 2026-11-02 (fully bundled monitor and simple one-command installer)

- Included **all seven source files** for the separate read-only Safe Monitor directly under `bundled_components/saj_h2_safe/` in this repository, with unchanged HA `saj_h2_safe` domain and monitoring logic. The Live energy section no longer requires visiting/downloading another repository.
- Reworked `scripts/install.sh` to fetch **only this repository**, install both controller and monitor from its single archive **by default**, and never overwrite an existing Safe Monitor. Backups of controller code remain outside `custom_components/`.
- Removed the obsolete `--with-safe-monitor` flag; `--control-only` is available for explicit controller-only installs.
- Promoted the exact one-block **curl → install → docker restart** commands for the original Kamrui HA setup in `README.md` and `docs/INSTALLATION.md`, with instructions to substitute a different HA config path on other hosts.
- First-run installation is via the HA UI for **SAJ H2 Safe Monitor** and **SAJ H2 Control Enhanced**, without `configuration.yaml` or Lovelace YAML/JS resource edits.
- Correctly documented that HACS normally installs the main controller domain only; full two-domain installation should use the bundled one-command script or manual file copy **from this repository**, not an external source.
- Added offline package and installer regressions proving the one-repository download, directory placement, Safe Monitor preservation, backups and no YAML modifications. No new Modbus write behavior.
- Version and frontend cache: **0.5.11** and `/saj-h2-tou/v0511/saj-tou-dynamic-card.js`. v1.0.0 remains reserved for final hardware-verified stability.




## 0.5.10 — 2026-11-02 (compact schedule controls, actual live status summary, zero-YAML packaging)

- The unified **Inverter controls** header now displays distinct live sensor states **Operating: [mode]** and **Outside TOU: [setting]**, not the static “Live mode · Outside TOU” label. Duplicate “Device: …” captions inside the two control columns were removed.
- The **Charging & discharging** section is more compact: **n/7** count and Add action share each card header, empty states are shorter, redundant “n configured on inverter” badges are gone, and the primary Save button sits opposite a compact Reload control.
- Removed the large always-visible technical warning; kept a short footnote on estimated W and manual recovery after an interrupted write. Critical multi-write risk disclosure remains in the save confirmation and errors.
- Added root **`hacs.json`** and complete **`docs/INSTALLATION.md`** for UI installation and upgrades from GitHub without `configuration.yaml`, custom Lovelace YAML, or manual JS resources. Integration auto-registers its frontend and independent dashboard when configured in HA.
- Added `scripts/install.sh` for Linux/Docker HA config directories. Safely backs up existing controller code outside `custom_components`; optional `--with-safe-monitor` installs the independent read-only Safe Monitor **only if missing**, never overwriting an existing one. Normal HA integration config flow is still required.
- Corrected the title for **new** SAJ Control config entries so they are no longer incorrectly called “read-only”. No migration of existing entries/entity IDs.
- Added packaging/UI regression tests (`tests/test_package_and_ui.py`), shell syntax validation, and replaced the obsolete planning-only “no Modbus write” CI grep. Existing simulated safety tests continue running.
- Version and cache path: **0.5.10** / `/saj-h2-tou/v0510/saj-tou-dynamic-card.js`. No new inverter write registers or authorization changes.
- Hardware certification remains limited to recorded tests; v1.0.0 is reserved for final release after comprehensive field verification.


## 0.5.9 — 2026-11-02 (visible live energy update frequency)

- Added a subtle **↻ Updates ~10 sec (default)** label beside the Live energy heading. Tooltip explains the Safe Monitor interval is configurable and forecasts refresh separately.
- Preserved the uncluttered header by not restoring the removed telemetry badge. No changes to polling, Modbus controls, refresh actions or data sources.
- Updated frontend cache-busting path to `/saj-h2-tou/v059/saj-tou-dynamic-card.js`.


## 0.5.8 — 2026-11-02 (Live energy header cleanup)

- Removed the redundant **Read-only telemetry** badge from the Live energy header, as marked in the owner's screenshot.
- No changes to sensor readouts, device controls or Modbus safety checks. Bumped frontend cache URL to `/saj-h2-tou/v058/saj-tou-dynamic-card.js`.


## 0.5.7 — 2026-11-02 (compact energy, dark fallback popup, refresh near Last verified)

- Replaced the native Outside TOU dropdown, whose white Windows/Brave popup clashed with the dark theme, with a dark accessible in-card option menu. Preserved one confirmation for Standby and existing readback safeguards.
- Reordered Live energy into **Battery SOC → compact Solar/House/Battery/Grid power bars → condensed 5-column table**, matching the owner's reference screenshot. Reduced vertical space and duplicated status text; grid direction uses provisional sensor data rather than always “Import”.
- Added **⟳ Refresh / reload data** beside **Last verified**, explicitly requesting fresh read-only TOU, Safe Monitor live and forecast readings. Refresh targets one coordinator representative per source, not all sensor entities; it displays completion/error feedback beside the timestamp.
- Removed the redundant header refresh inside the inverter controls panel. No inverter write paths or existing SAJ Energy dashboard changed.
- Bumped cached card path to `/saj-h2-tou/v057/saj-tou-dynamic-card.js`; manifest `0.5.7`. GitHub CI validates syntax/offline tests; owner's browser must confirm appearance.


## 0.5.6 — 2026-11-02 (inverter controls visual alignment)

- Matched the owner's screenshot: placed **Refresh inverter state** in the right side of the unified Inverter controls header, rather than underneath the operating-mode buttons.
- Current device modes now appear inline beside Operating mode and Outside TOU windows; improved column alignment, button contrast, spacing, focus states and narrow-screen stacking.
- **No backend Modbus write behaviour changed**; existing one-confirmation actions and readback checks remain.
- Cache-busted the card at `/saj-h2-tou/v056/saj-tou-dynamic-card.js`.
- Owner's release policy: all incremental improvements remain small `0.x.y` versions; **v1.0.0 is reserved for the final stable, hardware-verified release**.


## 0.5.5 — 2026-11-02 (native page title and multi-inverter header picker)

- Changed the integration-generated Lovelace view title from **Time of Use** to **SAJ H2 Control**, including a safe one-time migration of the existing single-card storage dashboard.
- Added exact-match checks so user-customized dashboards and unrelated views are not overwritten, with offline migration tests.
- When multiple SAJ control devices are configured, display a clearly labeled inverter switcher immediately below the native HA toolbar; hide it for one inverter. Never attempt unsupported injection into Home Assistant's global toolbar.
- Frontend asset cache-busted to `/saj-h2-tou/v055/saj-tou-dynamic-card.js`. No changes to Modbus write behavior, authorization or separate SAJ Safe Monitor.


## 0.5.4 — 2026-11-02 (unified inverter control and visual polish)

- Followed owner's annotated dashboard screenshot: removed duplicate Battery time-of-use heading, hid single-device dropdown, and **joined Operating mode and Outside TOU windows into one full-width two-column panel** with a single outer border.
- Responsive control column stacking on small screens, clearer selected-mode button, improved table typography, restrained card styling, better schedule section and Save button prominence.
- No changes to backend Modbus writes, safety checks, confirmation popups or independent read-only SAJ Energy dashboard.
- Frontend cache-busted to `/saj-h2-tou/v054/saj-tou-dynamic-card.js`. GitHub CI checks code; visual layout requires owner browser review.


## 0.5.3 — 2026-11-02 (combined energy visualization + TOU controls)

- Recreated the owner's earlier **SAJ Energy → Live energy flow** five-column table inside the **independent SAJ TOU Control** dashboard: Solar, House, Battery, Grid and Forecast, using existing read-only Safe Monitor entities.
- Added compact live relative-power bars for Solar / House / Battery / Grid, a battery SOC bar, contextual charging/discharging/grid-flow text and current solar outlook. Missing readings show **—** rather than fabricated values. Grid direction remains provisionally labelled; forecast is only an estimate.
- Made read-only sensor updates refresh **only** the energy section, preserving focus/unsaved input in the TOU editor.
- Preserved actual inverter controls, one-confirmation Standby warning and backend write checks. **Neither the separate `saj_h2_safe` repository nor existing SAJ Energy dashboard were modified.**
- Replaced obsolete design-only README and developer handover with a full canonical current guide, preserved the old long development chronology in an archive, and corrected `docs/PROJECT_HANDOFF.md` entrypoint.
- Frontend cache-busted at `/saj-h2-tou/v053/saj-tou-dynamic-card.js`. This is a **visualization change**; no new Modbus writes or control semantics are introduced.
- The existing Standby write and broad schedule-write variants remain only partially field-validated despite offline tests; do not claim otherwise.

## 0.5.2 — 2026-11-02 (editable outside-TOU fallback)

- Added **Outside TOU windows** dropdown for Self-consumption (1) and Standby (0) using `0x365F`, with one mandatory Standby confirmation popup and no typed phrase.
- Full preflight and post-write Modbus verification of mode and both schedule blocks; no automatic retries.
- Updated mode and schedule code to recognise fallback 0 or 1. Added fake-Modbus fallback tests in CI.
- No completed on-device fallback write confirmation captured at release time.

## 0.5.1 — 2026-11-02 (power percentage and watts)

- Charging/discharging sliders show both **% and approximate W** simultaneously, based on paired elekeeper/Modbus samples (99 W per raw unit).

## 0.5.0 — 2026-11-02 (full schedule controls)

- Full 7+7 charging/discharging schedule editor, one Save workflow, explicit confirmation, full Modbus readback verification, weekday masks, and overnight split helper.
- Live schedule writes use individual register changes; incomplete transactions may leave partial settings. Fake-Modbus tests passed; some owner hardware combinations remain unverified.

## 0.2.4 — 2026-11-01 (second charging power pair)

- Owner confirmed the official eLEKeeper app **saved 6930 W** after a 7000 W charging setpoint request; Modbus Friday charge raw 70. Earlier app confirmed raw50→4950 W. Both support discharge-calibrated **99 W per raw unit** for readback.
- Decoder presents modeled charge watts `raw×99` across the slider with flags distinguishing direct confirmed raw 50/70 from modeled other raw values. No claim that predicted values are individually verified or actual delivered electrical power.
- Dynamic read-only card displays canonical saved charging watts and modeled preview watts. Tests cover exact raw70 snapshot and estimated raw51 case.
- Frontend cache-bust path `v024`; integration version 0.2.4. All controls still local preview-only and no HA Modbus writes.

## 0.2.3 — 2026-11-01 (confirmed Friday charging readback)

- New official eLEKeeper ↔ read-only Modbus paired test: **Friday charge 22:00–22:40, saved 4950 W** appeared as raw 0x3604 enable 1, packed time 5632–5672, weekday/power combined **4146 = 0x1032** (weekday mask 16 Friday; raw 50).
- Existing Wednesday discharge 22:00–22:40 remains **1074 = 0x0432** (weekday 4; raw 50).
- Mode 1 Time-of-use and TOU fallback 1 Self-consumption confirmed at same time; enabled charge **1/7**, discharge **1/7**.
- Read-only decoder labels **Friday (16)** and **Wednesday (4)** and conservatively recognizes combined mask 20, without guessing any remaining weekday bits.
- Charge saved-power display **4950 W is verified for raw 50 only**; other charging percentages remain unverified in the UI, not extrapolated.
- Dynamic card now shows Friday checkbox selected for the observed charge slot, updated source settings and distinguishes unverified values.
- Fixed source slot mapping of displayed saved values for nonconsecutive physical slots.
- Exact-device register snapshot and new tests recorded in `docs/SAJ_APP_TOU_OBSERVATIONS.md` and `tests/test_ha_tou_protocol.py`.
- Existing HA v0.2.2 still needs an in-place upgrade to v0.2.3. **No Modbus writes, no HA mode switch or real charging controls.**

## 0.2.0 — 2026-11-01 (dynamic TOU dashboard and discovered monitor setup)

**Released in GitHub only; not installed on the owner's Kamrui yet. All editor controls are preview-only.**

- Created `custom_components/saj_h2_control_enhanced/frontend/saj-tou-dynamic-card.js`: dark-theme-compatible card that **discovers configured TOU devices and their renamed entities** through explicit `saj_tou_entry_id` and `saj_tou_role` attributes rather than fixed entity IDs.
- Shows current mode, non-scheduled fallback and live 0–7 charge/0–7 discharge schedules with 24-hour time inputs, seven weekday selections, percent/power sliders and dynamically added or removed draft slots.
- **No writes:** there is no Apply action, no HA service call and no Modbus write transport. Preview edits exist only in the browser session and remain clearly separate from inverter-saved state.
- Pristine drafts follow incoming official eLEKeeper/Modbus readback; edited drafts remain until the user explicitly reloads from the inverter.
- `config_flow.py` selects an already configured SAJ H2 Safe Monitor automatically at setup time; manual IP entry remains only as fallback. Existing installs retain their original config and entity unique IDs; coordinator may follow the uniquely matching Safe Monitor host/port.
- `frontend_setup.py` serves card JS from its bundled folder, adds a frontend resource and **attempts to create a separate SAJ TOU Control dashboard if absent**, without modifying any existing dashboard. Automatic dashboard creation is best effort; failures log and leave existing dashboards alone.
- Integration version bumped to **0.2.0**; preserved existing sensor unique IDs and read-only Modbus function 03 polling.
- Added JavaScript `node --check` to CI alongside the previous Python syntax, offline safety and no-Modbus-write tests.
- See [Dynamic dashboard v0.2.0 guide](docs/DYNAMIC_DASHBOARD_V020.md).

**Not yet verified:** Browser rendering/automatic dashboard creation against the owner's precise HA version. No physical inverter command testing; charge-side watt conversion and weekday bits except Wednesday remain unverified.

## 0.1.1 — 2026-11-01 (read-only TOU synchronization improvements)

- Compare **both entire schedule register blocks twice** during a single poll, not just mode and enable masks. A schedule changed by eLEKeeper while being read will be discarded and retried at the next poll.
- Track **active settings changes** separately from stale values in disabled slots. Avoid false alerts when unused memory contains old schedules.
- Record `last_device_change`, `last_changes`, and the running count of changed configurations as Home Assistant attributes. All changes are observations, not commands issued by HA.
- Add a conservative weekday label: **Wednesday** verified for raw mask `4`; other day masks are shown as unverified rather than guessed.
- Add [compact read-only TOU dashboard card](examples/tou-compact-card.yaml) showing mode, fallback, 0–7/7 schedule counts, full active rows and synchronization state.
- Add regression tests for external setting changes, inactive-slot noise, confirmed weekday decoding and observed raw power mapping.
- GitHub Actions: syntax and offline safety checks passed on the repaired code.
- Existing `saj_h2_safe` integration and SAJ Energy dashboard are **unchanged**. The new code is **not auto-installed** in Home Assistant.

**No new writable services or Modbus write methods. No change to battery/solar behaviour.**

### Updating the owner's existing 0.1.0 preview

When owner returns, copy **only** `custom_components/saj_h2_control_enhanced` from latest GitHub to the same directory on Kamrui and restart `homeassistant`. This is an in-place file upgrade: do **not** delete the integration entry or touch the separate `saj_h2_safe` directory. Existing entity IDs and their unique IDs have been preserved. Confirm the sync sensor's new `last_changes` and `last_device_change` attributes.

## 0.1.0 — 2026-11-01 (initial working field test)

- Owner successfully installed `saj_h2_control_enhanced` in HA.
- Separate `SAJ H2 TOU Readback` device created and returned mode `Time-of-use`, outside fallback `Self-consumption`, 0 enabled charge schedules, 1 enabled discharge schedule and readback OK.
- Schedule contents stored in sensor attributes; Wednesday 22:00–22:40 and 4950 W after the app-saved 5000 W request were established by raw Modbus readback and official eLEKeeper observation.
- Read-only Modbus function 03 and 120 s default refresh; no control/automation write functions.

## Future gates

1. Confirm live schedule attributes in HA match eLEKeeper after an externally initiated change, including no cache/rename mismatch.
2. Obtain independent readback evidence for charge power conversion and other weekday masks.
3. Expand reliable sensor continuity and safe debug diagnostics.
4. Only after model/firmware-specific verification, safe-stop proof and owner authorization consider any writable control experiments. Never command mode 2 Backup or 3 Off-grid/Passive.
