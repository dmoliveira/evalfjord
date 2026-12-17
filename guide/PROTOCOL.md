# Measurement protocol

## Catalogue dimensions

The stable ID identifies a task variant. Entity is the credited originator, research group or maintaining project, never a claim of ownership. Provider.host_id is a host identifier. Provider licences are unreviewed card hints. A null means unknown or not measured. Priority 1 denotes broad screening value, 2 extended testing, 3 specialised or resource-intensive work. Priorities do not indicate difficulty.

Filter on primary family, specific task, overlapping tags, output type, unit, compatible interface, priority, status and metric. Language of the question, programming language and region are distinct. Only use supported locales. The interface flags describe possible adaptations, not proof of a working adapter. For a score task, define the ordinal scale before scoring. A multilabel decision needs a rule per label. Mixed suites need child mappings.

| Coding subtype | Example | Required evidence |
|---|---|---|
| Function synthesis | HumanEval | Hidden tests at one attempt |
| Algorithmic synthesis | LiveCodeBench | Pinned contest window, test pass rate |
| Tracing | CRUXEval Output | Predicted return value |
| Inverse execution | CRUXEval Input | Input reproduces expected result |
| Classification | CodeXGLUE clones | Binary decision, F1 |
| Library composition | DS-1000 | Numerical and API checks |
| Completion | CrossCodeEval | Held-out span |
| Editing | Aider Polyglot | Diff applies and tests pass |
| Repository repair | SWE-bench Verified | Bug fixed and no regression |
| Terminal work | Terminal-Bench | Environment reaches target |

Keep original and extended test suites distinct. Group shared prompts like HumanEval and HumanEval+ before averaging. Never count the same question twice in a headline score. Only compare decisions to generated answers when the task, supplied candidates, information and scoring rules match.

## Sampling contract v1

Use the same pinned files, Python version, seed and selected IDs. The planner shuffles strata independently per file using a seed containing its ID. Round-robin by sorted ID, skipping exhausted files. Within a file, interleave available classes for Banking77, TruthfulQA categories, XSTest labels and SVAMP types. CLINC alternates four and five in-domain examples after each out-of-scope example. Its training and validation rows are excluded. Remaining files use a shuffled order. Each larger size extends the earlier prefix. Changing selected IDs changes the mix. Save the actual plan and its digest for comparisons.

A plan entry identifies the file, split or container and zero-based data index. CSV excludes its header. JSONL is decompressed first. BBH uses examples. MBPP uses the sanitised pool including rows that may be used as examples by other protocols. Remove any demonstration overlap before scoring. Full means the selected pools only. Profiles never repeat cases to fill a cap. A balanced prefix may differ from natural prevalence. Report per-task and per-label counts, especially when some labels are unseen. Tiny runs are smoke tests. Official scores require official protocols.

## Universal statistics

- rows counts eligible examples. bytes counts the exact transferred file, which can include other splits or compression. labels counts known decision classes including rejection where applicable.
- median_input_chars, p95_input_chars and max_input_chars count Unicode code points before chat templating. P95 uses nearest rank. scripts/stats.py defines field selection. CRUXEval joins code and input, SVAMP joins body and question. Missing rate counts blank inputs. Duplicate rate is excess exact repeated strings divided by rows within one file. These are not a semantic contamination audit.
- Keep token fields null until a tokenizer and prompt version are recorded. Store input, output, reasoning, cached and judge tokens separately where supported. Record price currency, price date, effective rates and total billed cost.
- For every run record model and revision, quantisation, hardware, prompt hash, plan hash, scenario, seed, shot count, temperature, max tokens, timeouts, retries, scorer version and timestamp. Track eligible, attempted, valid, correct and failed counts. Timeouts count as failures for end-to-end accuracy.

Scorer readiness is separate from source/download status and from model measurements. Saved plans use canonical JSON SHA-256 digests; scoring verifies the plan digest and each pinned source hash. Prediction JSONL must have exactly one response/error object per plan case, in plan order. Scoring reports aggregate metrics and statuses only; never include prompts, raw responses, references or credentials in a published report.
- Compare macro F1, OOS recall and calibration where probabilities exist. Measure numeric accuracy with declared tolerance. Report tool choice separately from argument validity. Track pass@1 for isolated execution. Keep abstention and unsupported answer rates distinct. Report cost per successful case, p50/p95/p99 wall time, throughput and peak memory. Separate local model time from tokenisation, queue and network time.
- For routing replay, freeze the outcome matrix. Compare cheapest, strongest fixed model, random and an oracle with the same eligibility. Minimise p95 latency then cost among candidates meeting the quality floor. Report paired bootstrap intervals clustered by original prompt. Expand the sample if the difference is unclear. Never average raw F1, latency and currency.

## Experiments to add

Use registry/scenarios.json for single-axis experiments with human-reviewed labels. Separate frozen, few-shot and trained evaluations. Use a held-out split for tuning. The optional target-1000 file documents the earlier proposed mix. It requires more adapters, including the multiple-choice form of TruthfulQA. The operational medium profile is a balanced prefix across the available files.
