---
name: evaluate-skill
description: Evaluate AI agent skills by comparing with-skill vs without-skill performance across one or more models using the user's current agent, local headless CLIs, or manual prompt packs. Use when asked to benchmark, A/B test, or compare skill execution quality across models; excludes trigger-rate testing and security scanning.
license: MIT
metadata:
  version: "1.0.0"
---

# Evaluate Skill

Evaluate a target skill's **execution effectiveness** (`with_skill` vs `without_skill`, optionally across multiple models) without locking into a single CLI, Docker sandbox, or paid API key. Reply in the user's conversation language.

Scope exclusions: trigger-rate optimization and security/supply-chain scanning are out of scope.

## Core terms

- **Eval Case (`測項`)**: one task prompt, optional fixtures, verifiable expectations, and expected references.
- **Expectation (`準則`)**: marked only `✔`, `✘`, or `部分` — never summed into a numeric total score.
- **With Skill (`實驗組`)** / **Without Skill (`對照組`)**: paired runs with vs without the target skill.
- **Isolation Level (`隔離等級`)**: `strict-cli` (temp workspace + CLI flags) > `subagent` (fresh subagent) > `manual` (copy-paste prompt pack).
- **Mechanical Pre-check (`機械預檢`)**: deterministic script checks injected as hard constraints into grading prompts.
- **Blind Comparison (`盲測比較`)**: anonymized 2× position-swap pairwise comparison; both orders must agree for a win, otherwise `tie`.
- **Execution Plan (`執行計畫表`)**: pre-flight approval table shown before any model call.
- **Smoke Run (`單題試跑`)**: running case 1 first to verify the pipeline before running remaining cases.
- **Same-Family Judge (`同源評審`)**: judge shares a model family with any tested model; allowed, but warned prominently at the top of the report.

## Workflow

### 1. Detect environment and ask only what is missing

1. Detect locally available headless CLIs (`claude`, `codex`, `gemini`, or any CLI the user mentions) and whether the current environment supports fresh-context subagents.
2. Read the target skill's `SKILL.md` and check for existing cases at `benchmarks/<skill-name>/evals.json` (or the user-specified path).
3. Ask **at most 1 round (≤ 3 questions)** only for information the user did not already state:
   - Which agent / isolation mode to use (present detected options).
   - Single model (`with` vs `without`) or multiple models to compare. Never guess model names; leave unspecified models as CLI default and show that in the Execution Plan.
   - Do **not** re-ask details the user already gave verbally.
4. If `evals.json` does not exist yet, read `references/evals-schema.md`, draft 3–5 realistic cases (including at least one boundary/negative case), and get user confirmation before proceeding. Validate the file with:
   ```text
   python evaluate-skill/scripts/eval_schema.py --evals <path>
   ```

### 2. Discover CLI flags and present the Execution Plan

1. For `strict-cli`, read `references/cli-adapters.md` and follow its flag discovery order: local `<cli> --help` → built-in reference template → official docs via web search (only if needed) → `custom` template.
2. For `subagent`, explicitly warn the user that subagents may still inherit project-level instructions or installed skill lists. When the current repository contains sibling or overlapping skills covering the same domain, proactively recommend `strict-cli` or `manual` to obtain a clean `without_skill` baseline.
3. Internally run the runner with `--dry-run` (zero model calls) to verify schema, paths, and exact call count. Do **not** dump raw temp paths or command lists into chat unless the user asks to debug.
4. Present the **Execution Plan** (including case count, tested agents/models, `isolation_level`, estimated total calls, judge model recommendation / same-family notice, and whether blind comparison is enabled) with three choices:
   1. **Run Case 1 as a Smoke Run (recommended)**
   2. **Run all cases**
   3. **Adjust parameters**

Never invoke any model before the user approves the Execution Plan.

### 3. Execute (`strict-cli`, `subagent`, or `manual`)

- **`strict-cli`** (preferred): run `scripts/run_eval.py run --evals <path> --skill-dir <dir> --agent <name> --models <list> [--smoke] [--resume]`. After a successful `--smoke` run, ask whether to continue with `--resume` so Case 1 is not re-run.
- **`subagent`**: spawn fresh-context subagents for each `(case, model, condition)` unit, asking `with_skill` subagents to report exact reference files read. Give `without_skill` subagents an explicit positive boundary: answer using only general knowledge and the task prompt itself, reading only fixture files explicitly named in the case prompt. Save raw outputs and import them via `scripts/run_eval.py import-manual --isolation-level subagent ...`.
- **`manual`**: export clean prompts via `scripts/run_eval.py export-manual ...`, wait for the user to run them in fresh chats, and import each response via `scripts/run_eval.py import-manual --isolation-level manual ...`.

Missing `tokens`, `duration_ms`, or `references_read` stay `null` — never invent estimates.

### 4. Pre-check, grade, and generate the report

1. Run deterministic checks:
   ```text
   python evaluate-skill/scripts/precheck.py --evals <path> --run-dir <run-dir>
   ```
2. Read `references/grading-and-report.md`. Grade each expectation as `✔`, `✘`, or `部分` with evidence, injecting `precheck.json` hard constraints verbatim into grading prompts (save to `<run-dir>/grades.json`).
3. Run 2× position-swap **Blind Comparison** only when enabled by the user or to break a tie on hard expectations (default within-model `with_skill` vs `without_skill`; save raw AB/BA outcomes to `<run-dir>/blind.json`).
4. Build the final report:
   ```text
   python evaluate-skill/scripts/report.py --evals <path> --run-dir <run-dir> [--judge-model <model>]
   ```

### 5. Deliver results

Report the path to `<run-dir>/report.md` and a concise summary: `with_skill` vs `without_skill` lift, model differences, same-family or isolation caveats, and failure attribution (unclear skill rule vs model capability gap). Never run `git commit` or modify the target `SKILL.md` automatically.

## References and scripts

- `references/evals-schema.md` — `evals.json` input schema, uniform `meta.json`, run layout, and drafting guide.
- `references/cli-adapters.md` — CLI flag discovery order, built-in templates, Windows tips, and fallback rules.
- `references/grading-and-report.md` — `✔`/`✘`/`部分` rules, hard constraints, 2× position-swap blind comparison, and report format.
- `scripts/eval_schema.py` — validates `evals.json` (stdlib only).
- `scripts/run_eval.py` — `strict-cli` isolated runner plus `export-manual` / `import-manual` (stdlib only).
- `scripts/precheck.py` — mechanical pre-check engine and optional `check_script` hook runner (stdlib only).
- `scripts/report.py` — 2× position-swap aggregator, same-family detector, and Markdown report generator (stdlib only).
