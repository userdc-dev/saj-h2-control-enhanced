"""Register a dynamic SAJ TOU card and independent SAJ TOU dashboard.

Safe-by-default: only upgrade the generated card when its
exact stored layout matches. Never touch user-customized dashboards or SAJ Energy.
The card uses actual Home Assistant entity registry IDs and state attributes,
not assumed sensor names. Schedule drafts support opt-in validated writes; mode changes require confirmation; fallback supports confirmed live control.
"""
from pathlib import Path
import logging

from homeassistant.components.http import StaticPathConfig

_LOGGER = logging.getLogger(__name__)
CARD_URL = "/saj-h2-tou/v0549/saj-tou-dynamic-card.js"
CARD_PATH = "/saj-h2-tou/v0549/saj-tou-dynamic-card.js"
FLOW_CARD_URL = "/saj-h2-tou/v0549/saj-live-power-flow-card.js"
FLOW_CARD_PATH = "/saj-h2-tou/v0549/saj-live-power-flow-card.js"
# Keep resources saved by earlier releases valid after an in-place upgrade.
LEGACY_CARD_PATHS = (
    "/saj-h2-tou/v0527/saj-tou-dynamic-card.js",
    "/saj-h2-tou/v0531/saj-tou-dynamic-card.js",
    "/saj-h2-tou/v0547/saj-tou-dynamic-card.js",
)
DASHBOARD_PATH = "saj-tou-control"


async def async_register_frontend(hass):
    """Serve card via integration path; no manual /config/www copy."""
    try:
        frontend = Path(__file__).parent / "frontend"
        card_path = str(frontend / "saj-tou-dynamic-card.js")
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(CARD_PATH, card_path, False),
                *(StaticPathConfig(path, card_path, False) for path in LEGACY_CARD_PATHS),
                StaticPathConfig(FLOW_CARD_PATH, str(frontend / "saj-live-power-flow-card.js"), False),
            ]
        )
        # Home Assistant loads this URL as a global JS resource. The custom
        # card itself is inert until a dashboard places it.
        from homeassistant.components.frontend import add_extra_js_url
        add_extra_js_url(hass, CARD_URL)
        add_extra_js_url(hass, FLOW_CARD_URL)
        hass.data["saj_h2_control_enhanced_frontend_url"] = CARD_URL
        _LOGGER.info("Registered dynamic TOU card at %s", CARD_URL)
    except Exception:
        _LOGGER.exception(
            "Automatic TOU card registration unavailable. See manual resource instructions."
        )


async def async_ensure_dashboard(hass):
    """Create the dashboard or upgrade only an exact generated layout.

    Protects user-created dashboards. No broad edits or deletion.
    If a HA release changes internal collection APIs, log error and allow a
    manual one-card dashboard instead; do not fail inverter monitoring.
    """
    if hass.data.get("saj_h2_control_enhanced_frontend_url") != CARD_URL:
        return
    try:
        from .dashboard_title import generated_dashboard, migrate_generated_dashboard
        from homeassistant.components import frontend
        from homeassistant.components.lovelace import LOVELACE_DATA
        from homeassistant.components.lovelace.dashboard import (
            DashboardsCollection, LovelaceStorage
        )
        from homeassistant.components.lovelace.const import MODE_STORAGE
        lovelace = hass.data.get(LOVELACE_DATA)
        if lovelace is None:
            return

        # The panel URL, sidebar and other dashboards are never changed.
        # Never reset user cards or write to another dashboard.
        existing = lovelace.dashboards.get(DASHBOARD_PATH)
        if existing is not None:
            if existing.mode == MODE_STORAGE:
                try:
                    old_config = await existing.async_load(False)
                    updated = migrate_generated_dashboard(old_config)
                    if updated is not None:
                        await existing.async_save(updated)
                        _LOGGER.info(
                            "Updated generated SAJ TOU card to match %s", CARD_URL
                        )
                except Exception:
                    _LOGGER.exception(
                        "Unable to update generated SAJ TOU card; "
                        "preserved its configuration and controls"
                    )
            return

        collection = DashboardsCollection(hass)
        await collection.async_load()
        if any(item.get("url_path") == DASHBOARD_PATH
               for item in collection.async_items()):
            return
        record = await collection.async_create_item({
            "url_path": DASHBOARD_PATH,
            "title": "SAJ TOU Control",
            "icon": "mdi:battery-clock",
            "show_in_sidebar": True,
        })
        board = LovelaceStorage(hass, record)
        lovelace.dashboards[DASHBOARD_PATH] = board
        await board.async_save(generated_dashboard())
        frontend.async_register_built_in_panel(
            hass, "lovelace", frontend_url_path=DASHBOARD_PATH,
            require_admin=False, show_in_sidebar=True,
            sidebar_title="SAJ TOU Control",
            sidebar_icon="mdi:battery-clock",
            config={"mode": MODE_STORAGE}, update=False,
        )
        _LOGGER.info("Created a separate dynamically updating SAJ TOU dashboard")
    except Exception:
        _LOGGER.exception(
            "Automatic SAJ TOU dashboard creation unavailable. "
            "Existing dashboards are unchanged; add custom:saj-tou-dynamic-card manually."
        )
