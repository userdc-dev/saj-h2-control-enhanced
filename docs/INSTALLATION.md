# Installation and upgrades — one repository, no YAML

Everything needed is hosted in **this GitHub repository**: the SAJ H2 Control Enhanced integration, its dynamic dashboard/card and a bundled copy of the read-only SAJ H2 Safe Monitor (Live energy, battery, grid, consumption and forecast). **No second repository** is needed.

The original monitor remains its own Home Assistant integration domain (`saj_h2_safe`) to **preserve existing entity identities, config entries, dashboard references and historical data**. Keeping that domain is an internal compatibility detail, not an external download requirement.

## v0.5.19 solar forecast learning

Solar forecast now includes **Forecast learning & accuracy**. After updating, Home Assistant may scan its **existing hourly long-term statistics** automatically and approximately weekly. You can also choose a **30-day, 90-day, six-month or twelve-month history window** and select **Analyse past readings**. This calibrates read-only forecasts only; it does not adjust the inverter or affect existing schedules, cost settings, Historic Data or Energy sensors.

*Availability matters:* Home Assistant can't reconstruct months before the SAJ solar and battery SOC sensors started recording. A recently installed monitor may initially report no qualifying history. Previous-day forecast accuracy begins accumulating **from the time v0.5.19 starts saving genuine forecasts**, not retroactively. For details and backtest limitations see [Solar forecast learning](SOLAR_FORECAST_LEARNING.md).

## 1. Easiest installation: one copy/paste block (Linux / Docker)

SSH into the machine running Home Assistant, **replace `/home/USER/compose-files/homeassistant/config` with your real Home Assistant configuration directory**, then run:

```bash
curl -fL https://raw.githubusercontent.com/userdc-dev/saj-h2-control-enhanced/main/scripts/install.sh -o /tmp/install-saj-h2.sh &&
bash /tmp/install-saj-h2.sh /home/USER/compose-files/homeassistant/config &&
docker restart homeassistant
```

`USER` is a placeholder (not a literal or automatically discovered username). Docker configuration mounts differ: some installations do not use `compose-files/homeassistant/config` at all. Verify your config directory and change the full path if needed; also replace `homeassistant` with your actual Docker container name. For the original Kamrui host, the known working directory is `/home/kamrui/compose-files/homeassistant/config`. Home Assistant OS users should **not** run this Docker-specific command.

The installer:

1. Downloads the archive of **this repository only**.
2. Installs/upgrades the controller from `custom_components/saj_h2_control_enhanced`.
3. Installs the bundled `saj_h2_safe` monitoring integration **only if missing**. An existing monitor is **never overwritten**.
4. Creates a timestamped controller code backup in `.saj-h2-backups/` within the HA config directory before an upgrade.
5. Leaves `configuration.yaml`, existing dashboard layouts, saved config entries and inverter settings unchanged.

**No `--with-safe-monitor` flag is needed or supported.** The monitor is bundled by default. Optional advanced usage: `bash /tmp/install-saj-h2.sh /path/to/config --control-only` intentionally skips monitoring.

## 2. Complete setup in Home Assistant

After Home Assistant restarts:

1. Open **Settings → Devices & services → Add integration**.
2. Search **SAJ H2 Safe Monitor**. If you do not already have it configured, add it with the inverter's Modbus TCP IP and port **502**. An existing configuration should be reused, not deleted.
3. Search **SAJ H2 Control Enhanced**. Select the existing Safe Monitor entry (preferred), or manually enter the *same* inverter IP and port. Configure the integration.
4. Open the auto-created **SAJ TOU Control** sidebar dashboard (page title **SAJ H2 Control**).
5. Check **Last verified**, read-only Live energy readings and current operating mode. Draft a schedule without saving to test UI controls. **Do not perform a live write simply to test installation.**

### Add the standalone live-flow card

The integration registers **SAJ Live Power Flow** as a searchable Lovelace custom card. In any dashboard, choose **Edit dashboard → Add card**, search for **SAJ Live Power Flow**, and add it. Leave the configuration empty: the card discovers entities published by the SAJ energy bridge, including live power, battery SOC, stored energy and recorded today totals. It is read-only and does not make Modbus calls or change inverter settings.

For multiple SAJ systems, an optional explicit mapping can be used in the card editor's YAML mode:

```yaml
type: custom:saj-live-power-flow-card
entities:
  solar: sensor.example_solar_production_power
  home: sensor.example_home_consumption_power
  battery: sensor.example_battery_power
  soc: sensor.example_battery_state_of_charge
  grid: sensor.example_grid_signed_power
```

**Important:** This is one GitHub repo / one script, but currently **two HA configuration entries**. They retain separate domains to avoid breaking previous data and automations. Normal installs do not change the read-only monitor; the optional legacy dashboard retirement is documented below.

## 3. HACS / Marketplace option

The repository contains a root `hacs.json` and supports installing **SAJ H2 Control Enhanced** as a HACS custom Integration repository:

`https://github.com/userdc-dev/saj-h2-control-enhanced`

Install and restart, then configure the controller in Settings → Devices & services.

**Limit:** HACS installs the controller folder; it does **not** automatically install the additional `bundled_components/saj_h2_safe` directory. If the read-only monitor is already installed, it is reused. Otherwise, use the installer in section 1 for the **full** installation. You never need to visit or clone another GitHub repository. On Home Assistant OS without host shell/config access, use an appropriate supported file-management installation method to install the bundled monitor; HACS alone will not provide new Live energy sensors.

## 4. Built-in Energy, electricity prices and smarter forecasts

After configuring **both** integrations, your SAJ H2 Control dashboard now has **Energy & controls**, **Costs & savings** and **Solar forecast** tabs.

