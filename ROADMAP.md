# Delivery plan

| Stage | Work | Exit evidence |
|---|---|---|
| 0 · Included | Rust fetch and verify, static catalogue, 11 parsers, planner and budget calculator | Reproduce clean-cache checks and 14,321 unique row references |
| 1 · Trust | Review creator versus host, original citations, dataset-specific terms, version, schema, licence, leakage and limits for the 11 files | Separate data and code provenance records with review dates, gated sources kept manual |
| 2 · Scoring | Implement label maps for Banking77 and CLINC, exact Boolean scoring, GSM8K final-number parsing, IFEval official rules | Golden correct, wrong, abstaining and malformed answers per adapter. Compare against upstream scorers |
| 3 · More downloads | Add versioned HF parquet and dataset configs. Begin BoolQ, ARC Challenge, tinyMMLU, MMLU-Pro and SQuAD 2.0. Add the original 18-task screening suite separately | Pinned revisions and shards, verified splits, tiny subset fixture, no hidden-label assumptions |
| 4 · Coding | Add EvalPlus, LiveCodeBench date windows, Rust MultiPL-E, DS-1000 and Aider. Isolate generated code | Immutable no-network disposable environments, capped resources, hidden tests, pass@1 and timeout accounting |
| 5 · Decisions | Add MASSIVE, PAWS, STS-B and LLMRouterBench replay. Include always-cheapest and best-single baselines | Macro F1, OOS recall, calibration and cost curves on the same eligible pool |
| 6 · Production | Add BFCL static, JSONSchemaBench, retrieval, long-context and conversation tasks | Compare context buckets and cold/warm latency, separate external costs and human judgements |
| 7 · Distribution | Move Python planning into Rust with reference compatibility tests, add resumable large transfers, audit manifests, sign tagged binaries for macOS and Linux | Reproducible installation on Apple Silicon and x86 Linux, licence inventory and checksums |
| 8 · Research | Test robustness axes, refresh dates, contamination and overlap. Publish measured runs separately | Paired intervals, grouped splits, spend and reproducibility report |

## Accepting a source

1. Classify as task, suite, framework or method. A paper or routing method may only need a reference. Specify an exact child task for suites.
2. Record owner, citation, path, licence URL, eligible split, prohibited uses, file version and expected bytes. Never work around gated access. Download locally twice and compare hashes.
3. Add an explicit parser for input and withheld reference fields. Check every row and fail on schema change. Validate the source URL and safe filename. Keep the current in-memory downloader for small files only.
4. Add negative tests for truncation, malformed input, checksum mismatch, missing split and accidental answer inclusion. Include an original synthetic fixture for CI.
5. Regenerate the site and check counts, accessibility, correct source attribution and command examples. Record parser readiness independently of scorer readiness.

See [queue.csv](guide/queue.csv) for one work item per entry. Queue order groups pinned work first and then priority and family. Do the stage-specific milestones above before filling remaining gaps.

## Implemented locally

The initial scorer milestone now has local adapters and synthetic golden tests for Banking77, CLINC150, GSM8K, BBH Boolean Expressions and IFEval. Plans carry a canonical digest, and `scripts/score.py` verifies plan/source hashes before scoring. This is implementation evidence only: dataset terms and attribution remain unreviewed, no upstream scorer comparison has been run, and no model results or costs are claimed.
