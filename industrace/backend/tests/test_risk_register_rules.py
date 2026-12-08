# backend/tests/test_risk_register_rules.py
"""
Unit tests for the risk register suggestion rules and schema validation.

Runs with either:
    python -m unittest tests.test_risk_register_rules -v
    python -m pytest tests/test_risk_register_rules.py -v
"""
import unittest
import uuid

from app.services.risk_register_rules import (
    suggest_likelihood,
    suggest_impact,
    clamp_score,
)
from app.schemas.risk_register import RiskEntryCreate


def make_asset(**overrides):
    asset = {
        "asset_type_name": None,
        "asset_class": None,
        "business_criticality": None,
        "purdue_level": None,
        "remote_access": False,
        "remote_access_type": "none",
        "connection_count": 0,
        "sl_gap": 0,
    }
    asset.update(overrides)
    return asset


class TestSuggestLikelihood(unittest.TestCase):
    LIKELIHOOD_CASES = [
        # (name, asset_overrides, cve_max_cvss, kev_hits, expected)
        ("bare asset is base 1", {}, None, 0, 1),
        ("kev hits add 2", {}, None, 1, 3),
        ("kev 2 hits same as 1", {}, None, 2, 3),
        ("cvss 8.0 adds 1", {}, 8.0, 0, 2),
        ("cvss 8.5 adds 1", {}, 8.5, 0, 2),
        ("cvss 9.0 adds 2 total", {}, 9.0, 0, 3),
        ("cvss 9.8 adds 2 total", {}, 9.8, 0, 3),
        ("cvss 7.9 adds nothing", {}, 7.9, 0, 1),
        ("remote access adds 1", {"remote_access": True}, None, 0, 2),
        ("remote unattended adds 2 total", {"remote_access": True, "remote_access_type": "unattended"}, None, 0, 3),
        ("attended remote access adds only 1", {"remote_access": True, "remote_access_type": "attended"}, None, 0, 2),
        ("unattended without remote_access does NOT count", {"remote_access_type": "unattended"}, None, 0, 1),
        ("5 connections adds 1", {"connection_count": 5}, None, 0, 2),
        ("4 connections adds nothing", {"connection_count": 4}, None, 0, 1),
        ("sl_gap 1 adds 1", {"sl_gap": 1}, None, 0, 2),
        ("sl_gap 0 adds nothing", {"sl_gap": 0}, None, 0, 1),
        ("sl_gap 3 adds only 1", {"sl_gap": 3}, None, 0, 2),
        ("everything maxed clamps to 5", {"remote_access": True, "remote_access_type": "unattended", "connection_count": 12, "sl_gap": 2}, 9.9, 3, 5),
        ("full house without kev/cvss also clamps to 5", {"remote_access": True, "remote_access_type": "unattended", "connection_count": 5, "sl_gap": 1}, None, 0, 5),
        ("kev + cvss 9 combines to clamp 5", {}, 9.5, 1, 5),
        ("kev + cvss 8.5 = 4", {}, 8.5, 1, 4),
        ("kev + remote unattended = 5", {"remote_access": True, "remote_access_type": "unattended"}, None, 1, 5),
    ]

    def test_likelihood_ladder(self):
        for name, overrides, cvss, kev, expected in self.LIKELIHOOD_CASES:
            with self.subTest(case=name):
                final, inputs = suggest_likelihood(make_asset(**overrides), cvss, kev)
                self.assertEqual(expected, final)
                # inputs echo fidelity: final is present and consistent
                self.assertEqual(expected, inputs["final"])
                self.assertEqual(make_asset(**overrides)["remote_access_type"], inputs["remote_access_type"])
                self.assertEqual(make_asset(**overrides)["connection_count"], inputs["connections"])
                self.assertEqual(make_asset(**overrides)["sl_gap"], inputs["sl_gap"])

    def test_likelihood_inputs_keys(self):
        final, inputs = suggest_likelihood(
            make_asset(remote_access=True, remote_access_type="unattended", connection_count=7, sl_gap=2),
            9.1,
            2,
        )
        self.assertEqual(
            {"base", "kev_hits", "cvss_max", "cvss_bonus", "remote_access", "remote_access_type", "connections", "sl_gap", "final"},
            set(inputs.keys()),
        )
        self.assertEqual(1, inputs["base"])
        self.assertEqual(2, inputs["kev_hits"])
        self.assertEqual(9.1, inputs["cvss_max"])
        self.assertEqual(True, inputs["remote_access"])
        self.assertEqual("unattended", inputs["remote_access_type"])
        self.assertEqual(7, inputs["connections"])
        self.assertEqual(2, inputs["sl_gap"])
        self.assertEqual(5, inputs["final"])

    def test_likelihood_cvss_none_is_not_bonus(self):
        final, inputs = suggest_likelihood(make_asset(), None, 0)
        self.assertEqual(1, final)
        self.assertIsNone(inputs["cvss_max"])


