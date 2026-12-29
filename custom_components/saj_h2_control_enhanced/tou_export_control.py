"""Explicit single-word TOU battery-to-grid permission control.

SAJ H2 protocol 2022-12-02, Chinese p46 / English p56: 0x3660
TimeBatdischar: allow battery discharge to grid in TOU, 0=no, 1=yes.
This is separate from TOU periods, outside-window fallback and export limits.
Never invoked by polling, schedule saves, startup, timers or VPP dispatch.
"""
import asyncio
import inspect
import logging

from pymodbus.client import AsyncModbusTcpClient

from .const import UNIT_ID
from .schedule_transaction import read_full, validate_snapshot, active_rows, _expected_rows

EXPORT_PERMISSION_ADDR = 0x3660
CONFIRMATIONS = {
    0: "I BLOCK BATTERY EXPORT DURING TOU",
    1: "I ALLOW BATTERY EXPORT DURING TOU",
}
_LOGGER = logging.getLogger(__name__)


class TOUExportError(RuntimeError):
    """A permission change was blocked or requires manual review."""


async def read_export_permission(client):
    reader = client.read_holding_registers
    unit = "device_id" if "device_id" in inspect.signature(reader).parameters else "slave"
    reply = await reader(address=EXPORT_PERMISSION_ADDR, count=1, **{unit: UNIT_ID})
    if reply is None or reply.isError() or len(reply.registers) != 1:
        raise TOUExportError("TOU battery-export permission read unavailable")
    value = reply.registers[0]
    if type(value) is not int or value not in (0, 1):
        raise TOUExportError("Unsupported TOU battery-export permission value")
    return value


async def _snapshot(client):
    reader = client.read_holding_registers
    unit = "device_id" if "device_id" in inspect.signature(reader).parameters else "slave"
    async def profile_words(address, count):
        reply = await reader(address=address, count=count, **{unit: UNIT_ID})
        if (reply is None or reply.isError() or len(reply.registers) != count or
                any(type(v) is not int or not 0 <= v <= 65535 for v in reply.registers)):
            raise TOUExportError("Device identity/firmware read unavailable")
        return tuple(reply.registers)
    identity = await profile_words(0x8F00, 3)
    firmware = await profile_words(0x8F17, 6)
    # Commissioned raw identity and main/control revisions from the actual
    # H2-10K-S3-A. Caller-supplied model strings alone never authorize a write.
    if identity != (91, 9900, 0) or firmware[:2] != (5042, 2018):
        raise TOUExportError("Live identity/firmware does not match the commissioned inverter profile")
    permission = await read_export_permission(client)
    snapshot = validate_snapshot(await read_full(client))
    if permission != await read_export_permission(client):
        raise TOUExportError("TOU export permission changed during readback")
    for slots in (snapshot[2].charge_slots, snapshot[2].discharge_slots):
        if any(s.enabled and (not 1 <= s.day_mask <= 127 or s.start >= s.end) for s in slots):
            raise TOUExportError("Invalid active schedule; export change blocked")
    return snapshot, permission, identity, firmware


async def run_export_control(
    *, host, port, target, expected_permission, expected_mode, expected_fallback,
    expected_charge, expected_discharge, confirmation, device_model, control_firmware,
    client_factory=AsyncModbusTcpClient, sleep=asyncio.sleep,
):
    """One FC06 attempt only; compare full raw schedules/mode/fallback after it."""
    if type(target) is not int or target not in (0, 1):
        raise TOUExportError("TOU export permission must be 0 or 1")
    if type(expected_permission) is not int or expected_permission != 1 - target:
        raise TOUExportError("Expected permission must be the opposite verified value")
    if (type(expected_mode) is not int or expected_mode not in (0, 1) or
            type(expected_fallback) is not int or expected_fallback not in (0, 1)):
        raise TOUExportError("Unsupported expected operating mode or fallback")
    if confirmation != CONFIRMATIONS[target]:
        raise TOUExportError("Exact target-specific export confirmation required")
    if device_model != "H2-10K-S3-A" or control_firmware != "v2.018":
        raise TOUExportError("Unsupported inverter hardware profile")
    if type(host) is not str or not host or type(port) is not int or not 1 <= port <= 65535:
        raise TOUExportError("Invalid inverter connection")
    attempted = False
    client = client_factory(host, port=port, timeout=5, retries=0)
    try:
        charge_expected, discharge_expected = _expected_rows(expected_charge), _expected_rows(expected_discharge)
        if not await client.connect():
            raise TOUExportError("Cannot connect for TOU export preflight")
        before = await _snapshot(client)
        config = before[0][2]
        if (before[1] != expected_permission or config.mode != expected_mode or
                config.fallback != expected_fallback or
                active_rows(config, "charge") != charge_expected or
                active_rows(config, "discharge") != discharge_expected):
            raise TOUExportError("Inverter configuration changed; reload before changing export permission")
        if await _snapshot(client) != before:
            raise TOUExportError("Concurrent inverter change before write; blocked")
        writer = client.write_register
        unit = "device_id" if "device_id" in inspect.signature(writer).parameters else "slave"
        attempted = True
        reply = await writer(address=EXPORT_PERMISSION_ADDR, value=target, **{unit: UNIT_ID})
        if reply is None or reply.isError():
            raise TOUExportError("Export write acknowledgement missing; state uncertain, do not retry")
        for check in range(6):
            if check:
                await sleep(2)
            after = await _snapshot(client)
            if after[0] != before[0] or after[2:] != before[2:]:
                raise TOUExportError("Mode, fallback or raw schedules changed; stop and inspect elekeeper")
            if after[1] == target:
                return {
                    "status": "TOU_EXPORT_VERIFIED_BY_MODBUS", "write_sent": True,
                    "before_permission_raw": expected_permission, "after_permission_raw": target,
                    "mode_unchanged": True, "fallback_unchanged": True,
                    "charge_and_discharge_unchanged": True, "verification_checks": check + 1,
                    "message": "TOU battery-to-grid permission verified; existing inverter limits still apply.",
                }
        raise TOUExportError("Export write not verified; state uncertain, do not retry")
    except asyncio.CancelledError:
        if attempted:
            _LOGGER.warning("TOU export write cancelled after attempt; manual readback required, no retry")
        raise
    except Exception as exc:
        if attempted:
            _LOGGER.warning("TOU export write attempted; manual readback required, no retry: %s", exc)
            raise TOUExportError("TOU export state uncertain; do not retry; inspect elekeeper. " + str(exc)) from exc
        if isinstance(exc, TOUExportError):
            raise
        raise TOUExportError("Export preflight failed before any write: " + str(exc)) from exc
    finally:
        client.close()
