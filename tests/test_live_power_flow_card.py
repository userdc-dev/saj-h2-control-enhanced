"""Static regressions for the standalone searchable Lovelace flow card."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / "custom_components" / "saj_h2_control_enhanced" / "frontend" / "saj-live-power-flow-card.js"
SETUP = ROOT / "custom_components" / "saj_h2_control_enhanced" / "frontend_setup.py"


class LivePowerFlowCard(unittest.TestCase):
    def test_card_is_served_and_registered_for_picker(self):
        card = CARD.read_text()
        setup = SETUP.read_text()
        self.assertIn("saj-live-power-flow-card.js", setup)
        self.assertIn("FLOW_CARD_URL", setup)
        self.assertIn('const CARD_TYPE = "saj-live-power-flow-card"', card)
        self.assertIn('name: "SAJ Live Power Flow"', card)
        self.assertIn("window.customCards", card)
        self.assertIn('getStubConfig() { return {title: "Live Power Flow"}; }', card)

    def test_card_discovers_energy_roles_and_is_read_only(self):
        card = CARD.read_text()
        for role in (
            "solar_production_power", "home_consumption_power", "battery_power",
            "battery_state_of_charge", "grid_signed_power",
        ):
            self.assertIn(role, card)
        self.assertIn("saj_energy_role", card)
        self.assertIn("today_kwh", card)
        self.assertNotIn("callService", card)
        self.assertNotIn("callWS", card)


if __name__ == "__main__":
    unittest.main()
