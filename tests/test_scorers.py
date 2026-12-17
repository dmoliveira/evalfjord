import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from score import plan_digest, score_plan
from scorers import (
    ScorerDependencyError,
    score_example,
    summarize,
)
import plan as planner


class AdapterGoldenTests(unittest.TestCase):
    def test_banking77_golden_outcomes(self):
        record = {"category": "cash_withdrawal"}
        labels = {"cash_withdrawal", "cash_deposit"}
        self.assertEqual(
            score_example("banking77", record, "CASH WITHDRAWAL", labels=labels).status,
            "correct",
        )
        self.assertEqual(
            score_example("banking77", record, "cash deposit", labels=labels).status,
            "incorrect",
        )
        self.assertEqual(
            score_example("banking77", record, "I don't know", labels=labels).status,
            "abstained",
        )
        self.assertEqual(
            score_example("banking77", record, "unknown", labels=labels).status,
            "abstained",
        )
        self.assertEqual(
            score_example("banking77", record, "cash deposit\ncash withdrawal", labels=labels).status,
            "invalid",
        )
        self.assertEqual(
            score_example("banking77", {}, "cash_withdrawal", labels=labels).status,
            "invalid",
        )
        malformed = score_example(
            "banking77", record, "not a label", labels=labels
        )
        self.assertEqual(malformed.status, "invalid")
        self.assertEqual(malformed.reference, "cash_withdrawal")
        report = summarize("banking77", [malformed], labels=labels)
        self.assertEqual(report["per_label"]["cash_withdrawal"]["support"], 1)
        self.assertEqual(report["per_label"]["cash_withdrawal"]["f1"], 0)

    def test_clinc150_golden_outcomes_including_oos(self):
        record = {"intent": "oos"}
        labels = {"cash_withdrawal", "oos"}
        self.assertEqual(
            score_example("clinc150", record, "out of scope", labels=labels).status,
            "correct",
        )
        self.assertEqual(
            score_example("clinc150", record, "cash_withdrawal", labels=labels).status,
            "incorrect",
        )
        self.assertEqual(
            score_example("clinc150", record, "", labels=labels).status,
            "abstained",
        )
        self.assertEqual(
            score_example("clinc150", record, "not a label", labels=labels).status,
            "invalid",
        )

    def test_gsm8k_golden_outcomes(self):
        record = {"answer": "Arithmetic work. #### 42"}
        self.assertEqual(
            score_example("gsm8k", record, "Work: 6 times 7.\n#### 42").status,
            "correct",
        )
        self.assertEqual(
            score_example("gsm8k", record, "The final answer is 41.").status,
            "incorrect",
        )
        self.assertEqual(
            score_example("gsm8k", record, "I don't know").status,
            "abstained",
        )
        self.assertEqual(
            score_example("gsm8k", record, "No number was provided.").status,
            "invalid",
        )

    def test_bbh_boolean_golden_outcomes(self):
        record = {"target": "True"}
        self.assertEqual(score_example("bbh", record, "Answer: TRUE.").status, "correct")
        self.assertEqual(score_example("bbh", record, "False").status, "incorrect")
        self.assertEqual(score_example("bbh", record, None).status, "abstained")
        self.assertEqual(score_example("bbh", record, "True and false").status, "invalid")
        self.assertEqual(score_example("bbh", record, 7).status, "invalid")

    def test_ifeval_golden_outcomes_and_bad_metadata(self):
        record = {
            "prompt": "Write a short response.",
            "instruction_id_list": ["keywords:existence"],
            "kwargs": [{"keywords": ["fjord"]}],
        }
        correct = score_example("ifeval", record, "A fjord is a sea inlet.")
        self.assertEqual(correct.status, "correct")
        self.assertEqual(correct.strict, (True,))
        self.assertEqual(correct.loose, (True,))
        self.assertEqual(score_example("ifeval", record, "A mountain lake.").status, "incorrect")
        self.assertEqual(score_example("ifeval", record, None).status, "abstained")
        self.assertEqual(score_example("ifeval", record, 9).status, "invalid")

        malformed = dict(record, instruction_id_list=["unknown:rule"])
        self.assertEqual(score_example("ifeval", malformed, "text").status, "invalid")
        malformed = dict(record, kwargs=[])
        self.assertEqual(score_example("ifeval", malformed, "text").status, "invalid")

    def test_ifeval_common_rules(self):
        cases = [
            (
                "length_constraints:number_words",
                {"num_words": 2, "relation": "at least"},
                "two words",
                "correct",
            ),
            (
                "detectable_format:json_format",
                {},
                '```json\n{"ok": true}\n```',
                "correct",
            ),
            (
                "punctuation:no_comma",
                {},
                "one, two",
                "incorrect",
            ),
            (
                "startend:quotation",
                {},
                '"quoted"',
                "correct",
            ),
        ]
        for instruction_id, args, response, expected in cases:
            with self.subTest(instruction_id=instruction_id):
                record = {
                    "instruction_id_list": [instruction_id],
                    "kwargs": [args],
                }
                self.assertEqual(score_example("ifeval", record, response).status, expected)

    def test_ifeval_optional_language_dependency_is_explicit(self):
        record = {
            "instruction_id_list": ["language:response_language"],
            "kwargs": [{"language": "en"}],
        }
        with patch.dict(sys.modules, {"langdetect": None}):
            with self.assertRaises(ScorerDependencyError):
                score_example("ifeval", record, "This is English.")


