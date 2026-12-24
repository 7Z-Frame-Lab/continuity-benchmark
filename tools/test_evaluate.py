"""Tests for the continuity scorer. Run with python tools/test_evaluate.py."""

import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

if __package__:
    from . import evaluate as ev
else:
    import evaluate as ev


def edit(shot, value, field="coat"):
    return {"shot": shot, "field": field, "value": value}


def shot(i, coat):
    return {
        "id": f"S0{i}", "time": f"00:0{i}", "framing": "Wide",
        "action": "The train passes.", "dialogue": "",
        "state": {"coat": coat, "sky": "Night"},
    }


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.story = {
            "title": "Departure", "logline": "Waiting by the tracks.",
            "shots": [shot(1, "Grey"), shot(2, "Offscreen"), shot(3, "Grey")],
            "cases": [
                {"id": "wardrobe", "title": "Coat", "instruction": "Change Grey to Teal.",
                 "patch": [edit("S01", "Teal"), edit("S03", "Teal")]},
                {"id": "sky", "title": "Sky", "instruction": "Dawn in the last shot.",
                 "patch": [edit("S03", "Dawn", "sky")]},
            ],
        }
        self.pred = {"cases": [
            {"id": "sky", "patch": [edit("S03", "Dawn", "sky")]},
            {"id": "wardrobe", "patch": [edit("S03", "Teal"), edit("S01", "Teal")]},
        ]}

    def test_controls(self):
        original = copy.deepcopy(self.story)
        runs = ev.evaluate(self.story)["runs"]
        self.assertEqual(runs["no_change"]["summary"], {
            "expected": 3, "correct": 0, "missed": 3, "wrong": 0, "unwanted": 0,
            "perfectCases": 0, "exactCaseRate": 0.0,
        })
        self.assertEqual(runs["first_only"]["summary"]["exactCaseRate"], 0.5)
        self.assertEqual(runs["all_shots"]["summary"]["unwanted"], 3)
        self.assertEqual(runs["reference"]["summary"]["exactCaseRate"], 1.0)
        self.assertEqual(self.story, original)
        self.assertNotIn("candidate", runs)

    def test_unordered_predictions_and_no_op(self):
        self.pred["cases"][1]["patch"].append(edit("S02", "Offscreen"))
        runs = ev.evaluate(self.story, self.pred)["runs"]
        self.assertEqual(runs["candidate"], runs["reference"])

    def test_disjoint_misses_wrong_values_and_unwanted_changes(self):
        self.pred["cases"][1]["patch"] = [
            edit("S01", "Grey"), edit("S02", "Teal"),
            edit("S03", "Blue"), edit("S03", "Dawn", "sky"),
        ]
        result = ev.evaluate(self.story, self.pred)["runs"]["candidate"]
        self.assertEqual(result["cases"][0], {
            "id": "wardrobe", "expected": 2, "correct": 0, "missed": 1,
            "wrong": 1, "unwanted": 2, "perfect": False,
        })
        self.assertEqual(result["summary"]["exactCaseRate"], 0.5)
        self.assertTrue(result["cases"][1]["perfect"])

    def test_broadcast_skips_already_matching_values(self):
        self.story["shots"][1]["state"]["coat"] = "Teal"
        row = ev.evaluate(self.story)["runs"]["all_shots"]["cases"][0]
        self.assertEqual(row["unwanted"], 0)
        self.assertTrue(row["perfect"])

    def test_rejects_bad_candidate_cases(self):
        a, b = self.pred["cases"]
        for obj in [
            {}, [], {"cases": [a]}, {"cases": [a, a, b]}, {"cases": "bad"},
            {"cases": [a, {**b, "id": "unknown"}]},
            {"cases": [a, {**b, "id": 17}]}, {"cases": [a, {**b, "extra": 1}]},
        ]:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                ev.evaluate(self.story, obj)

    def test_rejects_bad_assignments(self):
        for patch in [
            None, "bad", [{}], [None], [edit("S00", "Grey")],
            [edit("S01", "Blue", "missing")], [edit("S01", 3)],
            [edit("S01", " ")], [edit(None, "Red")],
            [{**edit("S01", "Blue"), "extra": True}],
            [edit("S01", "Grey"), edit("S01", "Blue")],
        ]:
            self.pred["cases"][1]["patch"] = patch
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                ev.evaluate(self.story, self.pred)

    def test_rejects_bad_fixtures(self):
        for change in [
            lambda d: d.update(cases=[]),
            lambda d: d["shots"][0].update(id="S02"),
            lambda d: d["shots"][0].update(state={"missing": "Grey"}),
            lambda d: d["shots"][1]["state"].update(coat=False),
            lambda d: d["cases"][0].update(patch=[]),
            lambda d: d["cases"][0].update(patch=[edit("S01", "Grey")]),
            lambda d: d["cases"][0].update(patch=[edit("S02", "A"), edit("S02", "B")]),
        ]:
            fixture = copy.deepcopy(self.story)
            change(fixture)
            with self.subTest(fixture=fixture), self.assertRaises(ValueError):
                ev.evaluate(fixture)

    def test_cli_export_and_scoring(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as scratch:
            base = Path(scratch)
            data, prompts = base / "story.json", base / "prompts.json"
            candidate, report = base / "candidate.json", base / "report.json"
            self.story["cases"][0]["notes"] = "Private reference notes"
            data.write_text(ev.as_json(self.story), encoding="utf-8-sig")
            candidate.write_text(ev.as_json(self.pred), encoding="utf-8")
            args = ["--data", str(data), "--candidate", str(candidate)]
            ev.main(args + ["--export-prompts", str(prompts), "--output", str(report)])
            self.assertEqual(ev.read_json(report), ev.evaluate(self.story, self.pred))
            visible = ev.read_json(prompts)
            self.assertEqual(visible["shots"], self.story["shots"])
            self.assertEqual(set(visible["cases"][0]), {"id", "title", "instruction"})
            captured = io.StringIO()
            with contextlib.redirect_stdout(captured):
                ev.main(args)
            self.assertEqual(json.loads(captured.getvalue()), ev.read_json(report))

    def test_cli_rejects_malformed_files_and_output_collisions(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as scratch:
            data = Path(scratch) / "input.json"
            original = ev.as_json(self.story)
            data.write_text(original, encoding="utf-8")
            pred = Path(scratch) / "test.json"
            for text in ('{"cases":[],"cases":[]}', "{", "null"):
                pred.write_text(text, encoding="utf-8")
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    ev.main(["--data", str(data), "--candidate", str(pred)])
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                ev.main(["--data", str(data), "--output", str(data)])
            self.assertEqual(data.read_text(encoding="utf-8"), original)
            with self.assertRaises(ValueError):
                ev.check_paths([data], [pred, pred])


if __name__ == "__main__":
    unittest.main()
