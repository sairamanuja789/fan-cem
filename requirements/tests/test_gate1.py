"""Checks on the Gate 1 data, model and generated reports. Standard library only."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "requirements"))
import airflow_model as model  # noqa: E402
import build_requirements as reqs  # noqa: E402

SPEC = reqs.load("requirements.json")
BY_ID = {r["id"]: r for r in SPEC["requirements"]}


class Requirements(unittest.TestCase):
    def test_file_is_valid(self):
        self.assertEqual(reqs.problems(SPEC), [])

    def test_validator_catches_defects(self):
        def broken(change):
            spec = copy.deepcopy(SPEC)
            change(spec["requirements"])
            return " ".join(reqs.problems(spec))
        self.assertIn("duplicate id", broken(lambda r: r.append(r[0])))
        self.assertIn("missing verify", broken(lambda r: r[0].pop("verify")))
        self.assertIn("weaker than its threshold", broken(lambda r: r[0].update(target=200)))
        self.assertIn("no file behind it", broken(lambda r: r[0].update(evidence="simulated", evidence_file="reports/missing.md")))
        self.assertIn("evidence without a result", broken(lambda r: r[0].update(evidence="analytical", result="")))
        self.assertIn("nothing has been measured", broken(lambda r: r[0].update(evidence="measured")))

    def test_targets_agree_with_each_other(self):
        air, power, sv = (BY_ID[i]["target"] for i in ("PERF-01", "PERF-02", "PERF-03"))
        self.assertAlmostEqual(air / power, sv, places=2)

    def test_threshold_is_the_gazetted_five_star_limit(self):
        self.assertEqual(BY_ID["PERF-03"]["threshold"], 6.5)
        self.assertGreaterEqual(BY_ID["PERF-01"]["target"] / BY_ID["PERF-02"]["threshold"], 6.5)

    def test_dc_budget_follows_from_the_wall_limit(self):
        self.assertEqual(BY_ID["PERF-04"]["target"], round(model.dc_from_ac(BY_ID["PERF-02"]["target"])))

    def test_boost_stays_inside_the_power_limit(self):
        self.assertLessEqual(BY_ID["CTRL-02"]["target"], BY_ID["PERF-02"]["target"])
        self.assertAlmostEqual(1.1 ** 3, 1.33, places=2)  # the figure quoted as its basis


class Airflow(unittest.TestCase):
    def test_supply_table_is_reproduced_at_measured_points(self):
        for ac, dc in model.TI_230V:
            self.assertAlmostEqual(model.dc_from_ac(ac), dc)
        with self.assertRaises(ValueError):
            model.dc_from_ac(60)

    def test_scaling_is_reversible(self):
        self.assertAlmostEqual(model.air_at(model.power_at(250, 235, 35), 235, 35), 250)

    def test_renesa_halo_by_hand(self):
        self.assertAlmostEqual(model.power_at(250, 235, 35), 42.14, places=2)

    def test_disc_power_by_hand(self):
        # area 1.13097 m2, 250 CMM = 4.1667 m3/s, so v = 3.6842 m/s and 2*1.2*A*v^3 = 135.7 W
        self.assertAlmostEqual(model.disc_power(250, 1200), 135.7, delta=0.2)

    def test_no_published_fan_already_meets_the_target(self):
        for row in model.evaluate()["rows"]:
            self.assertGreater(row["power_at_target"][0], 35, row["name"])


class Reports(unittest.TestCase):
    def test_generated_reports_match_their_sources(self):
        gate = ROOT / "reports/gate-1"
        self.assertEqual((gate / "requirements-matrix.md").read_text(), reqs.render(SPEC))
        self.assertEqual((gate / "feasibility.md").read_text(), model.render(model.evaluate()))

    def test_every_competitor_cites_a_known_source(self):
        data = reqs.load("competitors.json")
        for fan in data["fans"]:
            self.assertTrue(fan["sources"], fan["name"])
            self.assertTrue(set(fan["sources"]) <= set(data["sources"]), fan["name"])


if __name__ == "__main__":
    unittest.main()
