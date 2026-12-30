"""Regressions for origin policy."""

import json
import unittest
from pathlib import Path

from layeroriginmap import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="origin_policy"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class OriginPolicyTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("origin_policy.report"))
        self.assertEqual(data, example())

    def test_same_type_override_is_an_origin_error(self):
        result = analyze(dict(example(), allow_type_changes=True), ROOT)
        self.assertEqual(result["summary"]["type_conflicts"], 0)
        self.assertEqual(
            result["details"]["origin_errors"],
            [
                {
                    "path": "/model/timeout",
                    "expected": "base",
                    "actual": "local",
                    "reason": "wrong_origin",
                }
            ],
        )

    def test_removed_subtree_and_type_change(self):
        data = dict(
            example("flagged"), allow_type_changes=True, expected_origins={"/model/name": "base"}
        )
        got = analyze(data, ROOT)
        self.assertFalse(got["ok"])
        self.assertEqual(got["details"]["origin_errors"][0]["reason"], "missing_leaf")

    def test_escaped_keys_and_identical_replacement(self):
        data = {
            "layers": [{"id": "a", "config": {"a/b~": 1}}, {"id": "b", "config": {"a/b~": 1}}],
            "expected_origins": {"/a~1b~0": "b"},
        }
        self.assertTrue(analyze(data, ROOT)["ok"])
        data["expected_origins"]["/a~1b~0"] = "a"
        self.assertFalse(analyze(data, ROOT)["ok"])

    def test_invalid_rules_and_first_layer_depth_limit(self):
        for bad in [{}, None, {"a": "base"}, {"/x~2": "base"}, {"/x": "unknown"}]:
            with self.assertRaises(ValueError):
                analyze(dict(example(), expected_origins=bad), ROOT)
        deep = {}
        for _ in range(61):
            deep = {"nested": deep}
        with self.assertRaisesRegex(ValueError, "nesting"):
            analyze({"layers": [{"id": "a", "config": deep}]}, ROOT)
