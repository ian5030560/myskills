# CLI Adapters and Isolation Guide

Use this reference when running evaluations in `strict-cli` mode or falling back to `subagent` / `manual` modes.

## CLI flag discovery order

Because agent CLIs evolve quickly, always verify flags against the locally installed binary before launching a run:

1. **Local `--help`** (source of truth, works offline): inspect `<cli> --help` (and relevant subcommand `--help`).
2. **Built-in reference templates** below for common starting flags.
3. **Official documentation via web search** only when the CLI is unfamiliar or `--help` lacks headless/isolation flags.
4. **Confirm in the Execution Plan** before executing any model call.

Never assume a flag exists solely from memory or a blog post.

## Built-in reference templates

All templates run inside a fresh temporary working directory containing only that case's fixture files. For `with_skill`, the target skill folder is copied into the temp directory and the prompt points to its `SKILL.md`; for `without_skill`, the skill folder is neither copied nor mentioned.

| Adapter | Typical headless command shape | Isolation notes & caveats |
| --- | --- | --- |
| `claude` | `claude -p --output-format json --no-session-persistence --setting-sources user --strict-mcp-config --disable-slash-commands [--model <model>] <prompt>` | Avoid `--bare` when relying on subscription/OAuth login (it only accepts API key / helper auth in documented behavior). Verify exact flags via local `claude --help`. |
| `codex` | `codex exec --json [--model <model>] <prompt>` | Verify read-only/sandbox and config-isolation flags via local `codex exec --help`. |
| `gemini` | `gemini -p <prompt> --output-format json [--model <model>]` | Verify headless and extension-isolation flags via local `gemini --help`. |
| `custom` | User-supplied template with placeholders `{model}`, `{cwd}`, `{prompt_file}`, `{skill_dir}` | Place `{prompt_file}` cleanly or pass prompt text via stdin when supported. Keep placeholders shell-safe (avoid raw string interpolation of untrusted prompt content). |

## Windows compatibility checklist

- Run Python helpers with `encoding="utf-8"` on every file read/write and subprocess call (legacy `cp950` consoles fail on non-ASCII text).
- Avoid `select.select()` on pipes (unsupported on native Windows; raises `WinError 10038`).
- Avoid PowerShell `>` redirection for JSON files (defaults to UTF-16 LE on Windows PowerShell 5.1); let Python write UTF-8 files directly.
- Avoid bash-only wrapper scripts; run cross-platform Python executables directly.

## Subagent fallback (`isolation_level: "subagent"`)

When no suitable headless CLI is installed (or the user asks to use the current agent's subagents):

- Launch a fresh-context subagent per `(case, model, condition)` unit.
- Before starting, warn the user that subagents may still inherit project-level instructions (e.g. repository guide files or auto-discovered skill lists), so `without_skill` is not strictly isolated.
- When the workspace repository already contains sibling or overlapping skills (for example, another skill in `.agents/skills/` covering the same domain as the target skill), proactively recommend `strict-cli` or `manual` so the `without_skill` control arm stays uncontaminated.
- Give `without_skill` subagents a positive boundary instruction: answer solely from general knowledge and the task prompt itself, reading only fixture files explicitly referenced by the case prompt.
- Require `with_skill` subagents to list the exact skill reference files they read so `references_read` can be recorded honestly.
- Record `isolation_level: "subagent"` in `meta.json` and save outputs using the standard import command.

## Manual prompt-pack fallback (`isolation_level: "manual"`)

When neither a headless CLI nor subagents are available (e.g. web chat UIs):

- Generate clean copy-pasteable prompts separating `without_skill` and `with_skill` without leaking `expectations`, `must_contain`, or `must_not_contain`.
- Ask the user to run each prompt in a brand-new conversation and save each raw answer to a file.
- Import each saved file with `isolation_level: "manual"` so it flows through the exact same pre-check, grading, and report pipeline.
