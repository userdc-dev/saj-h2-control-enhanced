"""Migrations of the integration-owned Lovelace dashboard.

Never overwrite an unrelated/custom dashboard. Match generated layouts exactly.
"""
from copy import deepcopy

OLD_VIEW_TITLE = "Time of Use"
NEW_VIEW_TITLE = "SAJ H2 Control"
DASHBOARD_TITLE = "SAJ TOU Control"
CARD_TYPE = "custom:saj-tou-dynamic-card"
MANAGED_TYPE = "custom:saj-h2-control-v0528"


def migrate_generated_view_title(config):
    """Return updated config or None when no safe legacy match is present."""
    if not isinstance(config, dict):
        return None
    if config.get("title") != DASHBOARD_TITLE:
        return None
    views = config.get("views")
    if not isinstance(views, list) or len(views) != 1:
        return None
    view = views[0]
    if not isinstance(view, dict):
        return None
    if (
        view.get("title") != OLD_VIEW_TITLE
        or view.get("path") != "tou"
        or view.get("type") != "panel"
        or view.get("cards") != [{"type": CARD_TYPE}]
    ):
        return None
    updated = deepcopy(config)
    updated["views"][0]["title"] = NEW_VIEW_TITLE
    return updated


def generated_dashboard():
    """Build a fresh dashboard using the current card registration."""
    return {
        "title": DASHBOARD_TITLE,
        "views": [{
            "title": NEW_VIEW_TITLE,
            "path": "tou",
            "icon": "mdi:clock-outline",
            "type": "panel",
            "cards": [{"type": MANAGED_TYPE}],
        }],
    }


def migrate_generated_dashboard(config):
    """Only the two exact historical defaults are owned by this integration."""
    legacy = generated_dashboard()
    view = legacy["views"][0]
    view["cards"] = [{"type": CARD_TYPE}]
    normalized = migrate_generated_view_title(config) or config
    return generated_dashboard() if normalized == legacy else None
