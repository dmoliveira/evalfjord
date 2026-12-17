"""Local, deterministic scoring adapters for the first EvalFjord task set.

This module never calls a model. Score objects expose only normalized labels,
numbers, Booleans, and pass flags, never full prompts or response text. IFEval
follows the public checker rules pinned in
registry/locks.json; optional language/tokenizer dependencies are loaded only
when a particular rule requires them.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable, Mapping


class ScoringInputError(ValueError):
    """An unsupported or malformed reference/response for a scorer."""


class ScorerDependencyError(RuntimeError):
    """A required optional scorer dependency or resource is unavailable."""


@dataclass(frozen=True)
class Score:
    status: str
    reference: str | None = None
    prediction: str | None = None
    strict: tuple[bool, ...] | None = None
    loose: tuple[bool, ...] | None = None


SUPPORTED_TASKS = frozenset({"banking77", "clinc150", "gsm8k", "bbh", "ifeval"})
_ABSTENTIONS = frozenset({
    "abstain",
    "abstained",
    "i don't know",
    "i do not know",
    "not sure",
    "unknown",
    "cannot answer",
    "can't answer",
    "n/a",
    "no answer",
})
_LABEL_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_NUMBER_RE = re.compile(
    r"(?<![\w.])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s*/\s*\d+)?"
)


def _initial_status(response: Any, *, textual_abstention: bool = True) -> str | None:
    if response is None:
        return "abstained"
    if not isinstance(response, str):
        return "invalid"
    value = response.strip()
    if not value:
        return "abstained"
    if textual_abstention and value.casefold().strip(" .!") in _ABSTENTIONS:
        return "abstained"
    return None


def _canonical_label(value: str, task: str) -> str:
    label = re.sub(r"[\s-]+", "_", value.strip().casefold())
    label = label.strip(" .!`'\"")
    if task == "clinc150" and label in {"out_of_scope", "outscope"}:
        label = "oos"
    if not _LABEL_RE.fullmatch(label):
        raise ScoringInputError("class output must be one label slug")
    return label


def _parse_label(response: str, task: str) -> str:
    value = response.strip()
    if value.startswith("```") and value.endswith("```"):
        value = value[3:-3].strip()
    if "\n" in value or "\r" in value:
        raise ScoringInputError("class output must be a single line")
    value = re.sub(r"^(?:label|intent|category)\s*:\s*", "", value, flags=re.I)
    return _canonical_label(value, task)


def _class_score(
    task: str,
    reference: Any,
    response: Any,
    labels: Iterable[str] | None,
) -> Score:
    early = _initial_status(response)
    try:
        if not isinstance(reference, str):
            raise ScoringInputError("class reference must be a string label")
        gold = _canonical_label(reference, task)
    except (ScoringInputError, TypeError, ValueError):
        return Score("invalid")
    try:
        valid_labels = (
            {_canonical_label(label, task) for label in labels if isinstance(label, str)}
            if labels is not None
            else None
        )
    except (ScoringInputError, TypeError, ValueError):
        return Score("invalid", reference=gold)
    if valid_labels is not None and gold not in valid_labels:
        return Score("invalid", reference=gold)
    if early:
        return Score(early, reference=gold)
    try:
        prediction = _parse_label(response, task)
    except (ScoringInputError, TypeError, ValueError):
        return Score("invalid", reference=gold)
    if valid_labels is not None and prediction not in valid_labels:
        return Score("invalid", reference=gold)
    return Score(
        "correct" if prediction == gold else "incorrect",
        reference=gold,
        prediction=prediction,
    )


def _decimal(value: str) -> Decimal | None:
    match = _NUMBER_RE.search(value)
    if match is None:
        return None
    token = re.sub(r"\s+", "", match.group(0)).replace(",", "")
    try:
        if "/" in token:
            numerator, denominator = token.split("/", 1)
            if Decimal(denominator) == 0:
                return None
            return Decimal(numerator) / Decimal(denominator)
        return Decimal(token)
    except (InvalidOperation, ZeroDivisionError):
        return None


def _last_number(value: str) -> Decimal | None:
    boxes = re.findall(r"\\boxed\s*\{([^{}]+)\}", value)
    if boxes:
        return _decimal(boxes[-1])

    if "####" in value:
        return _decimal(value.rsplit("####", 1)[1])

    marker = re.compile(
        r"(?:final\s+answer|answer(?:\s+is)?|therefore)\s*(?:is|:|=)?\s*("
        + _NUMBER_RE.pattern
        + r")",
        flags=re.I,
    )
    marked = list(marker.finditer(value))
    if marked:
        return _decimal(marked[-1].group(1))

    matches = list(_NUMBER_RE.finditer(value))
    return _decimal(matches[-1].group(0)) if matches else None


def _gsm8k_score(record: Mapping[str, Any], response: Any) -> Score:
    early = _initial_status(response)
    answer = record.get("answer")
    if not isinstance(answer, str) or "####" not in answer:
        raise ScoringInputError("GSM8K reference must contain a #### final answer")
    gold = _decimal(answer.rsplit("####", 1)[1])
    if gold is None:
        raise ScoringInputError("GSM8K reference final answer is not numeric")
    if early:
        return Score(early, reference=str(gold))
    predicted = _last_number(response)
    if predicted is None:
        return Score("invalid", reference=str(gold))
    return Score(
        "correct" if predicted == gold else "incorrect",
        reference=str(gold),
        prediction=str(predicted),
    )


def _boolean(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if not isinstance(value, str):
        raise ScoringInputError("Boolean reference must be true or false")
    normalized = value.strip().casefold().strip(" .!`*\"'")
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise ScoringInputError("Boolean reference must be exactly true or false")


def _response_boolean(response: str) -> bool:
    marker = re.compile(r"\b(?:final\s+answer|answer)\s*(?:is|:|=)?\s*", re.I)
    markers = list(marker.finditer(response))
    if markers:
        value = response[markers[-1].end():].splitlines()[0]
    else:
        lines = [line.strip() for line in response.splitlines() if line.strip()]
        value = lines[-1] if lines else ""
    value = re.sub(r"^(?:final\s+)?answer\s*[:=]\s*", "", value, flags=re.I)
    return _boolean(value)


def _bbh_score(record: Mapping[str, Any], response: Any) -> Score:
    early = _initial_status(response)
    target = _boolean(record.get("target"))
    if early:
        return Score(early, reference=str(target).lower())
    try:
        predicted = _response_boolean(response)
    except ScoringInputError:
        return Score("invalid", reference=str(target).lower())
    return Score(
        "correct" if predicted == target else "incorrect",
        reference=str(target).lower(),
        prediction=str(predicted).lower(),
    )


def _required(args: Mapping[str, Any], name: str) -> Any:
    if name not in args or args[name] is None:
        raise ScoringInputError(f"IFEval instruction is missing {name}")
    return args[name]


def _integer(args: Mapping[str, Any], name: str) -> int:
    value = _required(args, name)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ScoringInputError(f"IFEval {name} must be an integer")
    return value


def _relation(count: int, threshold: int, relation: Any) -> bool:
    if relation == "less than":
        return count < threshold
    if relation == "at least":
        return count >= threshold
    raise ScoringInputError("IFEval relation must be 'less than' or 'at least'")


def _nltk():
    try:
        import nltk
    except ImportError as exc:
        raise ScorerDependencyError(
            "IFEval sentence/token checks require the optional dependencies: "
            "python3 -m pip install -r requirements-ifeval.txt"
        ) from exc
    return nltk


def _sentence_count(value: str) -> int:
    nltk = _nltk()
    try:
        tokenizer = nltk.data.load("nltk:tokenizers/punkt/english.pickle")
    except LookupError as exc:
        raise ScorerDependencyError(
            "IFEval sentence checks require NLTK's Punkt data: "
            "python3 -m nltk.downloader punkt"
        ) from exc
    return len(tokenizer.tokenize(value))


def _capital_word_count(value: str) -> int:
    nltk = _nltk()
    try:
        return sum(word.isupper() for word in nltk.word_tokenize(value))
    except LookupError as exc:
        raise ScorerDependencyError(
            "IFEval capitalization checks require NLTK's Punkt data: "
            "python3 -m nltk.downloader punkt"
        ) from exc


def _detected_language(value: str) -> str | None:
    try:
        from langdetect import DetectorFactory, LangDetectException, detect
    except ImportError as exc:
        raise ScorerDependencyError(
            "IFEval language checks require the optional dependencies: "
            "python3 -m pip install -r requirements-ifeval.txt"
        ) from exc
    DetectorFactory.seed = 0
    try:
        return detect(value)
    except LangDetectException:
        # Match the upstream checker: undetectable text passes this check.
        return None


def _ifeval_instruction(
    instruction_id: str,
    args: Mapping[str, Any],
    response: str,
    prompt: str,
) -> bool:
    if instruction_id == "keywords:existence":
        keywords = _required(args, "keywords")
        if not isinstance(keywords, list) or not all(isinstance(x, str) for x in keywords):
            raise ScoringInputError("IFEval keywords must be a string list")
        return all(re.search(word, response, flags=re.I) is not None for word in keywords)

    if instruction_id == "keywords:frequency":
        keyword = _required(args, "keyword")
        if not isinstance(keyword, str):
            raise ScoringInputError("IFEval keyword must be text")
        count = len(re.findall(keyword, response, flags=re.I))
        return _relation(count, _integer(args, "frequency"), _required(args, "relation"))

    if instruction_id == "keywords:forbidden_words":
        words = _required(args, "forbidden_words")
        if not isinstance(words, list) or not all(isinstance(x, str) for x in words):
            raise ScoringInputError("IFEval forbidden_words must be a string list")
        return all(
            re.search(r"\b" + word + r"\b", response, flags=re.I) is None
            for word in words
        )

    if instruction_id == "keywords:letter_frequency":
        letter = _required(args, "letter")
        if not isinstance(letter, str) or len(letter) != 1 or not letter.isascii() or not letter.isalpha():
            raise ScoringInputError("IFEval letter must be one ASCII letter")
        count = response.casefold().count(letter.casefold())
        return _relation(
            count,
            _integer(args, "let_frequency"),
            _required(args, "let_relation"),
        )

    if instruction_id == "language:response_language":
        language = _required(args, "language")
        detected = _detected_language(response)
        return detected is None or detected == language

    if instruction_id == "length_constraints:number_sentences":
        return _relation(
            _sentence_count(response),
            _integer(args, "num_sentences"),
            _required(args, "relation"),
        )

    if instruction_id == "length_constraints:number_paragraphs":
        target = _integer(args, "num_paragraphs")
        paragraphs = re.split(r"\s?\*\*\*\s?", response)
        count = len(paragraphs)
        for index, paragraph in enumerate(paragraphs):
            if not paragraph.strip():
                if index == 0 or index == len(paragraphs) - 1:
                    count -= 1
                else:
                    return False
        return count == target

    if instruction_id == "length_constraints:number_words":
        count = len(re.findall(r"\w+", response))
        return _relation(
            count, _integer(args, "num_words"), _required(args, "relation")
        )

    if instruction_id == "length_constraints:nth_paragraph_first_word":
        target_count = _integer(args, "num_paragraphs")
        target_index = _integer(args, "nth_paragraph")
        target_word = str(_required(args, "first_word")).lower()
        paragraphs = re.split(r"\n\n", response)
        count = len(paragraphs) - sum(not paragraph.strip() for paragraph in paragraphs)
        if target_index <= 0 or target_index > count:
            return False
        paragraph = paragraphs[target_index - 1].strip()
        if not paragraph:
            return False
        first = paragraph.split()[0].lstrip("'\"")
        word = re.split(r"[.,?!'\"]", first, maxsplit=1)[0].lower()
        return count == target_count and word == target_word

    if instruction_id == "detectable_content:number_placeholders":
        return len(re.findall(r"\[.*?\]", response)) >= _integer(args, "num_placeholders")

    if instruction_id == "detectable_content:postscript":
        marker = str(_required(args, "postscript_marker")).strip().lower()
        if marker == "p.p.s":
            pattern = r"\s*p\.\s?p\.\s?s.*$"
        elif marker == "p.s.":
            pattern = r"\s*p\.\s?s\..*$"
        else:
            pattern = r"\s*" + marker + r".*$"
        return re.search(pattern, response.lower(), flags=re.M) is not None

    if instruction_id == "detectable_format:number_bullet_lists":
        bullets = re.findall(r"^\s*\*[^\*].*$", response, flags=re.M)
        bullets += re.findall(r"^\s*-.*$", response, flags=re.M)
        return len(bullets) == _integer(args, "num_bullets")

    if instruction_id == "detectable_format:constrained_response":
        return any(
            option in response
            for option in ("My answer is yes.", "My answer is no.", "My answer is maybe.")
        )

    if instruction_id == "detectable_format:number_highlighted_sections":
        highlights = re.findall(r"\*[^\n\*]*\*", response)
        double_highlights = re.findall(r"\*\*[^\n\*]*\*\*", response)
        count = sum(bool(value.strip("*").strip()) for value in highlights)
        count += sum(
            bool(value.removeprefix("**").removesuffix("**").strip())
            for value in double_highlights
        )
        return count >= _integer(args, "num_highlights")

    if instruction_id == "detectable_format:multiple_sections":
        splitter = str(_required(args, "section_spliter")).strip()
        count = len(re.split(r"\s?" + splitter + r"\s?\d+\s?", response)) - 1
        return count >= _integer(args, "num_sections")

    if instruction_id == "detectable_format:json_format":
        value = response.strip()
        for prefix in ("```json", "```Json", "```JSON", "```"):
            value = value.removeprefix(prefix)
        value = value.removesuffix("```").strip()
        try:
            json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return False
        return True

    if instruction_id == "detectable_format:title":
        return any(
            title.lstrip("<").rstrip(">").strip()
            for title in re.findall(r"<<[^\n]+>>", response)
        )

    if instruction_id == "combination:two_responses":
        pieces = response.split("******")
        valid = []
        for index, piece in enumerate(pieces):
            if not piece.strip():
                if index != 0 and index != len(pieces) - 1:
                    return False
            else:
                valid.append(piece)
        return len(valid) == 2 and valid[0].strip() != valid[1].strip()

    if instruction_id == "combination:repeat_prompt":
        expected = args.get("prompt_to_repeat", prompt)
        if not isinstance(expected, str) or not expected.strip():
            raise ScoringInputError("IFEval repeat_prompt requires prompt_to_repeat")
        return response.strip().casefold().startswith(expected.strip().casefold())

    if instruction_id == "startend:end_checker":
        expected = str(_required(args, "end_phrase")).strip().lower()
        return response.strip().strip('"').lower().endswith(expected)

    if instruction_id == "change_case:capital_word_frequency":
        count = _capital_word_count(response)
        return _relation(
            count,
            _integer(args, "capital_frequency"),
            _required(args, "capital_relation"),
        )

    if instruction_id == "change_case:english_capital":
        return response.isupper() and (
            _detected_language(response) in (None, "en")
        )

    if instruction_id == "change_case:english_lowercase":
        return response.islower() and (
            _detected_language(response) in (None, "en")
        )

    if instruction_id == "punctuation:no_comma":
        return "," not in response

    if instruction_id == "startend:quotation":
        value = response.strip()
        return len(value) > 1 and value[0] == '"' and value[-1] == '"'

    raise ScoringInputError(f"unsupported IFEval instruction: {instruction_id}")


def _loose_responses(response: str) -> tuple[str, ...]:
    lines = response.split("\n")
    without_first = "\n".join(lines[1:]).strip()
    without_last = "\n".join(lines[:-1]).strip()
    without_edges = "\n".join(lines[1:-1]).strip()
    return (
        response,
        response.replace("*", ""),
        without_first,
        without_last,
        without_edges,
        without_first.replace("*", ""),
        without_last.replace("*", ""),
        without_edges.replace("*", ""),
    )


def _ifeval_score(
    record: Mapping[str, Any],
    response: Any,
) -> Score:
    early = _initial_status(response, textual_abstention=False)
    if early:
        return Score(early)

    instruction_ids = record.get("instruction_id_list")
    kwargs = record.get("kwargs")
    if (
        not isinstance(instruction_ids, list)
        or not instruction_ids
        or not all(isinstance(value, str) for value in instruction_ids)
        or not isinstance(kwargs, list)
        or len(kwargs) != len(instruction_ids)
        or not all(isinstance(value, dict) for value in kwargs)
    ):
        raise ScoringInputError("malformed IFEval instruction metadata")

    prompt = record.get("prompt", "")
    if not isinstance(prompt, str):
        raise ScoringInputError("IFEval prompt metadata must be text")

    strict = tuple(
        bool(_ifeval_instruction(rule, args, response, prompt))
        for rule, args in zip(instruction_ids, kwargs)
    )
    loose: list[bool] = []
    variants = _loose_responses(response)
    for rule, args in zip(instruction_ids, kwargs):
        loose.append(
            any(
                bool(_ifeval_instruction(rule, args, variant, prompt))
                for variant in variants
                if variant.strip()
            )
        )
    loose_result = tuple(loose)
    return Score(
        "correct" if all(strict) else "incorrect",
        strict=strict,
        loose=loose_result,
    )


def score_example(
    task: str,
    record: Mapping[str, Any],
    response: Any,
    *,
    labels: Iterable[str] | None = None,
) -> Score:
    """Score one response; ``None``/empty means abstention, never correctness."""
    if task not in SUPPORTED_TASKS or not isinstance(record, Mapping):
        return Score("invalid")
    try:
        if task == "banking77":
            return _class_score(task, record.get("category"), response, labels)
        if task == "clinc150":
            reference = record.get("intent")
            if reference is None and isinstance(record.get("row"), (tuple, list)):
                row = record["row"]
                reference = row[1] if len(row) > 1 else None
            return _class_score(task, reference, response, labels)
        if task == "gsm8k":
            if _initial_status(response) == "invalid":
                return Score("invalid")
            return _gsm8k_score(record, response)
        if task == "bbh":
            if _initial_status(response) == "invalid":
                return Score("invalid")
            return _bbh_score(record, response)
        if task == "ifeval":
            return _ifeval_score(record, response)
    except ScorerDependencyError:
        raise
    except (ScoringInputError, KeyError, TypeError, ValueError, ArithmeticError):
        return Score("invalid")
    return Score("invalid")


def summarize(
    task: str,
    scores: Iterable[Score],
    *,
    labels: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Aggregate outputs without returning prompts, references, or responses."""
    results = list(scores)
    counts = {name: sum(score.status == name for score in results) for name in (
        "correct", "incorrect", "abstained", "invalid", "failed"
    )}
    eligible = len(results)
    correct = counts["correct"]
    report: dict[str, Any] = {
        "eligible": eligible,
        "attempted": eligible,
        "valid": counts["correct"] + counts["incorrect"],
        "correct": correct,
        "failed": eligible - correct,
        "status_counts": counts,
        "accuracy": correct / eligible if eligible else None,
    }

    if task in {"banking77", "clinc150"}:
        label_set = {
            score.reference for score in results if score.reference is not None
        }
        if labels is not None:
            label_set.update(_canonical_label(str(value), task) for value in labels)
        per_label: dict[str, dict[str, Any]] = {}
        observed_f1: list[float] = []
        for label in sorted(label_set):
            support = sum(score.reference == label for score in results)
            predicted = sum(score.prediction == label for score in results)
            true_positive = sum(
                score.reference == label and score.prediction == label
                for score in results
            )
            false_positive = predicted - true_positive
            false_negative = support - true_positive
            denominator = 2 * true_positive + false_positive + false_negative
            f1 = (2 * true_positive / denominator) if denominator else None
            if support:
                observed_f1.append(float(f1 or 0.0))
            per_label[label] = {
                "support": support,
                "true_positive": true_positive,
                "false_positive": false_positive,
                "false_negative": false_negative,
                "f1": f1,
            }
        report["macro_f1"] = (
            sum(observed_f1) / len(observed_f1) if observed_f1 else None
        )
        report["observed_labels"] = len(observed_f1)
        report["available_labels"] = len(label_set)
        report["per_label"] = per_label
        if task == "clinc150":
            oos = per_label.get("oos", {})
            report["oos_recall"] = (
                oos["true_positive"] / oos["support"]
                if oos.get("support")
                else None
            )

    if task == "ifeval":
        evaluated = [score for score in results if score.strict is not None]
        strict_instructions = [
            value for score in evaluated for value in (score.strict or ())
        ]
        loose_instructions = [
            value for score in evaluated for value in (score.loose or ())
        ]
        report.update({
            "strict_prompt_accuracy": (
                sum(all(score.strict or ()) for score in evaluated) / len(evaluated)
                if evaluated
                else None
            ),
            "loose_prompt_accuracy": (
                sum(all(score.loose or ()) for score in evaluated) / len(evaluated)
                if evaluated
                else None
            ),
            "strict_instruction_accuracy": (
                sum(strict_instructions) / len(strict_instructions)
                if strict_instructions
                else None
            ),
            "loose_instruction_accuracy": (
                sum(loose_instructions) / len(loose_instructions)
                if loose_instructions
                else None
            ),
            "scored_prompts": len(evaluated),
            "scored_instructions": len(strict_instructions),
        })
    return report
