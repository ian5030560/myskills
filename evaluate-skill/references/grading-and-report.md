# Grading, Blind Comparison, and Report Rules

This reference defines the two-stage evaluation rules that turn raw outputs and mechanical pre-checks into an honest, score-free Markdown report.

## Scoring philosophy: marks only, no total scores

Every expectation receives exactly one mark:

- `✔`: clearly satisfied with cited evidence from `response.md` or `meta.json`.
- `✘`: clearly violated or missing.
- `部分`: partially satisfied or ambiguous; explain what is present and what is missing.

Do **not** compute weighted sums, 1–5 averages, or numeric model leaderboards. Numeric totals hide severe failures (such as fabricated facts, missed reference reads, or scope violations) behind polished prose. You may count expectations satisfied (e.g. `4/5`) for quick scanning, never as a single quality score.

## Stage 1: Mechanical pre-checks as hard constraints

Before any LLM grading runs, execute deterministic checks against every unit:

- `expected_references`: report both missing expected references and unexpected extra references. If `references_read` is `null` (runner did not expose tool reads), mark `not_reported` instead of silently passing or falsely failing.
- `must_contain`: verify required substrings appear in `response.md`.
- `must_not_contain`: verify forbidden substrings are absent from `response.md`.
- `expected_files`: verify expected relative files exist in the unit directory.
- Optional `check_script`: include domain-specific pass/fail findings and emitted constraints.

Inject every factual finding verbatim into the grader and blind-comparison prompts as **hard constraints** (for example: `"Missing expected references: <missing-ref-path> — do not mark reference adherence as ✔"`).

## Stage 2: Two-stage grading and 2× position-swap blind comparison

### When to trigger blind comparison

Trigger pairwise blind comparison **only** when:

- The user explicitly enabled it in the Execution Plan, **or**
- Two outputs tied on hard expectations and a qualitative tie-breaker is needed.

Default pairing is **within the same model** (`with_skill` vs `without_skill`). Cross-model pairwise comparisons run **only** when the user explicitly requests head-to-head model comparison.

### Position-swap debiasing

To eliminate first-position bias:

1. Anonymize both outputs as `A` and `B` (strip condition names, model names, and metadata labels).
2. Run pass 1 presenting `(A, B)` and record whether the judge picked `first`, `second`, or `tie`.
3. Run pass 2 presenting `(B, A)` and record whether the judge picked `first`, `second`, or `tie`.
4. Unswap pass 2 back to canonical `(A, B)` labels:
   - Canonical `A` wins **only** if `A` won both passes.
   - Canonical `B` wins **only** if `B` won both passes.
   - Any disagreement or tie yields `tie` (`平手`).

### Same-family judge disclosure

Resolve model families online-first via the public keyless OpenRouter models registry (`urllib.request`, short timeout), falling back to local heuristic rules (`anthropic` for Claude/Sonnet/Opus/Haiku, `openai` for GPT/Codex/`o\d+`, `google` for Gemini/PaLM/Bard, `meta` for Llama, `alibaba` for Qwen, `deepseek` for DeepSeek; `"unknown"` otherwise) when offline, timed out, or missing.

- If the judge model shares a family with **any** tested model, **do not block the run**.
- Emit a prominent warning banner at the **top of `report.md`** naming the judge and shared family, noting self-preference bias risk, and recommending a cross-family judge or human spot-check.

## Report sections (`report.md`)

1. **Same-family warning banner** (only when applicable).
2. **Run overview**: target skill, cases (by default omitting unexecuted cases into a single-line summary unless `--all-cases` is passed), tested `agent/model` pairs, `isolation_level` per arm (`未回傳／不支援` when missing or `null`), judge model, `tokens / 耗時 (ms)` table (`未回傳／不支援` whenever a metric is `null`), `未回傳` when `references_read` is `null`, conditional `### 機械預檢明細` for failed/`not_reported` units, and conditional `### 執行異常與備註` for non-zero `exit_code` or non-empty `notes`.
3. **Expectation comparison matrix**: per-case table comparing `agent/model (with)` vs `agent/model (without)` using only `✔`, `✘`, `部分` (or `未評`), preceded by mechanical pre-check highlights when present and followed by non-empty `evidence` excerpts from `grades.json`.
4. **Blind comparison results** (only when triggered): canonical outcome (`勝` / `平`), pass 1 and pass 2 decisions, and concise rationale.
5. **Failure attribution summary**:
   - Shared failures across **all evaluated** models (when ≥ 2 models evaluated) → likely unclear skill instruction (`偏向規則寫得不夠清楚`).
   - Failures limited to a **subset** of evaluated models → likely model capability gap (`偏向模型能力上限`).
   - Single evaluated model → explicitly separated (`單一受測模型（無法區分規則或模型上限）`).
6. **Evidence paths**: relative links to `precheck.json`, optional `grades.json`/`blind.json`, and each unit's `response.md` and `meta.json`. Never commit automatically.
