#!/usr/bin/env python3
"""Score a saved plan against local, checksum-verified predictions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from scorers import (
    SUPPORTED_TASKS,
    Score,
    ScorerDependencyError,
    score_example,
    summarize,
)


class EvaluationError(ValueError):
    """The plan, local data cache, or predictions do not match the protocol."""


def plan_digest(plan: Mapping[str, Any]) -> str:
    body = {key: value for key, value in plan.items() if key != "plan_sha256"}
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def read_jsonl(data: bytes, name: str) -> list[dict[str, Any]]:
    records = []
    try:
        for line_number, line in enumerate(data.decode("utf-8").splitlines(), 1):
            if not line.strip():
                raise EvaluationError(f"{name} has a blank line at {line_number}")
            value = json.loads(line)
            if not isinstance(value, dict):
                raise EvaluationError(f"{name} line {line_number} must be an object")
            records.append(value)
    except UnicodeDecodeError as exc:
        raise EvaluationError(f"{name} is not UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise EvaluationError(f"{name} has invalid JSON at line {line_number}") from exc
    return records


def _load_source(root: Path, task: str, lock: Mapping[str, Any]):
    path = root / "cache" / task
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise EvaluationError(f"missing local cache file for {task}: {path}") from exc
    digest = hashlib.sha256(data).hexdigest()
    if digest != lock.get("sha256"):
        raise EvaluationError(f"checksum mismatch for cache/{task}")

    if task == "banking77":
        try:
            rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
        except (UnicodeDecodeError, csv.Error) as exc:
            raise EvaluationError("banking77 cache is not valid CSV") from exc
        records = {"csv": rows}
        labels = set()
        for row in rows:
            label = row.get("category")
            if not isinstance(label, str) or not label:
                raise EvaluationError("banking77 CSV row is missing its category")
            labels.add(label)
        actual_rows = len(rows)
    elif task == "clinc150":
        try:
            source = json.loads(data)
            records = {
                "test": source["test"],
                "oos_test": source["oos_test"],
            }
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
            raise EvaluationError("clinc150 cache has an invalid schema") from exc
        labels = set()
        for part in records.values():
            for row in part:
                if (
                    not isinstance(row, list)
                    or len(row) < 2
                    or not isinstance(row[1], str)
                    or not row[1]
                ):
                    raise EvaluationError("clinc150 row is missing its intent label")
                labels.add(row[1])
        actual_rows = sum(len(part) for part in records.values())
    elif task == "bbh":
        try:
            source = json.loads(data)
            examples = source["examples"]
            if not isinstance(examples, list):
                raise TypeError("examples must be an array")
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
            raise EvaluationError("bbh cache has an invalid schema") from exc
        records = {"examples": examples}
        labels = set()
        actual_rows = len(examples)
    elif task in {"gsm8k", "ifeval"}:
        records = {"jsonl": read_jsonl(data, f"{task} cache")}
        labels = set()
        actual_rows = len(records["jsonl"])
    else:
        raise EvaluationError(f"no scorer data adapter for {task}")

    expected_rows = lock.get("rows")
    if actual_rows != expected_rows:
        raise EvaluationError(
            f"row count mismatch for {task}: expected {expected_rows}, found {actual_rows}"
        )
    return records, labels


def _reference(
    task: str,
    case: Mapping[str, Any],
    datasets: Mapping[str, Any],
) -> Mapping[str, Any]:
    part = case.get("part")
    index = case.get("index")
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise EvaluationError("plan case index must be a non-negative integer")
    rows = datasets.get(part)
    if not isinstance(rows, list) or index >= len(rows):
        raise EvaluationError(f"plan case is outside the {task}/{part} pool")
    row = rows[index]

    if task == "banking77":
        if part != "csv" or not isinstance(row, dict):
            raise EvaluationError("banking77 plan must reference CSV rows")
        return row
    if task == "clinc150":
        if part not in {"test", "oos_test"} or not isinstance(row, list) or len(row) < 2:
            raise EvaluationError("clinc150 plan must reference test or oos_test rows")
        return {"intent": row[1]}
    if task == "bbh":
        if part != "examples" or not isinstance(row, dict):
            raise EvaluationError("BBH plan must reference examples")
        return row
    if task in {"gsm8k", "ifeval"}:
        if part != "jsonl" or not isinstance(row, dict):
            raise EvaluationError(f"{task} plan must reference JSONL rows")
        return row
    raise EvaluationError(f"no scorer data adapter for {task}")


def score_plan(
    plan: Mapping[str, Any],
    predictions: list[Any],
    *,
    root: Path,
) -> dict[str, Any]:
    """Evaluate a plan without exposing raw examples or model responses."""
    cases = plan.get("cases")
    source_hashes = plan.get("sha256")
    if not isinstance(cases, list) or not cases:
        raise EvaluationError("plan must contain a non-empty cases array")
    if not isinstance(source_hashes, dict):
        raise EvaluationError("plan must include source SHA-256 values")
    if len(predictions) != len(cases):
        raise EvaluationError(
            f"prediction count {len(predictions)} does not match plan count {len(cases)}"
        )

    locks_path = root / "registry" / "locks.json"
    try:
        locks = json.loads(locks_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EvaluationError("cannot read registry/locks.json") from exc

    if not all(
        isinstance(case, dict) and isinstance(case.get("id"), str)
        for case in cases
    ):
        raise EvaluationError("every plan case must have a task ID")
    tasks = {case["id"] for case in cases}
    if not tasks:
        raise EvaluationError("plan has no supported task IDs")
    unsupported = tasks - SUPPORTED_TASKS
    if unsupported:
        raise EvaluationError(
            "no scorer is implemented for: " + ", ".join(sorted(unsupported))
        )

    digest_verified = False
    computed_plan_hash = plan_digest(plan)
    claimed_plan_hash = plan.get("plan_sha256")
    if claimed_plan_hash is not None:
        if claimed_plan_hash != computed_plan_hash:
            raise EvaluationError("plan_sha256 does not match the plan contents")
        digest_verified = True

    loaded: dict[str, tuple[dict[str, Any], set[str]]] = {}
    for task in sorted(tasks):
        lock = locks.get(task)
        if not isinstance(lock, dict):
            raise EvaluationError(f"no pinned lock for {task}")
        if source_hashes.get(task) != lock.get("sha256"):
            raise EvaluationError(f"plan source hash does not match the lock for {task}")
        loaded[task] = _load_source(root, task, lock)

    scores_by_task: dict[str, list[Score]] = {task: [] for task in tasks}
    for case, prediction in zip(cases, predictions):
        task = case["id"]
        datasets, labels = loaded[task]
        record = _reference(task, case, datasets)
        def outcome(status: str) -> Score:
            reference = None
            if task in {"banking77", "clinc150"}:
                reference = score_example(
                    task, record, None, labels=labels
                ).reference
            return Score(status, reference=reference)

        if not isinstance(prediction, dict):
            result = outcome("invalid")
        elif prediction.get("timed_out") is True or "error" in prediction:
            result = outcome("failed")
        elif "response" not in prediction:
            result = outcome("invalid")
        else:
            result = score_example(
                task, record, prediction["response"], labels=labels or None
            )
        scores_by_task[task].append(result)

    task_reports = {
        task: summarize(task, scores, labels=loaded[task][1] or None)
        for task, scores in sorted(scores_by_task.items())
    }
    return {
        "protocol_version": 1,
        "scorer_version": "1",
        "plan_sha256": computed_plan_hash,
        "plan_hash_verified": digest_verified,
        "source_sha256": {
            task: locks[task]["sha256"] for task in sorted(tasks)
        },
        "tasks": task_reports,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Score one saved plan using local, checksum-verified data. "
            "Predictions must be JSONL in plan order."
        )
    )
    parser.add_argument("plan", type=Path, help="JSON plan from scripts/plan.py")
    parser.add_argument("predictions", type=Path, help="JSONL with one response per case")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="project root (default: this script's repository)",
    )
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        predictions = read_jsonl(args.predictions.read_bytes(), str(args.predictions))
        if not isinstance(plan, dict):
            raise EvaluationError("plan must be a JSON object")
        report = score_plan(plan, predictions, root=args.root.resolve())
    except (OSError, json.JSONDecodeError, EvaluationError, ScorerDependencyError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
