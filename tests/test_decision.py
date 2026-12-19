"""Public examples exercise review, history and release safety."""
from datetime import date
from pathlib import Path
import unittest

from resumeos import model, privacy, ranking
from resumeos.decision import decide

ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return model.read_json(ROOT / "examples" / (name + ".synthetic.json"))


class Decisions(unittest.TestCase):
    def setUp(self):
        self.data = example("assessment")

    def test_exact_main_boundary(self):
        result = decide(dict(self.data, A=75, B=75))
        self.assertEqual(result["decision"], "MAIN")
        self.assertEqual(result["D"][0], 72)
        self.assertEqual(result["priority"][0], 76.5)

    def test_reserve_and_rounding(self):
        for fit, pay, expected in [(60, 4000, "RESERVE"), (74.999, 5000, "RESERVE"),
                                   (59.999, 5000, "DECLINE"), (90, 3999, "DECLINE")]:
            item = dict(self.data, A=fit, B=fit, pay={"confirmed": pay})
            self.assertEqual(decide(item)["decision"], expected)

    def test_salary_crossings(self):
        for pay in ([3800, 4100], [4500, 5200]):
            self.assertEqual(decide(dict(self.data, pay={"confirmed": pay}))["decision"], "CHECK")

    def test_estimate_and_unknown(self):
        for pay in ({}, {"estimate": 9000}):
            self.assertEqual(decide(dict(self.data, pay=pay))["decision"], "CHECK")

    def test_offer_overrides_band(self):
        self.data["pay"]["offer"] = 4100
        self.assertEqual(decide(self.data)["decision"], "RESERVE")

    def test_gate_precedence(self):
        self.data["gates"]["location"] = "CONDITIONAL"
        self.assertEqual(decide(self.data)["decision"], "CHECK")
        self.data["gates"]["posting"] = "FAIL"
        self.assertEqual(decide(self.data)["decision"], "DECLINE")

    def test_invalid_inputs(self):
        for bad in ([96, 65], -1, True, 101):
            with self.assertRaises(ValueError):
                decide(dict(self.data, A=bad))


class StrictWatch(unittest.TestCase):
    def setUp(self):
        self.role = example("job")
        self.obs = self.role["posting"]
        self.obs.update(first_check=self.obs["checked_on"],
                        application=dict(kind="form", matching=True, url=self.role["url"]+"/apply"))

    def check(self, history=()):
        prefs = model.preferences(model.read_json(ROOT / "config/preferences.example.json"))
        return ranking.watch([model.job(self.role)], prefs, [], date(2030, 1, 15),
                             strict=True, history=history)["open_roles"]

    def test_verified_route(self):
        self.assertEqual(len(self.check()), 1)
        self.obs["application"] = dict(kind="alternative", matching=True)
        self.assertEqual(len(self.check()), 1)

    def test_blocked(self):
        self.obs["application"]["kind"] = "blocked"
        self.assertFalse(self.check())

    def test_mismatch(self):
        self.obs["application"]["matching"] = False
        self.assertFalse(self.check())

    def test_closed(self):
        self.obs["status"] = "closed"
        self.assertFalse(self.check())

    def test_one_check(self):
        del self.obs["first_check"]
        self.assertFalse(self.check())

    def test_history(self):
        self.assertFalse(self.check([dict(url=self.role["url"]+"?utm_medium=mail")]))
        self.assertFalse(self.check([dict(employer=self.role["employer"], requisition_id="demo-01")]))
        self.assertTrue(self.check([dict(employer="Other firm", requisition_id="demo-01")]))


class Privacy(unittest.TestCase):
    def test_encoded_term(self):
        for term in (b"demo%20person", "demo \u200bperson".encode()):
            with self.assertRaises(privacy.PrivacyError):
                privacy.scan_text(term, "example", ["demo person"])

    def test_references(self):
        for value in ("libfile_" + "a"*30, "github" + ".com/demo"):
            with self.assertRaises(privacy.PrivacyError):
                privacy.scan_text(value.encode(), "example")
