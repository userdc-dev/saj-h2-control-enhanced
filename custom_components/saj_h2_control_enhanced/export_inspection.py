"""On-demand FC03 inspection. No export/PV limit write implementation exists."""
from datetime import datetime, timezone
import inspect

from pymodbus.client import AsyncModbusTcpClient
from .const import UNIT_ID
from .tou_export_control import _snapshot

EXPORT_BLOCK = 0x365A
DOCUMENTED_MODES = {0: "disabled", 1: "total_power", 2: "phase_current", 3: "phase_power"}


class ExportInspectionError(RuntimeError):
    pass


async def inspect_export_controls(*, host, port, client_factory=AsyncModbusTcpClient):
    """Double-read candidate words between unchanged commissioned snapshots."""
    if type(host) is not str or not host or type(port) is not int or not 1 <= port <= 65535:
        raise ExportInspectionError("Invalid inverter connection")
    client = client_factory(host, port=port, timeout=5, retries=0)
    try:
        if not await client.connect():
            raise ExportInspectionError("Cannot reach inverter for export inspection")
        baseline = await _snapshot(client)
        reader = client.read_holding_registers
        unit = "device_id" if "device_id" in inspect.signature(reader).parameters else "slave"
        async def read():
            reply = await reader(address=EXPORT_BLOCK, count=3, **{unit: UNIT_ID})
            if (reply is None or reply.isError() or len(reply.registers) != 3 or
                any(type(n) is not int or not 0 <= n < 65535 for n in reply.registers)):
                raise ExportInspectionError("Candidate export-control read unavailable")
            words = tuple(reply.registers)
            if words[2] not in DOCUMENTED_MODES:
                raise ExportInspectionError("Export-control mode does not match the documented candidate map")
            return words
        first, second = await read(), await read()
        if first != second:
            raise ExportInspectionError("Export-control values changed during inspection")
        if baseline != await _snapshot(client):
            raise ExportInspectionError("Inverter profile or TOU settings changed during inspection")
        return {
            "status": "readable_unverified", "checked_at": datetime.now(timezone.utc).isoformat(),
            "read_only": True, "write_sent": False, "consistent_double_read": True,
            "tou_and_profile_unchanged": True,
            "raw": {"power_limit_0x365a": first[0], "current_limit_0x365b": first[1], "mode_0x365c": first[2]},
            "documented_mode_candidate": DOCUMENTED_MODES[first[2]],
            "mapping_status": "older_H2_S2_protocol_candidate_not_commissioned_on_this_firmware",
            "power_unit_verified": False, "export_limit_w": None,
            "pv_generation_limit_register_identified": False,
            "live_export_control_enabled": False, "live_pv_curtailment_enabled": False,
            "profile": {"identity": list(baseline[2]), "firmware": list(baseline[3])},
        }
    finally:
        client.close()
