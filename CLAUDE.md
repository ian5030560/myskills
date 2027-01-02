# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository overview

"myskills" is a personal collection of Agent Skills, distributed via `npx skills add ian5030560/myskills --skill <name>`. Five independent skills live here:
- `write-paper-notes/` — PDF → structured Markdown paper-notes pipeline
- `evaluate-paper/` — PDF paper appraisal: identity card, external assessment, content judgement, usage label
- `create-ci-workflow/` — a GitHub Actions CI workflow that runs a project's own checks
- `code-design/` — language-agnostic code structure design and review/refactoring guidance
- `evaluate-skill/` — cross-agent, multi-model skill execution-effectiveness evaluation (`with_skill` vs `without_skill`)

The repo root also contains an activated Python venv (`Include/`, `Lib/`, `Scripts/`, `pyvenv.cfg`) a vendored `.agents/skills/skill-creator/`, and `skills-lock.json` (the skills CLI's record of locally installed development skills) — all gitignored, not part of the project source.

## Commands

Install dependencies:
```
pip install PyMuPDF Pillow PyYAML
```
PyYAML is only needed by `tests/test_skill_files.py` (frontmatter parsing).

Run tests:
```
pytest tests/write_paper_notes/
pytest tests/evaluate_paper/
pytest tests/evaluate_skill/
pytest tests/compare_models/
pytest tests/test_skill_files.py
```
`create-ci-workflow` has no scripts, so only `test_skill_files.py` covers it; its behaviour is checked by the manual trials in `benchmarks/create-ci-workflow/`.

Run a single test with a pytest node id, e.g.:
```
pytest tests/write_paper_notes/test_extract_text.py::TestInput::test_missing_pdf_fails -q
```

Lint:
```
pylint write-paper-notes/scripts/*.py --rcfile=.pylintrc
pylint evaluate-paper/scripts/*.py --rcfile=.pylintrc
pylint evaluate-skill/scripts/*.py --rcfile=.pylintrc
pylint benchmarks/olmocr/*.py --rcfile=.pylintrc
pylint benchmarks/compare-models/*.py --rcfile=.pylintrc
```
Run lint from the repo root: `.pylintrc` resolves each skill's `scripts/` against the working directory.

On Windows when the venv is not activated, invoke the venv executables directly (e.g. `Scripts/pytest.exe tests/evaluate_skill/` and `Scripts/pylint.exe evaluate-skill/scripts/*.py --rcfile=.pylintrc`).

Install/uninstall a skill via the skills CLI:
```
make install skill=<name>
make uninstall skill=<name>
```

**Windows UTF-8:** PDFs often contain non-ASCII text, and the Windows console default (cp950/Big5) can't handle it. Set `PYTHONIOENCODING` in the *same* command as the `python` invocation — env vars don't persist across separate shell/tool calls:
```powershell
$env:PYTHONIOENCODING="utf-8"; python <script> ...
```

## Commits

Before every commit, show the user the planned commit arrangement and wait for their confirmation: how the changes are split into commits, which files go in each, and each commit message. Never commit without that confirmation, even if a commit was approved earlier.

## Architecture

### `write-paper-notes/` skill
A 4-step pipeline documented in `write-paper-notes/SKILL.md`, PDF only (any other format is rejected with a "save as PDF first" message). Scripts extract the text and render page images; the invoking AI reads them, crops figures, and writes the notes, driven by the skeleton and section mapping in `SKILL.md` plus the single style guide `references/style-guide.md`. Domain terms (筆記, 固定區塊, 子章節, 風格指南, 頁面圖, 裁切圖, 合併儲存格表格, 圖片型表格) are defined in the root `GLOSSARY.md`; the design decision is `docs/adr/0001-pdf-only-ai-cropped-figures.md`.

1. **Extract (code)** — two CLIs, both `--input <pdf> [--output-dir <dir>]`, writing into `<output-dir>/<input-stem>/`:
   - `extract_text.py` → `text.md`: plain text in reading order with a `<!-- pN -->` marker per page. Running headers/footers are dropped (short blocks in the page margins or among the top/bottom two blocks whose digit-normalized text repeats on ≥30% of pages); full-width blocks split a page into bands, each read left column then right; numbered heading lines are split onto their own line; Latin ligature code points (U+FB00–FB06) are expanded to letters; a word hyphenated at a line end (`-`, U+2010, U+2011, soft hyphen) is rejoined when the next text starts lowercase, within a paragraph and between consecutive paragraphs of one page, never across pages. No heading markers, no table reconstruction, no OCR — pages with no text layer are flagged `[no text layer on this page]`. Stdout reports only the path, page count and pages with no text layer.
   - `render_pages.py` → `pages/pN.png` (110 dpi) with a faint 0.1-step grid labelled on the top/left edges, plus `pages/source.json` recording the source PDF path.
2. **Write (AI)** — reads `text.md`, infers headings from section numbering, presents each table as a Markdown table rebuilt from the page image when it has no merged cells and no meaningful colour, an HTML table (`colspan`/`rowspan`, inline `style` for meaningful colour) when it has either, or a cropped image when it cannot be written as text (image tables, real graphics or rotated text in cells, about 15+ columns, nested tables) (ADR 0005), and crops figures with `crop_figure.py --page-image pages/pN.png --box x0,y0,x1,y1 --name <name>` (0–1 page fractions). The AI draws the box generously; the script peels captions, body paragraphs, section headings and running headers off the box edges (inward only — never through figure graphics or figure labels), drops thin slivers and white margins, and re-renders the final box from the PDF at 200 dpi to `images/<name>.png`, printing the final box. Notes use one fixed skeleton for every paper: Introduction (fixed subsections Background/Motivation/Research Questions/Contributions), Related Work, Method, Results, Conclusion (fixed subsections Key Findings/Limitations/Future Work), headings translated into the notes language; Related Work/Method/Results take subsections from the paper's own sections; empty sections are omitted. Notes are written in the user's language (asks when unclear).
3. **Self-check (AI)** — checks `notes.md` against every rule in `references/style-guide.md` (the style guide doubles as the checklist), fixing and re-checking until every rule passes.
4. **Clean up (AI)** — deletes `text.md` and `pages/`, leaving only `notes.md` and `images/`.

`crop_figure.py` and `render_pages.py` import shared helpers (running-header detection, PDF CLI parsing) from `extract_text.py`, so the header rule stays identical across scripts.

### `evaluate-paper/` skill
Appraises one PDF paper against the user's research question; steps are in `evaluate-paper/SKILL.md`. PDF only, no text-extraction script (the AI reads the PDF directly). Terms are in `GLOSSARY.md`; decisions are in ADRs 0002 (appraisal without scores), 0003 (keyless script, keyed metrics via the user's own MCP) and 0004 (no CASP; MMAT covers trials and cohort studies); the spec is `.scratch/evaluate-paper/spec.md`.

