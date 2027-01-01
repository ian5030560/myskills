"""Isolated skill evaluation runner for evaluate-skill (stdlib only).

Supports three modes:
- `run`: strict-cli isolated execution in temp directories (`--smoke`, `--resume`, `--dry-run`)
- `export-manual`: generate clean copy-pasteable prompts without leaking expectations
- `import-manual`: import manual/subagent outputs into response.md + meta.json layout
"""

from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from eval_schema import load_and_validate_evals, make_case_slug, run_utf8_command

CONDITIONS = ("with_skill", "without_skill")
CONDITION_DIR_NAME = {
    "with_skill": "with",
    "without_skill": "without",
}

BUILTIN_AGENTS = ("claude", "codex", "gemini")


@dataclass(frozen=True)
class CommandContext:
    agent: str
    model: str
    prompt_file: Path
    prompt_text: str
    cwd: Path
    skill_dir: Path | None
    custom_cmd: str | None


@dataclass(frozen=True)
class RunConfig:
    evals_dir: Path
    skill_dir: Path
    out_dir: Path
    custom_cmd: str | None
    timeout: int


def _sanitize_segment(value: str) -> str:
    cleaned = "".join(ch if (ch.isalnum() or ch in "._-") else "-" for ch in value.strip())
    return cleaned.strip("-") or "default"


def _copy_fixtures(case: dict[str, Any], evals_dir: Path, workspace: Path) -> None:
    for rel in case.get("files") or []:
        src = (evals_dir / rel).resolve()
        if not src.exists():
            raise ValueError(f"fixture file not found for case {case['id']}: {src}")
        dst = workspace / Path(rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)


def _build_prompt(case: dict[str, Any], condition: str, skill_dir_name: str) -> str:
    base_prompt = case["prompt"].strip()
    if condition == "with_skill":
        skill_md_rel = f"{skill_dir_name}/SKILL.md"
        return (
            f"First read `{skill_md_rel}` and follow its instructions and on-demand "
            f"reference rules strictly. Do not load unrelated skills.\n\n"
            f"User request:\n{base_prompt}"
        )
    return base_prompt


def _build_command(ctx: CommandContext) -> list[str]:
    model_arg = [] if ctx.model == "default" else ["--model", ctx.model]
    if ctx.agent == "claude":
        return [
            "claude",
            "-p",
            "--output-format",
            "json",
            "--no-session-persistence",
            "--setting-sources",
            "user",
            "--strict-mcp-config",
            "--disable-slash-commands",
            *model_arg,
            ctx.prompt_text,
        ]
    if ctx.agent == "codex":
        return ["codex", "exec", "--json", *model_arg, ctx.prompt_text]
    if ctx.agent == "gemini":
        return ["gemini", "-p", ctx.prompt_text, "--output-format", "json", *model_arg]
    if ctx.agent == "custom":
        if not ctx.custom_cmd or not ctx.custom_cmd.strip():
            raise ValueError("--custom-cmd is required when --agent custom")
        rendered = ctx.custom_cmd.format(
            model=ctx.model,
            cwd=ctx.cwd.as_posix(),
            prompt_file=ctx.prompt_file.as_posix(),
            skill_dir=ctx.skill_dir.as_posix() if ctx.skill_dir else "",
        )
        return shlex.split(rendered, posix=True)
    raise ValueError(f"Unsupported agent: {ctx.agent!r}")


def _extract_tokens(payload: dict[str, Any]) -> int | None:
    if isinstance(payload.get("tokens"), int):
        return payload["tokens"]
    usage = payload.get("usage")
    if isinstance(usage, dict):
        if isinstance(usage.get("total_tokens"), int):
            return usage["total_tokens"]
        in_tok = usage.get("input_tokens")
        out_tok = usage.get("output_tokens")
        if isinstance(in_tok, int) and isinstance(out_tok, int):
            return in_tok + out_tok
    return None


def _parse_cli_output(stdout: str, stderr: str) -> tuple[str, list[str] | None, int | None, str]:
    """Extract (response_text, references_read, tokens, notes) from CLI stdout."""
    stripped = stdout.strip()
    if stripped:
        try:
            payload = json.loads(stripped)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            response_text = ""
            for key in ("response", "result", "text", "output"):
                if isinstance(payload.get(key), str):
                    response_text = payload[key]
                    break
            refs = payload.get("references_read")
            valid_refs = isinstance(refs, list) and all(isinstance(x, str) for x in refs)
            references_read: list[str] | None = refs if valid_refs else None
            tokens = _extract_tokens(payload)
            note = str(payload.get("notes", "")).strip()
            return response_text or stripped, references_read, tokens, note

    notes = f"stderr: {stderr.strip()}" if stderr.strip() else ""
    return stdout, None, None, notes


