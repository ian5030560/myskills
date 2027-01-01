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

Detect model families heuristically (for example `anthropic` for Claude/Sonnet/Opus/Haiku, `openai` for GPT/Codex/o-series, `google` for Gemini).

- If the judge model shares a family with **any** tested model, **do not block the run**.
- Emit a prominent warning banner at the **top of `report.md`** naming the judge and shared family, noting self-preference bias risk, and recommending a cross-family judge or human spot-check.

## Report sections (`report.md`)

1. **Same-family warning banner** (only when applicable).
2. **Run overview**: target skill, cases, tested agent/model pairs, `isolation_level` per arm, judge model, and cost/latency table (`未回傳／不支援` whenever a metric is `null`).
3. **Expectation comparison matrix**: per-case table comparing `with_skill` vs `without_skill` per model using only `✔`, `✘`, `部分` (plus mechanical pre-check highlights).
4. **Blind comparison results** (only when triggered): canonical outcome (`勝` / `平` / `負`), pass 1 and pass 2 decisions, and concise rationale.
5. **Failure attribution summary**:
   - Shared failures across **all** tested models → likely unclear skill instruction (`偏向規則寫得不夠清楚`).
   - Failures limited to a **subset** of models → likely model capability gap (`偏向模型能力上限`).
6. **Evidence paths**: links to raw `response.md`, `meta.json`, and `precheck.json`. Never commit automatically.
