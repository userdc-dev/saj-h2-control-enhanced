"""Versioned, provider-neutral discovery/readback. No networking or device writes."""
from datetime import datetime, timezone
from copy import deepcopy
import math

from .const import DOMAIN

API_VERSION = 1
AUTOMATION_ENTITIES = {
    "interface": "Automation interface",
    "action_status": "Battery action status",
    "action_direction": "Battery action direction",
    "action_start": "Battery action planned start",
    "action_end": "Battery action planned end",
    "action_duration": "Battery action duration",
    "action_delay": "Battery action start delay",
    "restoration_status": "Battery settings restoration",
    "tou_settings": "Automation TOU schedules",
    "export_control": "Solar export control readiness",
}
SETTING_ROLES = ("operating_mode", "outside_schedule", "charge_count", "discharge_count",
                 "charge_schedules", "discharge_schedules", "sync_status")
TELEMETRY_ROLES = ("solar_production_power", "home_consumption_power", "battery_power",
                   "battery_state_of_charge", "grid_signed_power", "grid_import_power", "grid_export_power")
ACTIVE = frozenset(("waiting", "arming", "scheduled", "running", "stopping", "recovering", "review"))


def automation_unique_id(entry_id, role):
    if role not in AUTOMATION_ENTITIES:
        raise ValueError("Unknown automation role")
    return f"{entry_id}_automation_{role}"


def normalize_price(value, unit):
    """Normalize signed quoted energy rates. Does not turn wholesale into retail."""
    if type(value) not in (int, float):
        raise ValueError("Price must be a finite number")
    try:
        numeric = float(value)
    except OverflowError as exc:
        raise ValueError("Price is out of range") from exc
    if not math.isfinite(numeric): raise ValueError("Price must be a finite number")
    factors = {"AUD/kWh": 1, "c/kWh": .01, "AUD/MWh": .001}
    if unit not in factors:
        raise ValueError("Explicit supported price unit required")
    result = numeric * factors[unit]
    if not math.isfinite(result):
        raise ValueError("Price is out of range")
    return result


def action_snapshot(coordinator):
    dispatch = getattr(coordinator, "vpp_dispatch", None)
    if dispatch is None:
        return {"status": "unavailable"}
    result = dispatch.status()
    if not getattr(dispatch, "trusted", False):
        result["status"] = "review"
    return result


def settings_snapshot(coordinator):
    if not coordinator.last_update_success or not coordinator.data:
        return None
    data = coordinator.data
    config = data["config"]
    def direction(name):
        slots = config.charge_slots if name == "charge" else config.discharge_slots
        return {
            "enabled_mask": config.charge_mask if name == "charge" else config.discharge_mask,
            "slots": [dict(slot.as_dict(discharge=name == "discharge"), enabled=slot.enabled)
                      for slot in slots],
        }
    return {
        "verified_at": data["timestamp"].isoformat(),
        "mode_raw": config.mode, "mode": config.mode_text,
        "outside_tou_raw": config.fallback, "outside_tou": config.fallback_text,
        "battery_export_permission_raw": data.get("tou_export_permission"),
        "charge": direction("charge"), "discharge": direction("discharge"),
    }


def restoration_state(action):
    status = action.get("status", "unavailable")
    if status == "review": return "needs_attention"
    if status == "stopped_with_changes" or action.get("external_changes_preserved") is True:
        return "external_changes_kept"
    if status == "waiting": return "not_started"
    if status in ACTIVE: return "pending"
    if action.get("exact_restoration") is True: return "restored"
    if status == "completed": return "completed_recorded"
    if status == "stopped": return "stopped_recorded"
    return status


def planned_timestamp(value):
    if not isinstance(value, str): return None
    try:
        parsed = datetime.fromisoformat(value)
        return parsed.astimezone(timezone.utc) if parsed.tzinfo is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def export_control_snapshot(coordinator):
    return deepcopy(getattr(coordinator, "export_control_inspection", None) or {
        "status": "not_verified", "checked_at": None, "read_only": True,
        "write_sent": False, "live_export_control_enabled": False,
        "live_pv_curtailment_enabled": False,
    })