class ScoringPipelineTests(unittest.TestCase):
    def test_plan_to_report_with_synthetic_local_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / "cache"
            registry = root / "registry"
            cache.mkdir()
            registry.mkdir()

            contents = {
                "banking77": b"text,category\nsynthetic alpha,alpha\n",
                "clinc150": json.dumps({
                    "test": [["synthetic request", "alpha"]],
                    "oos_test": [["synthetic unsupported request", "oos"]],
                }).encode(),
                "gsm8k": b'{"question":"synthetic arithmetic","answer":"work #### 7"}\n',
                "bbh": json.dumps({
                    "examples": [{"input": "synthetic boolean", "target": "True"}]
                }).encode(),
                "ifeval": json.dumps({
                    "key": 0,
                    "prompt": "synthetic instruction",
                    "instruction_id_list": ["keywords:existence"],
                    "kwargs": [{"keywords": ["fjord"]}],
                }).encode() + b"\n",
            }
            rows = {
                "banking77": 1,
                "clinc150": 2,
                "gsm8k": 1,
                "bbh": 1,
                "ifeval": 1,
            }
            locks = {}
            for task, data in contents.items():
                (cache / task).write_bytes(data)
                locks[task] = {
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "rows": rows[task],
                }
            (registry / "locks.json").write_text(json.dumps(locks), encoding="utf-8")

            cases = [
                {"id": "banking77", "part": "csv", "index": 0},
                {"id": "clinc150", "part": "test", "index": 0},
                {"id": "clinc150", "part": "oos_test", "index": 0},
                {"id": "gsm8k", "part": "jsonl", "index": 0},
                {"id": "bbh", "part": "examples", "index": 0},
                {"id": "ifeval", "part": "jsonl", "index": 0},
            ]
            plan = {
                "plan_version": 1,
                "profile": "tiny",
                "seed": "golden",
                "requested": len(cases),
                "actual": len(cases),
                "counts": {
                    "banking77": 1,
                    "clinc150": 2,
                    "gsm8k": 1,
                    "bbh": 1,
                    "ifeval": 1,
                },
                "sha256": {task: lock["sha256"] for task, lock in locks.items()},
                "cases": cases,
            }
            plan["plan_sha256"] = plan_digest(plan)
            predictions = [
                {"response": "alpha"},
                {"response": "alpha"},
                {"response": "oos"},
                {"response": "#### 7"},
                {"response": "True"},
                {"response": "A fjord is a landform."},
            ]

            report = score_plan(plan, predictions, root=root)
            self.assertTrue(report["plan_hash_verified"])
            serialized = json.dumps(report)
            self.assertNotIn("synthetic", serialized)
            self.assertNotIn("fjord", serialized)
            self.assertEqual(report["tasks"]["banking77"]["accuracy"], 1.0)
            self.assertEqual(report["tasks"]["clinc150"]["oos_recall"], 1.0)
            self.assertEqual(report["tasks"]["gsm8k"]["accuracy"], 1.0)
            self.assertEqual(report["tasks"]["bbh"]["accuracy"], 1.0)
            self.assertEqual(report["tasks"]["ifeval"]["strict_prompt_accuracy"], 1.0)

            plan_path = root / "plan.json"
            predictions_path = root / "predictions.jsonl"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            predictions_path.write_text(
                "".join(json.dumps(item) + "\n" for item in predictions),
                encoding="utf-8",
            )
            process = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).resolve().parents[1] / "scripts" / "score.py"),
                    str(plan_path),
                    str(predictions_path),
                    "--root",
                    str(root),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            cli_report = json.loads(process.stdout)
            self.assertEqual(cli_report["plan_sha256"], report["plan_sha256"])
            self.assertNotIn("synthetic", process.stdout)

    def test_pipeline_rejects_bad_plan_hash_and_prediction_count(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "registry").mkdir()
            (root / "cache").mkdir()
            data = b"text,category\nsample,alpha\n"
            (root / "cache" / "banking77").write_bytes(data)
            lock = {"sha256": hashlib.sha256(data).hexdigest(), "rows": 1}
            (root / "registry" / "locks.json").write_text(
                json.dumps({"banking77": lock}), encoding="utf-8"
            )
            plan = {
                "plan_version": 1,
                "sha256": {"banking77": lock["sha256"]},
                "cases": [{"id": "banking77", "part": "csv", "index": 0}],
                "plan_sha256": "0" * 64,
            }
            with self.assertRaisesRegex(ValueError, "plan_sha256"):
                score_plan(plan, [{"response": "alpha"}], root=root)

            plan.pop("plan_sha256")
            with self.assertRaisesRegex(ValueError, "prediction count"):
                score_plan(plan, [], root=root)

            report = score_plan(
                plan, [{"error": "timeout"}], root=root
            )
            self.assertFalse(report["plan_hash_verified"])
            result = report["tasks"]["banking77"]
            self.assertEqual(result["attempted"], 1)
            self.assertEqual(result["valid"], 0)
            self.assertEqual(result["status_counts"]["failed"], 1)
            self.assertEqual(result["failed"], 1)
            self.assertEqual(result["per_label"]["alpha"]["support"], 1)
            self.assertEqual(result["per_label"]["alpha"]["f1"], 0)

            (root / "cache" / "banking77").write_bytes(data + b"tampered")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                score_plan(plan, [{"response": "alpha"}], root=root)


