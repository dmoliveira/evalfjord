![A telescope in a glass observatory overlooking a fjord at sunset](docs/assets/observatory.jpg)

# 🏔️ EvalFjord

**Find AI benchmarks by task, download pinned data with Rust and plan a reproducible evaluation.**

[Explore the catalogue](https://dmoliveira.github.io/evalfjord/) · [JSON](docs/catalogue.json) · [CSV](docs/catalogue.csv) · [Implementation queue](guide/queue.csv) · [AI handover](START_HERE.md)

103 entries across coding, reasoning, decision models, Q&A, routing, retrieval and agents. Eleven checked downloads expose 14,321 selectable cases. Five local scoring adapters cover Banking77, CLINC150, GSM8K, BBH Boolean Expressions and IFEval. Browse the live [GitHub Pages site](https://dmoliveira.github.io/evalfjord/) or open `docs/index.html` locally.

Choose a run size and open **View plan & sampling rules** to copy the planning command. Select a territory on the map to filter the catalogue. Bookmark benchmarks in your browser, or share a filtered table or grid using its URL. Execution ordering stays in the internal registry and queue; published catalogue exports and pages omit priority levels.

### Find data, code and papers

Open **Links** on any catalogue row or card. The first link takes you to a file, a collection of splits, an access request or a setup guide. The remaining links include GitHub repositories, Hugging Face datasets, papers, blog posts and leaderboards. Try [GSM8K](https://dmoliveira.github.io/evalfjord/tasks/gsm8k/#resources) or [GPQA Diamond](https://dmoliveira.github.io/evalfjord/tasks/gpqa/#resources).

Use **More filters → All resources** to find [direct downloads](https://dmoliveira.github.io/evalfjord/?resource=download#catalogue) or [research papers](https://dmoliveira.github.io/evalfjord/?resource=paper#catalogue). Search also matches paper titles and arXiv IDs. Only the 11 pinned files labelled **Verified by EvalFjord** support `fjord get`. Other files come directly from their hosts and can change.

The JSON and CSV catalogues include `resources` for each entry: a list of `kind`, `label`, `detail` and `url` objects, JSON-encoded in CSV. The separate `download` field contains the CLI lock or is empty.

> [!IMPORTANT]
> Verified means that the pinned file passed size, SHA-256 and parsing checks. Scores, licence clearance and model performance are separate questions. No commercial API is called.

## 🚀 First 100 cases

From the repository root on macOS or Linux with current stable Rust, curl and Python 3.10+ installed, check each provider's terms first.

```sh
cargo build --release --locked
export PATH="$PWD/target/release:$PATH"
fjord list
fjord get banking77
mkdir -p runs
python3 scripts/plan.py tiny --ids banking77 > runs/banking-plan.json
```

### 🧭 Build a mixed sample

```sh
fjord get all
fjord verify all
mkdir -p runs
python3 scripts/plan.py medium --seed 42 --cap 1000 > runs/plan.json
python3 scripts/budget.py runs/plan.json --input 500 --output 100 --input-price 1 --output-price 5 --models 10
python3 tests/check.py --data
```

The example uses illustrative rates per million tokens in one currency. It assumes one request per case per model, including billed reasoning in output. Add separate budgets for judges, retries, tools, CPU and storage.

| Profile | Maximum across selected files | Typical use |
|---|---:|---|
| tiny | 100 | Smoke test |
| small | 300 | Initial screening |
| medium | 1,000 | Candidate comparison |
| large | 3,000 | Subgroup review |
| xlarge | 10,000 | Shortlist |
| full | Every eligible row | Exhaustive within scope |

> [!TIP]
> Try `python3 scripts/plan.py small --ids humaneval,mbpp,cruxeval` to mix synthesis and tracing. Select `banking77,clinc150` for intent classification. Always compare identical plans.

## 🎯 Score a saved run

Scoring is local and has no model/provider integration. Review the source terms before downloading data. After creating a plan, save exactly one JSON object per case, in plan order, in a JSONL file. Do not include prompts or reference answers:

```json
{"response":"cash_withdrawal"}
{"response":null}
{"error":"timeout"}
```

`null` is an abstention; an `error` row (including a timeout) is a failed attempt. Then score the run:

```sh
mkdir -p runs
python3 scripts/plan.py tiny --seed 42 --ids banking77,clinc150,gsm8k,bbh,ifeval > runs/plan.json
# Run inference separately, after authorization; write ordered responses to runs/predictions.jsonl.
python3 scripts/score.py runs/plan.json runs/predictions.jsonl > runs/score.json
```

The report contains counts, accuracy, per-label support/F1 and CLINC OOS recall; IFEval additionally reports strict/loose prompt- and instruction-level accuracy. It contains no raw prompts or predictions. Keep plans, prediction logs and reports in the ignored `runs/` directory. Classification outputs must be one label (for example `cash_withdrawal`); GSM8K uses exact final-number matching, and BBH requires a final `True` or `False`. The plan includes a canonical SHA-256 digest; old plans without a digest can still be scored but are marked unverified.

IFEval's language and Punkt-based sentence/token checks need optional dependencies:

```sh
python3 -m pip install -r requirements-ifeval.txt
python3 -m nltk.downloader punkt
```

See [the IFEval adapter notes](scripts/IFEVAL_SCORER.md) for dependency scope and upstream-rule provenance.

The adapters have synthetic golden tests. They are not an upstream scorer comparison, license review, or model measurement. Record model/revision, prompt hash, hardware, run settings, costs and timestamps separately; do not add scores to `registry/measured.json` without a reviewed measurement protocol.

## 🧩 What's available?

| ID | Pool | Cases |
|---|---|---:|
| banking77 | Banking intents | 3,080 |
| clinc150 | Test plus out-of-scope test | 5,500 |
| bbh | Boolean expressions only | 250 |
| cruxeval | Output prediction | 800 |
| gsm8k | Maths test | 1,319 |
| humaneval | Original Python problems | 164 |
| ifeval | Instruction prompts | 541 |
| mbpp | Sanitised problem pool | 427 |
| svamp | Arithmetic variations | 1,000 |
| truthfulqa | Pinned CSV snapshot | 790 |
| xstest | Refusal prompts | 450 |

> [!WARNING]
> Raw data can include solutions, training rows and executable text. Plans reference rows only. Never send whole rows to a model or execute downloaded code on a workstation. Keep raw files in the ignored cache.

The checked downloads do not imply permission to use or redistribute their contents. Scorer readiness is recorded independently from download integrity in `registry/scorers.json` and the catalogue.

## ✅ Verify locally

```sh
cargo fmt --check
cargo test --locked
cargo build --locked
python3 -m py_compile scripts/*.py tests/*.py
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/build.py
python3 tests/check.py
```

The synthetic suite exercises every implemented adapter and all six planner sizes without downloading benchmark data. `python3 tests/check.py --data` and `python3 scripts/stats.py` additionally require every pinned source in `cache/`; review source/provider terms before fetching. No live model calls are part of these checks.

## 🛠️ Contribute

Read [the protocol](guide/PROTOCOL.md), take a row from [the queue](guide/queue.csv) and add a tested source. Rebuild with `python3 scripts/build.py`. See [the roadmap](ROADMAP.md) for acceptance criteria. Upstream rights and terms remain with their respective owners.

To update links, edit the benchmark ID in [registry/resources.json](registry/resources.json). The build reuses its existing source, provider access rules and pinned file. For a `file`, give a split description and either a full HTTPS URL or a file path within the Hugging Face dataset. Use `files` for a collection and `guide` for setup instructions. Check each destination and add paper and blog titles to [registry/publications.json](registry/publications.json) so the site builds offline.
