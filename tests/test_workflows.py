"""Regression tests using fictional inputs only."""

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from resumeos import drafts, model, ranking

ROOT = Path(__file__).resolve().parents[1]
AS_OF = date(2030, 1, 15)


def example(name):
    return model.read_json(ROOT / "examples" / f"{name}.synthetic.json")


class Workflows(unittest.TestCase):
    def setUp(self):
        self.person = model.profile(example("profile"))
        self.evidence = model.bank(example("achievements"), self.person)
        self.job = model.job(example("job"))
        self.prefs = model.preferences(model.read_json(ROOT / "config/preferences.example.json"))

    def test_skill_scores_and_opportunity(self):
        result = ranking.rank_role(self.job, self.prefs, self.evidence, AS_OF)
        self.assertEqual(result["eligibility"], "PASS")
        self.assertEqual(result["candidate_fit"], 75)
        self.assertEqual(result["opportunity_value"], 73.33)
        self.assertEqual(result["application_priority"], 74.42)
        self.assertEqual(result["required"][1]["evidence_ids"], ["e-demo-02"])

    def test_gate_conflict_and_missing_data(self):
        self.prefs.update(allowed_employment=["permanent"], allowed_locations=["Alternate City"])
        self.job.pop("employment")
        result = ranking.rank_role(self.job, self.prefs, self.evidence, AS_OF)
        self.assertEqual(result["eligibility"], "FAIL")
        self.assertEqual({row["state"] for row in result["checks"]}, {"FAIL", "CONDITIONAL"})

    def test_salary_threshold_cases(self):
        self.prefs["minimum_salary"] = {"amount": 100, "currency": "USD", "period": "month"}
        self.prefs["target_salary"] = {"amount": 200, "currency": "USD", "period": "month"}
        for bounds, status in [((50, 90), "FAIL"), ((99, 150), "CONDITIONAL"), ((100, 200), "PASS")]:
            with self.subTest(bounds=bounds):
                self.job["salary"] = {"min": bounds[0], "max": bounds[1],
                                      "currency": "USD", "period": "month"}
                result = ranking.rank_role(self.job, self.prefs, self.evidence, AS_OF)
                self.assertEqual(result["eligibility"], status)
        self.assertEqual(result["opportunity_inputs"]["compensation"], 75)
        self.job["salary"]["period"] = "year"
        result = ranking.rank_role(self.job, self.prefs, self.evidence, AS_OF)
        self.assertIsNone(result["opportunity_inputs"]["compensation"])
        self.assertEqual(result["eligibility"], "CONDITIONAL")

    def test_unavailable_scores_are_null(self):
        self.job["required_skills"] = []
        self.job["preferred_skills"] = []
        self.job["opportunity"] = {}
        result = ranking.rank_role(self.job, self.prefs, self.evidence, AS_OF)
        for field in ("candidate_fit", "opportunity_value", "application_priority"):
            self.assertIsNone(result[field])

    def test_preferences_change_ranking(self):
        roles = example("jobs")[:1]
        higher = {**roles[0], "id": "fictional-extra", "opportunity": {"scope": 100},
                  "required_skills": ["unmatched"], "preferred_skills": []}
        self.assertEqual(ranking.rank([*roles, higher], self.prefs, self.evidence, AS_OF)[0]["id"],
                         "fictional-001")
        self.prefs["fit_weight"] = 0
        # Both rows remain subject to eligibility before score sorting.
        higher["required_skills"] = []
        self.assertEqual(ranking.rank([*roles, higher], self.prefs, self.evidence, AS_OF)[0]["id"],
                         "fictional-extra")

    def test_invalid_inputs(self):
        self.job["salary"] = {"min": 8, "max": 7, "currency": "USD", "period": "hour"}
        with self.assertRaises(model.InputError):
            model.job(self.job)
        with self.assertRaises(model.InputError):
            model.bank([{**self.evidence[0], "experience_id": "missing"}], self.person)
        with self.assertRaises(model.InputError):
            model.preferences({"fit_weight": True})
        with self.assertRaises(model.InputError):
            model.iso_date("2030-2-2", "Date")
        with self.assertRaises(model.InputError):
            ranking.rank([example("job"), example("job")], {}, [], AS_OF)

    def test_json_duplicate_keys_and_nonfinite_numbers(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "input.json"
            for invalid in ('{"id": 1, "id": 2}', '{"score": NaN}'):
                path.write_text(invalid, encoding="utf-8")
                with self.assertRaises(model.InputError):
                    model.read_json(path)

    def test_watch_dedupes_and_holds_unknown_stale_and_seen(self):
        roles = [model.job(item) for item in example("jobs")]
        report = ranking.watch(roles, self.prefs, self.evidence, AS_OF)
        self.assertEqual([row["id"] for row in report["open_roles"]], ["fictional-001"])
        self.assertEqual(report["open_roles"][0]["duplicate_ids"], ["fictional-001-copy"])
        self.assertEqual([row["id"] for row in report["held"]], ["fictional-002", "fictional-003"])
        seen = ranking.watch(roles, self.prefs, self.evidence, AS_OF, seen=("fictional-001-copy",))
        self.assertFalse(seen["open_roles"])
        self.assertEqual(seen["held"][0]["reason"], "Already tracked.")

    def test_watch_holds_closed_or_nonmatching_direct_observations(self):
        original = copy.deepcopy(self.job)
        for change in ({"status": "closed"},
                       {"source_url": "https://careers.example.invalid/roles/fictional-other"},
                       {"checked_on": "2030-01-16"}):
            role = copy.deepcopy(original)
            role["posting"].update(change)
            self.assertFalse(ranking.watch([role], {}, [], AS_OF)["open_roles"])

    def test_watch_holds_newer_closure_and_same_day_conflict(self):
        other = copy.deepcopy(self.job)
        other.update(id="fictional-alias")
        other["posting"]["status"] = "closed"
        report = ranking.watch([self.job, other], {}, [], AS_OF)
        self.assertIn("Conflicting", report["held"][0]["reason"])
        self.job["posting"]["checked_on"] = "2030-01-14"
        report = ranking.watch([self.job, other], {}, [], AS_OF)
        self.assertEqual(report["held"][0]["id"], "fictional-alias")

    def test_deadline_is_inclusive(self):
        self.job["deadline"] = AS_OF.isoformat()
        self.assertTrue(ranking.watch([self.job], {}, [], AS_OF)["open_roles"])
        self.job["deadline"] = "2030-01-14"
        self.assertFalse(ranking.watch([self.job], {}, [], AS_OF)["open_roles"])
        self.assertEqual(ranking.rank_role(self.job, {}, [], AS_OF)["eligibility"], "FAIL")

    def test_all_six_layouts_and_factual_scope(self):
        outputs = [drafts.cv(self.person, self.evidence, self.job, name) for name in model.TEMPLATES]
        self.assertEqual(len(set(outputs)), 6)
        for content in outputs:
            self.assertIn("Sample Candidate", content)
            self.assertRegex(content, r"### Neighborhood Workshop Toolkit[^\n]*\n\nProject\n")
            self.assertNotIn("unfinished exercise", content)
            self.assertNotIn("$identity", content)
        self.assertLess(outputs[0].index("Employment history"), outputs[0].index("Projects"))
        self.assertLess(outputs[2].index("Education"), outputs[2].index("Employment history"))

    def test_letter_needs_relevant_evidence_and_preserves_context(self):
        content = drafts.letter(self.person, self.evidence, self.job)
        self.assertIn("Library Program Coordinator", content)
        self.assertIn("**Project**", content)
        with self.assertRaises(model.InputError):
            drafts.letter(self.person, [], self.job)

    def test_qa_detects_changed_claims_and_reports_gaps(self):
        self.job["required_skills"].append("training design")
        document = drafts.cv(self.person, self.evidence, self.job, "chronological")
        clean = drafts.audit("cv", document, self.person, self.evidence, self.job, "chronological")
        self.assertTrue(clean["matches_current_inputs"])
        self.assertEqual(clean["required_skills_to_review"], ["training design"])
        altered = drafts.audit("cv", document.replace("six", "sixty"), self.person,
                               self.evidence, self.job, "chronological")
        self.assertEqual(altered["status"], "review_required")

    def test_interview_has_star_and_gap(self):
        self.job["required_skills"].append("training design")
        notes = drafts.interview(self.person, self.evidence, self.job)
        self.assertIn("**Situation**", notes)
        self.assertIn("**Evidence gap**", notes)
        self.assertIn("e-demo-01", notes)

    def test_cli_blank_init_and_draft_qa(self):
        def run(*args, expected=0):
            result = subprocess.run(
                [sys.executable, "-B", "-m", "resumeos", *args], cwd=ROOT, capture_output=True,
                text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            return result.stdout

        with tempfile.TemporaryDirectory() as work:
            directory = Path(work) / "new"
            run("init", str(directory))
            self.assertEqual(model.read_json(directory / "profile.json")["name"], "")
            self.assertEqual(model.read_json(directory / "achievements.json"), [])
            self.assertTrue((directory / "Application Tracker.xlsx").is_file())
            run("init", str(directory), expected=2)

            document = directory / "draft.md"
            common = ("--job", str(ROOT / "examples/job.synthetic.json"),
                      "--profile", str(ROOT / "examples/profile.synthetic.json"),
                      "--evidence", str(ROOT / "examples/achievements.synthetic.json"))
            run("cv", *common, "--template", "portfolio", "--out", str(document))
            run("cv", *common, "--template", "portfolio", "--out", str(document), expected=2)
            result = run("qa", *common, "--kind", "cv", "--template", "portfolio",
                         "--document", str(document))
            self.assertTrue(json.loads(result)["matches_current_inputs"])


if __name__ == "__main__":
    unittest.main()