1. **Article ID card (AI)** — bibliographic details, DOI, venue, article type judged from content, version read, review status; identifies only.
2. **First gate (AI)** — title and abstract only; a paper clearly unrelated to the question stops here with a short report labelled 暫不使用 that says where it differs (course: screening in two gates). Related, adjacent or unclear papers go on.
3. **External assessment** — two parts:
   - *Checklist (AI):* `references/checklist-selection.md` picks one by study design — AMSTAR 2 (systematic reviews of healthcare interventions, CC BY 4.0), MMAT (other empirical studies, paraphrased, registered copyright) — or none, in which case the report says so. Answers carry a paper location and are never summed.
   - *Metrics (code):* `scripts/fetch_metrics.py` (stdlib only, keyless) takes `--doi` or `--title` (candidates only) and optionally `--output FILE` (writes the JSON there so SKILL.md needs no shell redirect, which permission rules check separately) and prints OpenAlex and Crossref article numbers side by side, OpenAlex journal `2yr_mean_citedness` (JIF-style, not JIF), a `retraction` verdict (retracted / no_record_found / unknown), and `updates`; failures are named per source. Keyed data (OpenAlex after quota exhaustion, JIF, CiteScore) comes only from the user's own MCP, matched by capability and never named or recommended; without one the report writes 未取得.