The Costs & savings tab includes a **full time-of-use rate editor**, supporting multiple import windows, weekend/weekday selections, standard and high export FiT windows, signed prices, and GST/extra levies. Follow the [Tariff setup guide](TIME_OF_USE_TARIFFS.md); every example value must be replaced with your actual retailer plan.

- In **Costs & savings**, configure your Peak/Off-peak/Solar sponge time windows, standard and special FiT periods, signed prices, daily supply and GST/other tax settings. Default prices are illustrative and not applied as real prices until confirmed.
- In **Settings → Dashboards → Energy**, select the new human-readable sensor aliases for solar, grid and battery using the [Energy & Costs setup guide](ENERGY_AND_COSTS.md). Grid-energy totals are estimates from recorded signed power; verify polarity with a known import/export condition before using them.
- The editable solar forecast learns gradually from qualified clear-sky hours; read-only SAJ monitor sensors and learning data are unchanged.
- If you configure Safe Monitor **after** the controller was already loaded, reload SAJ H2 Control Enhanced so it can attach its optional read-only energy accounting.

## 5. Check the result

| What to check | Expected |
|---|---|
| Integration dashboard | Sidebar **SAJ TOU Control**; page **SAJ H2 Control** |
| TOU settings | Current operating mode, outside-window fallback, charging/discharging schedules, readback timestamp |
| Live energy | Solar, House, Battery, Grid and Forecast when the bundled monitor is **configured and reporting** |
| Existing HA data | Old entities and dashboards remain; upgrades never remove saved config entries |
| Safety | No automatic Modbus writes; user actions require validation and confirmation |

Unavailable monitor sensors must display unavailable values, never fabricated zero readings. If readings are missing, confirm the Safe Monitor integration is configured, its Modbus IP is correct and it reports available entities. The dashboard reads those existing entities.

## 6. Upgrades and troubleshooting

- **Update using the same installation command** as section 1. Existing controller files are backed up. Existing `saj_h2_safe` files are preserved unchanged, including locally customized versions.
- **Old UI:** restart Home Assistant and hard-refresh the browser. Inspect the versioned frontend asset and HA logs if necessary.
- **Missing dashboard:** ensure the controller config flow completed; inspect the Home Assistant logs for dashboard setup errors.
- **Unavailable Live energy:** configure/verify `saj_h2_safe`, which is already supplied by this repo's installer. The TOU controls do not depend on energy sensors being available.
- **Write blocked:** check stale readback, active drafts, profile mismatch or a busy write lock. Start with read-only Refresh.
- **Ambiguous or partial schedule write:** do **not** retry blindly; re-read device state and compare with elekeeper first.

### Compatibility and safety

Supported live-write profile is the field-tested SAJ **H2-10K-S3-A / firmware v2.018**. Other models/firmware are blocked for writes until verified. Read-only data and test simulations do not prove a safe live write. Modes 2/3, BMS protections, reserve SOC, off-grid settings and export limits remain blocked. No startup, polling or scheduled Modbus writes. Multi-word schedule changes are not atomic; a failed write may have applied partly. Backing up integration code **does not undo changes made to the inverter**.

For engineering and hardware-test detail, read [DEVELOPER_HANDOFF.md](../DEVELOPER_HANDOFF.md).

## Checking the installed graph

After an update and restart, reopen **SAJ TOU Control → Energy → Historic Data**. The subtitle shows the browser's card version. The time selector has **+ / − / Reset** beside it. Controls stay disabled until readings arrive. Click a time and press **+** or drag over an interval to zoom.

On Docker, check the actual container with `docker exec homeassistant cat /config/custom_components/saj_h2_control_enhanced/manifest.json`. The version should match the graph subtitle. To pin the installer's archive to a particular build, set `SAJ_COMMIT` to its full 40-character commit SHA when running that same commit's installer. The script verifies the copied frontend files before reporting success.

If the versions differ, try a fresh private browser window. In the browser network panel look for `/saj-h2-tou/v0531/saj-tou-dynamic-card.js` for v0.5.31. If this URL fails after restart, review integration startup logs. If it loads, check whether an older dashboard resource also registers the legacy card. There is no need to delete integrations, clear Recorder history, or edit files in .storage.

The default SAJ dashboard uses `custom:saj-h2-control-v0531`. Only exact historical single-panel layouts and the unmodified v0.5.28/v0.5.29/v0.5.30 generated layouts migrate. The old `custom:saj-tou-dynamic-card` alias remains supported. If your dashboard is customised and an old resource owns that alias, change only the affected card's type to the current name in the dashboard editor. If rolling back to v0.5.28, restore `custom:saj-h2-control-v0528`; for earlier releases, restore the legacy type in the editor.


## Retiring the legacy SAJ Energy dashboard

Optional v0.5.30 migration for installations with the redundant SAJ Energy panel at `/saj-safe-monitor/monitor`. **Stop Home Assistant before running this command**; never edit live storage. Use the installer from the same pinned commit as the archive.

```bash
SAJ_HA_STOPPED=1 SAJ_COMMIT=<full-commit-sha> bash install.sh /path/to/homeassistant/config --retire-legacy-dashboard
```

The installer backs up the exact legacy dashboard index and layout, and disables only the recognized older monitor's dashboard creation function. The old layout remains on disk for recovery; its route is removed. It does not modify the TOU layout, other dashboards, resources, sensor code, Recorder or forecast storage. A customized legacy dashboard or unrecognized code is refused rather than overwritten. Restart HA normally; verify the SAJ Energy sidebar item is gone and SAJ TOU Control still displays live values and history. To restore, stop HA, restore the backed-up affected files from the reported directory, and restart. Normal installs do not retire the dashboard; no inverter settings are changed.