class SyntheticPlannerProfileTests(unittest.TestCase):
    def test_all_six_profile_sizes_are_prefixes_and_hashed(self):
        original_locks = planner.locks
        original_profiles = planner.profiles
        original_rows = planner.rows
        try:
            row_count = 3_210
            planner.locks = {
                "banking77": {"rows": row_count, "sha256": "a" * 64}
            }
            planner.profiles = {
                "tiny": {"cases": 100},
                "small": {"cases": 300},
                "medium": {"cases": 1_000},
                "large": {"cases": 3_000},
                "xlarge": {"cases": 10_000},
                "full": {"cases": None},
            }
            planner.rows = lambda _task: (
                ("csv", index, f"label_{index % 77}")
                for index in range(row_count)
            )

            previous = []
            for size, profile in planner.profiles.items():
                result = planner.plan(size, ["banking77"], "42")
                self.assertEqual(result["cases"][:len(previous)], previous)
                self.assertEqual(
                    result["actual"],
                    min(profile["cases"] or row_count, row_count),
                )
                self.assertEqual(result["plan_sha256"], planner.plan_digest(result))
                self.assertEqual(
                    len({(case["id"], case["part"], case["index"]) for case in result["cases"]}),
                    result["actual"],
                )
                previous = result["cases"]
        finally:
            planner.locks = original_locks
            planner.profiles = original_profiles
            planner.rows = original_rows


if __name__ == "__main__":
    unittest.main()