4. **Content judgement (AI)** — the five rules in `references/content-judgement.md`; each outcome is ok / concern / not enough information with a location.
5. **Conclusion** — usage label 主報告 / 背景 / 比較 / 暫不使用 first, then 仍需確認. No scores; among the metrics only retraction can change the label. A paper unrelated to the question (item 2 not even adjacent) is 暫不使用.
6. **Write and save** — the report is written to `<temp>/evaluate-paper/<pdf-stem>/appraisal.md` (with `metrics.json`), self-checked against `references/report-format.md` and `content-judgement.md`, shown in a condensed view (conclusion, count of items still to confirm, a line when the retraction check is incomplete, article ID card; full text on request), and copied to `<output-dir>/<pdf-stem>/appraisal.md` only when the user agrees.

### `code-design/` skill
Language-agnostic guidance for designing new code structure and reviewing or refactoring existing code; pure Markdown (`code-design/SKILL.md` plus four one-level-deep topic files in `references/`), no scripts or assets, replying in the user's conversation language. Domain terms (模組, 介面, 深度, Leverage, Locality, 接縫, Adapter, 刪除測試) live in `GLOSSARY.md`; scope exclusions (no TDD/mocks/test doubles, no formatter/linter syntax rules) and single-stance resolutions for literature disagreements live in `docs/adr/0006-code-design-scope-and-stances.md` (**Depth** measured as caller **Leverage** rather than implementation length; unmutated data kept as pure data vs mutating state encapsulated with behavior; two-tier abstraction keeping concrete **Interface** shapes somewhat general-purpose while requiring two real **Adapters** for standalone **Seams**; explicit dependency reception wired via Pure DI in a Composition Root by default, allowing a single Service Locator lookup only at the entry point or legacy framework boundary); the spec is `.scratch/class-function-design/spec.md`.

`SKILL.md` holds the shared vocabulary, four core principles, four universal expression rules (intent naming aligned with `GLOSSARY.md`, honest-long-name responsibility splits, contract/rationale comments after refactoring obscure code, three-criterion ADR gate), and two workflows that load only the triggered topic references (`references/functions-and-errors.md`, `references/modules-and-abstraction.md`, `references/types-and-domain.md`, `references/dependencies.md`), each doubling as design rules and review red-flag checklist:
1. **Mode 1: Design New Code** — identify changing decisions and state-mutation needs → load triggered topic references → design key interfaces at least twice under contrasting constraints and compare **Depth**, **Locality**, and **Seam** placement → finalize contracts and self-check against every loaded rule.
2. **Mode 2: Review or Refactor Existing Code** — prioritize high-churn hotspots → scan for cross-module jump friction and run the **Deletion Test** on wrappers and single-adapter seams → load triggered topic references → report each violation with its location, trade-off rationale, and concrete refactoring move.

`tests/test_skill_files.py` checks every skill folder (a top-level, non-hidden directory with a `SKILL.md`) against the Agent Skills spec: frontmatter limited to `name`/`description`/`license`/`compatibility`/`metadata`/`allowed-tools` (`metadata` values must be strings, so `version` lives at `metadata.version`), `name` rules and folder match, description limits, `SKILL.md` under 500 lines, references one level deep, referenced paths exist, and no file under `references/`, `scripts/` or `assets/` that `SKILL.md` doesn't mention. Writing quality is not tested. Rule sources are in `.scratch/evaluate-paper/research/agent-skills-spec.md`.