def interface_contract(coordinator, lookup):
    """lookup(domain, platform, unique_id) resolves actual renamed HA entity IDs."""
    entry_id = coordinator.entry.entry_id
    sensor = lambda unique: lookup("sensor", DOMAIN, unique)
    return {
        "api_version": API_VERSION, "entry_id": entry_id, "read_only": True, "write_sent": False,
        "entities": {
            "automation": {role: sensor(automation_unique_id(entry_id, role)) for role in AUTOMATION_ENTITIES},
            "settings": {role: sensor(f"{entry_id}_{role}") for role in SETTING_ROLES},
            "telemetry": {role: sensor(f"{entry_id}_energy_bridge_{role}") for role in TELEMETRY_ROLES},
            "solar_forecast": sensor(f"{entry_id}_editable_forecast"),
        },
        "actions": {
            "start": {"action": f"{DOMAIN}.start_vpp_action", "response_required": True,
                "fields": {"entry_id": entry_id, "direction": ["charge", "discharge"],
                    "duration_minutes": {"min": 1, "max": 1440, "integer": True},
                    "delay_minutes": {"min": 0, "max": 1440, "integer": True},
                    "confirmation": "START TEMPORARY BATTERY ACTION AND RESTORE MY SETTINGS"}},
            "stop": {"action": f"{DOMAIN}.stop_vpp_action", "response_required": True, "fields": {"entry_id": entry_id}},
            "plan_schedules": f"{DOMAIN}.plan_schedules",
            "apply_schedules": f"{DOMAIN}.apply_schedules",
            "check_mode": f"{DOMAIN}.preview_mode_change",
            "set_self_consumption": f"{DOMAIN}.supervised_self_consumption_pilot",
            "set_tou": f"{DOMAIN}.supervised_tou_pilot",
            "set_outside_tou": f"{DOMAIN}.supervised_outside_tou_fallback",
            "set_tou_battery_export": f"{DOMAIN}.supervised_tou_battery_export",
            "inspect_export_control": {"action": f"{DOMAIN}.inspect_export_control", "read_only": True,
                "response_required": True, "fields": {"entry_id": entry_id}},
        },
        "capabilities": {
            "noninteractive_service_calls": True, "slots_per_direction": 7,
            "schedule_resolution_seconds": 60, "midnight_pause_seconds": 60,
            "power_target": "grid_import_export", "fixed_battery_watts": False,
            "maximum_target_percent": 100, "display_watts_per_percent": 99,
            "automatic_settings_restore": True, "home_assistant_required_for_cleanup": True,
            "price_optimizer_installed": False, "external_load_control_installed": False,
            "automatic_price_dispatch_enabled": False,
            "export_control_inspection": True, "site_export_limit_control": False,
            "pv_curtailment_control": False,
        },
        "conventions": {
            "battery_power_w": "positive_discharge_negative_charge",
            "grid_power_w": "positive_import_negative_export_provisional",
            "grid_polarity_field_verified": False,
            "weekday_bits": {"Mon": 1, "Tue": 2, "Wed": 4, "Thu": 8, "Fri": 16, "Sat": 32, "Sun": 64},
            "sunday_execution_field_verified": False,
            "timestamps": "ISO8601_with_timezone; planned_window_is_not_measured_execution",
            "restoration_success": "exact_restoration_true; legacy_completed_recorded_has_no_new_verification_flag",
            "commands": "serialized_with_manual_controls; fresh_checks_per_write; no_blind_retries",
        },
        "price_adapter_contract": {
            "version": 1, "connected": False, "normalized_unit": "AUD/kWh",
            "required_fields": ["source", "basis", "currency", "unit", "start", "end", "issued_at", "kind"],
            "basis": ["retail", "wholesale"], "kind": ["current", "forecast"],
            "separate_channels": ["import_cost", "export_revenue"],
            "negative_import": "credit_per_imported_kWh_before_any_excluded_charges",
            "negative_export": "cost_per_exported_kWh",
            "wholesale_is_not_retail": True, "stale_or_missing_data": "no_new_price_dispatch",
        },
        "current_action": action_snapshot(coordinator),
        "current_settings": settings_snapshot(coordinator),
        "last_export_inspection": export_control_snapshot(coordinator),
    }