class TestSuggestImpact(unittest.TestCase):
    IMPACT_CASES = [
        # (name, asset_overrides, expected)
        ("sis keyword wins at 5", {"asset_type_name": "SIS"}, 5),
        ("safety keyword wins at 5", {"asset_type_name": "Safety Instrumented System"}, 5),
        ("asset_class safety wins at 5", {"asset_class": "safety"}, 5),
        ("plc -> 4", {"asset_type_name": "PLC"}, 4),
        ("rtu -> 4", {"asset_type_name": "RTU"}, 4),
        ("ied -> 4", {"asset_type_name": "IED"}, 4),
        ("relay -> 4", {"asset_type_name": "Protection Relay"}, 4),
        ("hmi -> 4", {"asset_type_name": "HMI"}, 4),
        ("engineering -> 4", {"asset_type_name": "Engineering Workstation"}, 4),
        ("scada -> 4", {"asset_type_name": "SCADA Master"}, 4),
        ("historian -> 4", {"asset_type_name": "Historian"}, 4),
        ("server -> 4", {"asset_type_name": "Server"}, 4),
        ("switch -> 3", {"asset_type_name": "Ethernet Switch"}, 3),
        ("router -> 3", {"asset_type_name": "Router"}, 3),
        ("firewall -> 3", {"asset_type_name": "Firewall"}, 3),
        ("network keyword -> 3", {"asset_type_name": "Network Appliance"}, 3),
        ("sensor -> 2", {"asset_type_name": "Sensor"}, 2),
        ("unknown falls back to 3", {"asset_type_name": "Actuator"}, 3),
        ("none falls back to 3", {}, 3),
        ("plc + high criticality -> 5", {"asset_type_name": "PLC", "business_criticality": "high"}, 5),
        ("plc + critical criticality -> 5", {"asset_type_name": "PLC", "business_criticality": "critical"}, 5),
        ("sensor + critical criticality -> 3", {"asset_type_name": "Sensor", "business_criticality": "critical"}, 3),
        ("sensor + critical + purdue 0 -> 4", {"asset_type_name": "Sensor", "business_criticality": "critical", "purdue_level": 0}, 4),
        ("plc + purdue 1 -> 5", {"asset_type_name": "PLC", "purdue_level": 1}, 5),
        ("plc + purdue 2 -> 5", {"asset_type_name": "PLC", "purdue_level": 2}, 5),
        ("plc + purdue 3 -> 4", {"asset_type_name": "PLC", "purdue_level": 3}, 4),
        ("plc + purdue 2.0 float -> 5", {"asset_type_name": "PLC", "purdue_level": 2.0}, 5),
        ("plc + purdue string '1' -> 5", {"asset_type_name": "PLC", "purdue_level": "1"}, 5),
        ("plc + purdue string garbage -> 4", {"asset_type_name": "PLC", "purdue_level": "garbage"}, 4),
        ("safety + critical + purdue 0 clamps to 5", {"asset_type_name": "SIS Safety PLC", "business_criticality": "critical", "purdue_level": 0}, 5),
        ("case insensitive matching", {"asset_type_name": "plc-01", "business_criticality": "HIGH"}, 5),
    ]

    def test_impact_class_map(self):
        for name, overrides, expected in self.IMPACT_CASES:
            with self.subTest(case=name):
                final, inputs = suggest_impact(make_asset(**overrides))
                self.assertEqual(expected, final)

    def test_impact_inputs_echo(self):
        final, inputs = suggest_impact(
            make_asset(asset_type_name="PLC", business_criticality="high", purdue_level=2)
        )
        self.assertEqual(5, final)
        self.assertEqual(4, inputs["base"])
        self.assertEqual("high", str(inputs["business_criticality"]).lower())
        self.assertEqual(2.0, inputs["purdue_level"])
        self.assertEqual(1, inputs["criticality_bonus"])
        self.assertEqual(1, inputs["purdue_bonus"])
        self.assertEqual(5, inputs["final"])
        self.assertIn("matched_class", inputs)

    def test_clamp_score(self):
        self.assertEqual(1, clamp_score(0))
        self.assertEqual(1, clamp_score(-10))
        self.assertEqual(5, clamp_score(6))
        self.assertEqual(5, clamp_score(100))
        self.assertEqual(3, clamp_score(3))