### `evaluate-skill/` skill
Evaluates any AI agent skill's execution effectiveness (`with_skill` vs `without_skill`, optionally across multiple models); trigger-rate testing and security scanning are out of scope. Pure Python stdlib scripts plus three one-level-deep reference files (`references/evals-schema.md`, `references/cli-adapters.md`, `references/grading-and-report.md`). Domain terms (測項, 準則, 實驗組, 對照組, 隔離等級, 機械預檢, 盲測比較, 執行計畫表, 單題試跑, 同源評審) live in `docs/skill-eval/GLOSSARY.md`; decisions are in `docs/adr/0007-evaluate-skill-scope-and-stances.md`; the spec is `.scratch/evaluate-skill/spec.md`.

1. **Schema (`scripts/eval_schema.py`)** — validates `evals.json` (compatible with `benchmarks/code-design/evals.json`, plus optional `expected_references`, `must_contain`, `must_not_contain`, `expected_files`, `files`, `check_script`).
2. **Runner (`scripts/run_eval.py`)** — three-tier isolation: `strict-cli` (`run` in fresh temp workspace with `claude`/`codex`/`gemini` references or `custom` template, `--smoke`, `--resume`, internal `--dry-run`), plus `export-manual` and `import-manual` for `subagent` / `manual` fallbacks. Every unit writes `response.md` and uniform `meta.json` (missing metrics stay `null`).
3. **Mechanical pre-check (`scripts/precheck.py`)** — deterministic checks plus optional `check_script` hook, writing `precheck.json` with `hard_constraints` for judge prompts.
4. **Report (`scripts/report.py`)** — 2× position-swap blind comparison aggregation (both passes must agree for a win, else tie), same-family judge top warning banner, score-free Markdown report (`✔` / `✘` / `部分`, `未回傳／不支援` for `null` metrics, attribution of shared vs model-specific failures).

### `create-ci-workflow/` skill
Writes one CI workflow (normally `.github/workflows/ci.yml`) that runs the checks a project already has, and, when the user agrees, `.github/dependabot.yml`. Guidance only, no scripts; steps are in `create-ci-workflow/SKILL.md`, rules and their reasons in `references/design-rules.md`, and the two files it copies are `assets/ci-skeleton.yml` (adapted from scientific-python/cookie, BSD-3-Clause, notice kept in the header) and `assets/dependabot.yml`. Terms are in `docs/ci/GLOSSARY.md`; the spec and tickets are in `.scratch/github-workflow/`. It never commits or pushes, and publishing and deployment are out of scope.

1. **Analyse (AI)** — finds each check and its evidence (other CI config, then task runners, docs, tool config), the install command, language version, default branch, lockfile and monorepo sub-projects. Stops if a workflow already checks pull requests, or if there is no check at all.
2. **Ask (AI)** — only what the files cannot settle (conflicting commands, version and OS, services and secrets, installing for the trial run, running actionlint and zizmor, Dependabot), at most five questions, each with a recommended answer. Installing and running the two tools need an explicit yes.
3. **Trial run (AI)** — runs each check locally; passed, failed or not run, never hidden.
4. **Design table (AI)** — no file is written until the user approves it.
5. **Write (AI)** — the skeleton filled in: `permissions: {}` at the top, `contents: read` per job, timeouts, concurrency, one job per check; actions pinned to full version tags, or commit hashes if the user switches; an existing `actions.lock` is kept.
6. **Verify and lint (AI)** — rechecks each tag (and hash) with `git ls-remote`, then actionlint and zizmor; no config file or ignore comment is added to the user's project.
7. **Report (AI)** — files, evidence, what was not verified, and what the user must do (commit, secrets, required status checks).

