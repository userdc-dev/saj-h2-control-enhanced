# Forecast learning visibility — v0.5.46–0.5.47

Installed v0.5.47 on 2026-12-27, about 12:33 Australia/Adelaide.

The owner's page appeared to lose its learning after a restart. Saved learning
was intact: 51 learned hours, 44 issued forecasts, validated seasonal factors
and 35 scored days. Earlier backups contained 49 hours; restoring one would
have discarded newer learning. No older learning store was restored.

Two failures combined:

1. Weather requests failed during startup (DNS/connection errors). Forecast
   coordinator data was empty, so the old dashboard fabricated zero learning
   from missing metadata. v0.5.46 provided a learning snapshot independent of
   weather, honest missing-data labels, and retention of validated calibration
   when a later scan failed or had insufficient data.
2. v0.5.46 still inherited CoordinatorEntity.available from weather success.
   Actual Home Assistant Entity.__async_calculate_state omits extra attributes
   when an entity is unavailable. This hid both the metadata and its discovery
   role; the dashboard could not find the sensor at all. The owner's screenshot
   correctly demonstrated that v0.5.46 had not resolved the problem.

v0.5.47 keeps the combined settings/learning entity available independently of
weather. Its numeric value is **unknown**, never zero, after a failed weather
refresh. Explicit weather_available, forecast_data_available and weather_error
attributes distinguish weather status from saved settings and learning. The
weather coordinator itself remains failed; this does not mark a failed fetch
successful or fabricate a forecast.

After restart the weather provider recovered. The existing scheduled historical
scan completed and validated a newer model: 71 eligible historical hours,
30.8% retrospective improvement, 42 scored days. Live learning remained 51 h.
The newer historic factors are a successful recalibration, not erased data.
An exact comparison against the preinstall backup confirmed the live hourly
factors, learned-hours count, all 44 issued prediction records and layout key
were unchanged. Existing Recorder history and monitor files were preserved.

Verification:

- 231 Python tests discovered: 229 passed, two POSIX-only skips. Windows tests
  require PYTHONUTF8=1 and the existing test-dependencies tzdata directory on
  PYTHONPATH. Frontend smoke and JavaScript syntax passed.
- A regression exercises the HA availability/attribute boundary, beyond simply
  checking the coordinator snapshot.
- An isolated process inside the installed HA container loaded the real saved
  learning, simulated a weather outage and called actual HA entity state
  calculation: unknown numeric state, 51 h, validated model, discoverable role,
  saved settings visible, weather_available false. No live coordinator/network
  or inverter was modified by this isolated test.
- Live browser displayed v0.5.47, 51 h, Validated, 42 saved predictions scored,
  8.97 kWh MAE, with weather forecasts present. The user subsequently navigated
  elsewhere; their navigation was left alone.
- HA config check passed, restart completed, installed hashes matched, and
  full Modbus double read before/after was identical: mode 0, fallback 1,
  both masks 0, TOU battery export permission 1, all stored slot words retained.

Preinstall backup: /config/.saj-h2-backups/verification-20261227T020144Z.
Workspace evidence: live-v0547-preinstall-backup.txt,
live-v0547-postinstall.txt, live-v0547-ha-metadata-regression.txt,
v0547-python-tests.txt. verify_forecast_metadata_ha.py contains the isolated
real-HA check. No inverter export-limit test was performed during this repair.