def _unit_dir(out_dir: Path, case: dict[str, Any], agent: str, model: str, condition: str) -> Path:
    case_slug = make_case_slug(case["id"], case.get("name"))
    agent_model = f"{_sanitize_segment(agent)}__{_sanitize_segment(model)}"
    return out_dir / case_slug / agent_model / CONDITION_DIR_NAME[condition]


def _default_out_dir(skill_name: str) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    return Path("benchmarks") / skill_name / "runs" / stamp


def _parse_models(raw_models: list[str] | None) -> list[str]:
    if not raw_models:
        return ["default"]
    parsed: list[str] = []
    for entry in raw_models:
        for part in entry.split(","):
            item = part.strip()
            if item and item not in parsed:
                parsed.append(item)
    return parsed or ["default"]


def _write_unit_artifacts(
    target_dir: Path,
    case_id: int | str,
    unit: dict[str, Any],
    outcome: tuple[str, list[str] | None, int | None, str, int],
    elapsed_ms: int,
) -> dict[str, Any]:
    response_text, refs, tokens, notes, exit_code = outcome
    meta = {
        "case_id": case_id,
        "agent": unit["agent"],
        "model": unit["model"],
        "condition": unit["condition"],
        "isolation_level": "strict-cli",
        "references_read": refs,
        "tokens": tokens,
        "duration_ms": elapsed_ms,
        "exit_code": exit_code,
        "notes": notes,
    }
    (target_dir / "response.md").write_text(response_text, encoding="utf-8")
    (target_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return meta


def _execute_unit(case: dict[str, Any], unit: dict[str, Any], cfg: RunConfig) -> dict[str, Any]:
    target_dir = Path(unit["target_dir"])
    target_dir.mkdir(parents=True, exist_ok=True)
    prompt_text = _build_prompt(case, unit["condition"], cfg.skill_dir.name)

    with tempfile.TemporaryDirectory(prefix="eval-skill-") as tmp_root:
        workspace = Path(tmp_root) / "workspace"
        workspace.mkdir(parents=True, exist_ok=True)
        _copy_fixtures(case, cfg.evals_dir, workspace)

        copied_skill_dir = None
        if unit["condition"] == "with_skill":
            copied_skill_dir = workspace / cfg.skill_dir.name
            shutil.copytree(cfg.skill_dir, copied_skill_dir)

        prompt_file = Path(tmp_root) / "prompt.txt"
        prompt_file.write_text(prompt_text, encoding="utf-8")

        cmd = _build_command(
            CommandContext(
                agent=unit["agent"],
                model=unit["model"],
                prompt_file=prompt_file,
                prompt_text=prompt_text,
                cwd=workspace,
                skill_dir=copied_skill_dir,
                custom_cmd=cfg.custom_cmd,
            )
        )
        start = time.monotonic()
        outcome = _invoke_cli(cmd, workspace, cfg.timeout)
        elapsed_ms = int((time.monotonic() - start) * 1000)

    return _write_unit_artifacts(target_dir, case["id"], unit, outcome, elapsed_ms)


def _invoke_cli(
    cmd: list[str], workspace: Path, timeout: int
) -> tuple[str, list[str] | None, int | None, str, int]:
    try:
        proc = run_utf8_command(cmd, cwd=workspace, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "", None, None, f"timed out after {timeout}s", -1
    except OSError as exc:
        return "", None, None, f"failed to launch CLI: {exc}", -1

    response_text, refs, tokens, notes = _parse_cli_output(proc.stdout, proc.stderr)
    return response_text, refs, tokens, notes, proc.returncode


def _plan_units(
    cases: list[dict[str, Any]],
    models: list[str],
    args: argparse.Namespace,
    out_dir: Path,
    skill_name: str,
) -> tuple[list[dict[str, Any]], int]:
    plan_units: list[dict[str, Any]] = []
    skipped = 0
    for case in cases:
        for model in models:
            for condition in CONDITIONS:
                target_dir = _unit_dir(out_dir, case, args.agent, model, condition)
                already_done = (target_dir / "response.md").is_file() and (
                    target_dir / "meta.json"
                ).is_file()
                if args.resume and already_done:
                    skipped += 1
                    continue
                skill_preview = (
                    Path(f"<temp>/workspace/{skill_name}") if condition == "with_skill" else None
                )
                sample_cmd = _build_command(
                    CommandContext(
                        agent=args.agent,
                        model=model,
                        prompt_file=Path("<temp>/prompt.txt"),
                        prompt_text="<prompt>",
                        cwd=Path("<temp>/workspace"),
                        skill_dir=skill_preview,
                        custom_cmd=args.custom_cmd,
                    )
                )
                plan_units.append(
                    {
                        "case_id": case["id"],
                        "agent": args.agent,
                        "model": model,
                        "condition": condition,
                        "target_dir": target_dir.as_posix(),
                        "command_preview": sample_cmd,
                    }
                )
    return plan_units, skipped


def _load_run_inputs(
    evals_arg: str, skill_dir_arg: str, out_dir_arg: str | None
) -> tuple[Path, Path, dict[str, Any], Path]:
    evals_path = Path(evals_arg).resolve()
    skill_dir = Path(skill_dir_arg).resolve()
    if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").is_file():
        raise ValueError(f"Skill directory must contain SKILL.md: {skill_dir}")
    data = load_and_validate_evals(evals_path)
    out_dir = (
        Path(out_dir_arg).resolve()
        if out_dir_arg
        else _default_out_dir(data["skill_name"]).resolve()
    )
    return evals_path, skill_dir, data, out_dir


def _cmd_run(args: argparse.Namespace) -> int:
    evals_path, skill_dir, data, out_dir = _load_run_inputs(
        args.evals, args.skill_dir, args.out_dir
    )
    cases = data["evals"][:1] if args.smoke else data["evals"]
    models = _parse_models(args.models)
    plan_units, skipped = _plan_units(cases, models, args, out_dir, skill_dir.name)

    if args.dry_run:
        summary = {
            "dry_run": True,
            "skill_name": data["skill_name"],
            "out_dir": out_dir.as_posix(),
            "smoke": bool(args.smoke),
            "resume": bool(args.resume),
            "planned_calls": len(plan_units),
            "skipped_completed": skipped,
            "units": plan_units,
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = RunConfig(
        evals_dir=evals_path.parent,
        skill_dir=skill_dir,
        out_dir=out_dir,
        custom_cmd=args.custom_cmd,
        timeout=args.timeout,
    )
    cases_by_id = {item["id"]: item for item in cases}
    failures = 0
    for unit in plan_units:
        meta = _execute_unit(cases_by_id[unit["case_id"]], unit, cfg)
        if meta["exit_code"] != 0:
            failures += 1

    print(
        f"Done: executed={len(plan_units)}, skipped={skipped}, "
        f"failed={failures}, out_dir={out_dir.as_posix()}"
    )
    return 0 if failures == 0 else 1


def _render_manual_pack(
    skill_name: str,
    skill_dir_name: str,
    cases: list[dict[str, Any]],
    models: list[str],
) -> tuple[str, list[dict[str, Any]]]:
    lines = [
        f"# Manual Prompt Pack: {skill_name}",
        "",
        "Run each prompt in a **brand-new conversation** so runs do not contaminate each other.",
        "Do not show expectations or other arms' prompts to the model.",
        "",
    ]
    manifest_units: list[dict[str, Any]] = []
    for case in cases:
        slug = make_case_slug(case["id"], case.get("name"))
        for model in models:
            for condition in CONDITIONS:
                prompt_text = _build_prompt(case, condition, skill_dir_name)
                label = "With Skill" if condition == "with_skill" else "Without Skill"
                lines.extend(
                    [f"## Case {slug} — {model} — {label}", "", "```text", prompt_text, "```", ""]
                )
                manifest_units.append(
                    {
                        "case_id": case["id"],
                        "case_slug": slug,
                        "model": model,
                        "condition": condition,
                    }
                )
    return "\n".join(lines), manifest_units


def _cmd_export_manual(args: argparse.Namespace) -> int:
    _, skill_dir, data, out_dir = _load_run_inputs(
        args.evals, args.skill_dir, args.out_dir
    )
    cases = data["evals"][:1] if args.smoke else data["evals"]
    models = _parse_models(args.models)
    out_dir.mkdir(parents=True, exist_ok=True)

    markdown, manifest_units = _render_manual_pack(
        data["skill_name"], skill_dir.name, cases, models
    )
    prompts_path = out_dir / "manual-prompts.md"
    manifest_path = out_dir / "manual-manifest.json"
    prompts_path.write_text(markdown, encoding="utf-8")
    manifest_path.write_text(
        json.dumps(
            {
                "skill_name": data["skill_name"],
                "isolation_level": "manual",
                "units": manifest_units,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Exported {len(manifest_units)} prompts to {prompts_path.as_posix()}")
    return 0


def _cmd_import_manual(args: argparse.Namespace) -> int:
    out_dir = Path(args.out_dir).resolve()
    response_path = Path(args.response_file).resolve()
    if not response_path.is_file():
        print(f"Response file not found: {response_path}", file=sys.stderr)
        return 1

    case_id: int | str = args.case_id
    case_name: str | None = None
    if args.evals:
        data = load_and_validate_evals(Path(args.evals).resolve())
        for item in data["evals"]:
            if str(item["id"]) == str(args.case_id):
                case_id = item["id"]
                case_name = item.get("name")
                break

    case_obj = {"id": case_id, "name": case_name or args.case_name}
    target_dir = _unit_dir(out_dir, case_obj, args.agent, args.model, args.condition)
    target_dir.mkdir(parents=True, exist_ok=True)

    response_text = response_path.read_text(encoding="utf-8")
    refs: list[str] | None = (
        None
        if args.references_read is None
        else [item.strip() for item in args.references_read.split(",") if item.strip()]
    )

    meta = {
        "case_id": case_id,
        "agent": args.agent,
        "model": args.model,
        "condition": args.condition,
        "isolation_level": args.isolation_level,
        "references_read": refs,
        "tokens": args.tokens,
        "duration_ms": args.duration_ms,
        "exit_code": 0,
        "notes": args.notes or "",
    }
    (target_dir / "response.md").write_text(response_text, encoding="utf-8")
    (target_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Imported {args.isolation_level} result into {target_dir.as_posix()}")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run or import skill evaluations.")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    run_p = sub.add_parser("run", help="Run isolated strict-cli evaluation.")
    run_p.add_argument("--evals", required=True)
    run_p.add_argument("--skill-dir", required=True)
    run_p.add_argument("--out-dir")
    run_p.add_argument("--agent", required=True, choices=(*BUILTIN_AGENTS, "custom"))
    run_p.add_argument("--models", action="append", help="Comma-separated or repeated model names")
    run_p.add_argument("--custom-cmd", help="Command template for --agent custom")
    run_p.add_argument("--smoke", action="store_true", help="Run only the first eval case")
    run_p.add_argument("--resume", action="store_true", help="Skip units with existing output")
    run_p.add_argument("--dry-run", action="store_true", help="Print plan without calling any CLI")
    run_p.add_argument("--timeout", type=int, default=300)

    exp_p = sub.add_parser("export-manual", help="Export clean manual prompt pack.")
    exp_p.add_argument("--evals", required=True)
    exp_p.add_argument("--skill-dir", required=True)
    exp_p.add_argument("--out-dir")
    exp_p.add_argument("--models", action="append")
    exp_p.add_argument("--smoke", action="store_true")

    imp_p = sub.add_parser("import-manual", help="Import manual or subagent output.")
    imp_p.add_argument("--out-dir", required=True)
    imp_p.add_argument("--evals", help="Optional evals.json to resolve canonical case id/name")
    imp_p.add_argument("--case-id", required=True)
    imp_p.add_argument("--case-name")
    imp_p.add_argument("--agent", required=True)
    imp_p.add_argument("--model", required=True)
    imp_p.add_argument("--condition", required=True, choices=CONDITIONS)
    imp_p.add_argument("--response-file", required=True)
    imp_p.add_argument("--references-read", help="Comma-separated relative paths read")
    imp_p.add_argument("--isolation-level", default="manual", choices=("manual", "subagent"))
    imp_p.add_argument("--tokens", type=int)
    imp_p.add_argument("--duration-ms", type=int)
    imp_p.add_argument("--notes")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.subcommand == "run":
            return _cmd_run(args)
        if args.subcommand == "export-manual":
            return _cmd_export_manual(args)
        return _cmd_import_manual(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