### `benchmarks/olmocr/`
A manual development tool (not a skill, not pytest) that scores `extract_text.py` on the `multi_column` (order) and `long_tiny_text` (present) categories of olmOCR-Bench with the official scorer, and compares each run with the committed `baseline.json`. `setup_venv.py --python <3.11+>` builds the scorer's own gitignored `.venv`, `fetch.py` downloads the data into the gitignored `data/`, `run.py` extracts, scores and prints the delta (newly failing/passing test IDs); `run.py --update-baseline` accepts a run. PDFs with no text layer are excluded and counted. Details, exclusions and Windows workarounds are in `benchmarks/olmocr/README.md`; the spec is `.scratch/olmocr-bench/spec.md`.

### `benchmarks/compare-models/`
A manual development tool (not a skill) that runs `evaluate-paper` through `claude -p` on several models and compares the reports. `run.sh [--models opus,sonnet,haiku] [--runs N] [--pdf ...] [--question ...] [--out ...]` writes `<out>/<model>-<n>/{run.json,time.txt,appraisal.md,metrics.json}` (default `test-papers/output/compare`, gitignored); `check.py --dir <out>` checks the `report-format.md` rules that a plain text search can decide (1, 5, 8 retraction wording only, 9, 12, 16; rule 4 and the JIF wording of rule 8 were dropped because regular expressions on Chinese phrasing kept giving false alarms, and are left to the skill's self-check and `rubric.md`), prints cost, turns and time from `run.json`, the usage label of each run, whether `metrics.json` holds a retraction result (✘ when missing or unreadable, ⚠ when the status is `unknown` because every source failed, skipped for a short report that stopped at the first gate), and whether each model's labels agree across runs. Permission denials in `run.json` are not a pass/fail criterion: what matters is that the metrics and the retraction result were obtained. `rubric.md` is the manual rubric for facts and judgement quality, and `results-cs.md` records the rounds run so far. The prompt in `run.sh` tells the model to pick the title-search candidate itself, which departs from SKILL.md (the user picks).

### `benchmarks/create-ci-workflow/`
A manual record, not pytest: `rubric.md` is the rubric each trial of the skill is scored against, and `results.md` holds the trials run so far, one section per run. Trials are done by running the skill on a throwaway copy of a project and answering its questions as the user.

### Tests
- `tests/write_paper_notes/` drives its three scripts via `subprocess.run([sys.executable, script, ...])` only — CLI behavior, no direct imports. Crop trimming is asserted through the final box `crop_figure.py` prints, compared with the known layout of a generated PDF (`CROP_LAYOUT` in `conftest.py`) — no image analysis.
- `tests/evaluate_paper/` runs `fetch_metrics.py` as a subprocess against a fake local HTTP server that plays OpenAlex (`/openalex`) and Crossref (`/crossref`) via `--api-base`; tests never touch the real network. Only the script is tested; the checklists, content rules and report format are written guidance and are checked by `tests/test_skill_files.py` for structure only.
- `tests/evaluate_skill/` runs `eval_schema.py`, `run_eval.py`, `precheck.py`, and `report.py` offline against `tmp_path` fixtures and a Python stub CLI (`--agent custom`), never calling real LLM CLIs or the network.
- `tests/compare_models/` runs `benchmarks/compare-models/check.py` as a subprocess on generated report folders; `run.sh` is not under pytest (it needs the real `claude` CLI and is verified by a manual run).
- Each suite's `conftest.py` prepends its own skill's `scripts/` dir to `sys.path`; `.pylintrc` adds every `*/scripts` dir (relative to the working directory) via `init-hook`.
- `tests/test_skill_files.py` is repo-wide rather than per-skill; its negative cases build throwaway skill folders in `tmp_path` to prove each check fails on a violation.
- All test fixtures (sample PDFs) are generated at runtime inside `conftest.py` helpers (e.g. `_create_simple_pdf`, `_create_crop_pdf`) — there are no static fixture files on disk.

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), recorded as a `Status:` line. See `docs/agents/triage-labels.md`.

### Domain docs

Multi-context: `GLOSSARY-MAP.md` at the repo root points to one `GLOSSARY.md` per context; ADRs for all contexts live in `docs/adr/`. See `docs/agents/domain.md`.
