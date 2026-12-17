# EvalFjord · AI implementation handover

## Paste this into your coding agent

> Work inside the extracted evalfjord directory. Inspect local changes before editing. Read README.md, guide/PROTOCOL.md and ROADMAP.md. Build the CLI and reproduce the six profile tests. Review the 11 locks and provider terms first. Follow guide/queue.csv in priority order. Implement an adapter and a golden test for each selected task. Start with Banking77, CLINC150, GSM8K, BBH Boolean Expressions and IFEval. Keep sources, scorer readiness and measured results separate. Preserve stable IDs and all earlier plan versions. Never upload raw examples, private prompts, model credentials or benchmark answers. Run tests and report evidence, skipped sources and actual costs. Publishing and paid model calls need owner authorisation.

## Repository setup

1. Use a separate Git root named `evalfjord`. Keep this archive outside Git. Confirm the intended GitHub account and repository are available. The name is a proposal.
2. The package uses `dmoliveira/evalfjord` for links. If different, update README, scripts/build.py and SITE_URL together. Set a code licence before announcing open-source reuse. Obtain permission for any redistribution separately.
3. Check registry/sources.psv, locks.json, provider.json and measured.json. Source references may represent projects or papers. Provider hints are a partial snapshot. Validate attribution, original paper, release, licence, terms and split per task before promotion.
4. Run the README commands. Run cargo fmt --check, cargo test --locked, python3 scripts/stats.py, python3 scripts/build.py and python3 tests/check.py --data. Commit generated docs along with source edits. Delete stale task pages when retiring IDs and provide redirects.
5. Open docs/index.html or serve with python3 -m http.server 8000 --directory docs. Check mobile and desktop, filters, JSON/CSV and deep links. guide/catalogue.png is a preview.
6. On approval, create the repository, push main, enable GitHub Pages using GitHub Actions and manually dispatch Publish catalogue. Verify the root, sitemap.xml, assets and a task page. The included CI runs offline checks on pushes and pull requests. Dispatch Check EvalFjord manually to test the upstream downloads.
7. For discovery use the description "AI benchmark catalogue and Rust dataset downloader for LLMs, decision models, coding, QA and routing". Topics include llm-evaluation, ai-benchmarks, rust, datasets, model-routing, code-generation, question-answering, classification and reproducibility. Submit the sitemap after verifying the deployed URL. Avoid claiming rankings or provider endorsements.

## Files to edit

- registry/sources.psv is the editorial source. Use GitHub owner/repository, hf:owner/name or a complete HTTPS URL.
- registry/locks.json contains approved technical pins. Adding a lock also requires parser and stats branches, tests and a rebuild of the Rust binary.
- registry/profiles.json controls case caps. registry/scenarios.json describes optional experimental axes for a later runner.
- scripts/build.py produces the static catalogue, detail pages, sitemap, CSV, JSON and queue. docs/style.css and the generated artwork in docs/assets are maintained inputs.
- src/main.rs downloads data through system curl and verifies bytes locally. scripts/plan.py creates case references. scripts/budget.py estimates cost. examples/tiny.json contains no prompts or answers.
- Keep branding independent. The hero is original AI-generated artwork. The screenshot is captured from the included site.
