# `evals.json` Schema and Artifact Contract

This reference defines the input schema for evaluation cases and the uniform output layout shared across all three isolation levels (`strict-cli`, `subagent`, `manual`).

## Input: `evals.json`

Default location in the target project: `benchmarks/<skill-name>/evals.json` (never inside the target skill folder itself, so packaging and orphan checks stay clean).

### Top-level fields

| Field | Required | Type | Notes |
| --- | --- | --- | --- |
| `skill_name` | Yes | non-empty string | Matches the target skill folder name. |
| `evals` | Yes | non-empty array | List of evaluation case objects. |

### Per-case fields

| Field | Required | Type | Notes |
| --- | --- | --- | --- |
| `id` | Yes | integer or non-empty string | Unique within the file. |
| `name` | No | non-empty string | Short slug-friendly label. |
| `mode` | No | non-empty string | E.g. `Mode 1`, `Negative / Scope Exclusion`. |
| `prompt` | Yes | non-empty string | User task prompt sent verbatim to both arms. |
| `expectations` | Yes | non-empty array | Strings or objects with a non-empty `text` field (optional `category`). |
| `expected_references` | No | string array | Skill-relative paths expected to be read when the skill is active. |
| `must_contain` | No | string array | Substrings required in `response.md`. |
| `must_not_contain` | No | string array | Substrings forbidden in `response.md`. |
| `expected_files` | No | string array | Relative file paths expected in the unit output directory. |
| `files` | No | string array | Fixture paths (relative to the `evals.json` directory) copied into each isolated workspace. |
| `check_script` | No | non-empty string | Optional Python hook path (relative to the `evals.json` directory or absolute) for domain-specific checks. |

## Output layout per run

```text
benchmarks/<skill-name>/runs/<YYYYMMDD-HHMM>/
├── precheck.json
├── grades.json            # optional, per-expectation ✔ / ✘ / 部分 + evidence
├── blind.json             # optional, raw AB and BA winners
├── report.md
└── <case-slug>/
    └── <agent>__<model>/
        ├── with/
        │   ├── response.md
        │   └── meta.json
        └── without/
            ├── response.md
            └── meta.json
```

## Uniform `meta.json`

Every execution unit writes UTF-8 JSON with these keys:

- `case_id`: string or int matching the case `id`.
- `agent`: CLI or agent name (e.g. `codex`, `gemini`, `custom`, `subagent`, `manual`).
- `model`: model identifier or `default`.
- `condition`: `"with_skill"` or `"without_skill"`.
- `isolation_level`: `"strict-cli"`, `"subagent"`, or `"manual"`.
- `references_read`: array of relative paths read, or `null` when the runner cannot observe file reads.
- `tokens`: integer total tokens, or `null` when not reported.
- `duration_ms`: integer elapsed milliseconds, or `null` when not reported.
- `exit_code`: integer exit status, or `null` when not applicable.
- `notes`: string recording caveats, stderr summary, or isolation reminders.

Missing metrics stay `null` and render in reports as `未回傳／不支援` rather than `0` or estimates.

## Optional `check_script` hook contract

Invoked with Python and the flags `--response <file> --meta <file> --unit-dir <dir>`.

- Exit `0` with optional JSON stdout `{"checks": [{"name": "...", "passed": true, "detail": "..."}], "hard_constraints": ["..."]}` records structured findings.
- Non-zero exit or invalid JSON is recorded as a failed hook check with stderr/stdout detail rather than aborting the whole run.

## Drafting cases when `evals.json` is missing

Draft 3 to 5 realistic cases after reading the target skill's main document:

1. Cover the skill's primary workflows and distinct reference topics.
2. Include at least one boundary or negative case (out-of-scope request or anti-pattern).
3. Keep each expectation verifiable (`✔` / `✘` / `部分`), avoiding vague numeric rubrics.
4. Show the drafted cases to the user and obtain approval before running any evaluation.