class TestSchemaValidation(unittest.TestCase):
    def test_likelihood_zero_rejected(self):
        with self.assertRaises(Exception):
            RiskEntryCreate(asset_id=uuid.uuid4(), title="t", likelihood=0, impact=3)

    def test_likelihood_six_rejected(self):
        with self.assertRaises(Exception):
            RiskEntryCreate(asset_id=uuid.uuid4(), title="t", likelihood=6, impact=3)

    def test_impact_zero_rejected(self):
        with self.assertRaises(Exception):
            RiskEntryCreate(asset_id=uuid.uuid4(), title="t", likelihood=3, impact=0)

    def test_impact_six_rejected(self):
        with self.assertRaises(Exception):
            RiskEntryCreate(asset_id=uuid.uuid4(), title="t", likelihood=3, impact=6)

    def test_suggest_create_without_scores_ok(self):
        body = RiskEntryCreate(asset_id=uuid.uuid4(), title="t", suggest=True)
        self.assertTrue(body.suggest)
        self.assertIsNone(body.likelihood)
        self.assertIsNone(body.impact)

    def test_manual_create_keeps_provided_scores(self):
        body = RiskEntryCreate(asset_id=uuid.uuid4(), title="t", likelihood=2, impact=4)
        self.assertEqual(2, body.likelihood)
        self.assertEqual(4, body.impact)


class TestSuggestedInteraction(unittest.TestCase):
    """Boundary/edge cases where the rule tables interact."""

    def test_likelihood_monotonicity_with_kev(self):
        """KEV must never be lower than no-KEV at same exposure profile."""
        for overrides in (
            {"remote_access": True, "connection_count": 3},
            {},
            {"sl_gap": 1},
        ):
            with self.subTest(overrides=overrides):
                base_score, _ = suggest_likelihood(make_asset(**overrides), 7.0, 0)
                kev_score, _ = suggest_likelihood(make_asset(**overrides), 7.0, 1)
                self.assertLessEqual(base_score, kev_score)

    def test_likelihood_cvss_ladder_boundary(self):
        for cvss, expected in ((7.9, 1), (8.0, 2), (8.999, 2), (9.0, 3), (10.0, 3)):
            with self.subTest(cvss=cvss):
                final, inputs = suggest_likelihood(make_asset(), cvss, 0)
                self.assertEqual(expected, final)

    def test_impact_higher_criticality_never_lower(self):
        """Same asset class, critical >= high >= medium >= low (monotonicity)."""
        low = suggest_impact(make_asset(asset_type_name="PLC", business_criticality="low"))[0]
        med = suggest_impact(make_asset(asset_type_name="PLC", business_criticality="medium"))[0]
        high = suggest_impact(make_asset(asset_type_name="PLC", business_criticality="high"))[0]
        crit = suggest_impact(make_asset(asset_type_name="PLC", business_criticality="critical"))[0]
        self.assertEqual([4, 4, 5, 5], [low, med, high, crit])

    def test_impact_sis_already_max(self):
        for overrides in (
            {"asset_type_name": "SIS", "business_criticality": "low"},
            {"asset_type_name": "SIS", "business_criticality": "critical", "purdue_level": 0},
        ):
            with self.subTest(overrides=overrides):
                self.assertEqual(5, suggest_impact(make_asset(**overrides))[0])

    def test_purdue_bonus_only_exact_levels(self):
        for purdue, bonus in (("2.5", 0), ("0.0", 1), ("2", 1), (2.0, 1), (3, 0), (5, 0)):
            with self.subTest(purdue=purdue):
                _, inputs = suggest_impact(make_asset(asset_type_name="PLC", purdue_level=purdue))
                self.assertEqual(bonus, inputs["purdue_bonus"])

    def test_inputs_dict_roundtrip_traceable(self):
        """Every factor referenced in the final score is present for audit."""
        _, inputs = suggest_likelihood(
            make_asset(remote_access=True, remote_access_type="attended"), None, 1
        )
        self.assertIn("kev_hits", inputs)
        self.assertIn("remote_access_type", inputs)
        self.assertIn("final", inputs)
        self.assertGreaterEqual(inputs["final"], 3)


if __name__ == "__main__":
    unittest.main()
