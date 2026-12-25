# Design rules

Rules for turning what the analysis found into a CI workflow, with the reason for each. `SKILL.md` says when to apply them.

## Contents

- [When to stop](#when-to-stop)
- [Evidence](#evidence)
- [Missing checks](#missing-checks)
- [Questions](#questions)
- [Dependabot](#dependabot)
- [Fixed rules of the skeleton](#fixed-rules-of-the-skeleton)
- [Language setup and caching](#language-setup-and-caching)
- [Pinning actions](#pinning-actions)

## When to stop

The skill writes a CI workflow only into a repo that has checks and no workflow that already checks pull requests. It never edits, renames or deletes an existing workflow.

**A workflow already checks pull requests.** Read every file under `.github/workflows/` (`*.yml` and `*.yaml`). With no such folder or no such file, nothing stops the skill here; go on. A workflow checks pull requests when both hold:

- **It runs on pull request code.** Its `on:` includes `pull_request`, `pull_request_target` or `merge_group`, or `push` without a `branches:` or `tags:` filter that limits it to the default branch, release branches or tags. A workflow triggered only by `workflow_call` is judged through the workflows that call it.
- **It runs a check.** Any of its jobs has a `run:` step that runs a check command (tests, lint, type checks, build), directly or through a task runner target or package script that runs one (for example `make test`, `npm test`, `tox`); uses an action whose purpose is a check (for example `golangci/golangci-lint-action`); or calls a reusable workflow (`uses: ./.github/workflows/<file>` or `owner/repo/.github/workflows/<file>@ref`) that runs one. When a called workflow from another repo cannot be read, count it as running a check and say so.

This holds whatever the workflow is called and however few checks it runs: a pull request workflow that runs only lint stops the skill. If any workflow checks pull requests, stop before the design table, write nothing, and tell the user:

- each such workflow file, with its pull request triggers and the checks it runs: job id and command or action;
- the checks found in the project's files that those workflows do not run, as information only. Do not run the full evidence search for this: use only the files you opened to see what the workflows' commands do (for example the `package.json` script behind `npm test`), or say there are none known;
- that this skill does not edit or extend existing workflows, so it is leaving them as they are.

Do not offer to change those workflows or suggest edits to them: reviewing or editing an existing workflow is outside this skill.

**The project has no checks.** If, after the evidence search below, no check has a command and evidence, stop before the design table, write nothing, and tell the user:

- that no check was found, and what was looked for (the evidence sources in order);
- the commands found but left out, with the reason (for example a documented command that is a release step);
- that a CI workflow with no checks would always pass, so none was written, and that this skill does not add test or lint tools.

You may say the user can run the skill again once the project has a documented check, but do not recommend specific tools. A "Missing checks" list is not needed here: every kind is missing.

**Other workflows.** Workflows that do not check pull requests do not stop the skill, even when they run a check: a deploy that builds on pushes to the default branch, a release that runs the tests on tag pushes, a nightly scheduled test run, a labelling bot. Go on as usual and leave those files untouched. Their checks run too late or too rarely to guard pull requests, so the new workflow may run the same commands; that is intended. If `.github/workflows/ci.yml` already exists as one of them, name the new file `checks.yml` instead and show the name in the design table; if `checks.yml` is taken too, ask the user for a name in the design table.

Another CI system's config (`.gitlab-ci.yml`, `.circleci/`, `azure-pipelines.yml`) does not stop the skill: it is evidence (level 1 below), not a GitHub workflow.

## Evidence

Look for each check's command in this order and take the first source that states it. Record the file and the line or section as its **evidence**:

1. Existing CI config: another CI system's config (`.gitlab-ci.yml`, `.circleci/`, `azure-pipelines.yml`, a docs host's build config such as `.readthedocs.yaml`), or the check and install steps of the workflows under `.github/workflows/` that do not check pull requests (one that does has already stopped the skill), for example the test command of a release workflow.
2. Task runners: `tox.ini`, `noxfile.py`, `Makefile`, `package.json` `scripts`, `justfile`, `Taskfile.yml`, `pyproject.toml` script tables.
3. Docs and setup scripts written for agents or developers: `CLAUDE.md`, `AGENTS.md`, `README`, `CONTRIBUTING`, the setup commands of `.devcontainer/`.
4. Tool config files: for example `[tool.pytest.ini_options]` or `pytest.ini`, `.pylintrc`, `ruff.toml`, `.eslintrc*`, `tsconfig.json`, `mypy.ini`.

When two sources give different commands for the same check, at the same level or at different levels, do not pick one silently: it is a conflict to ask about (see "Questions"). Until the user answers, the recommended source is the one this order puts first; at the same level, the one split into separate commands (one per folder or sub-project), since each becomes its own job and a failure names its folder.

Leave out commands that are not checks even when they are documented: install or release targets, single-test examples, tools the docs call manual or that need downloads, credentials or a specific local setup, and commands that depend on another CI system's environment (for example `$READTHEDOCS_OUTPUT`); for the last, take the same check from the next source that states it. List each under "Left out" with the reason.

When only a tool config file shows a check, write the tool's usual invocation (for example `pytest` for a pytest config) and mark it as an **inferred command** everywhere it appears: in the design table and in the report. A tool the project never mentions gets no job.

Install steps follow the same rule. Use the install command the evidence gives; when several sources give one, take the one that installs every tool the checks run. If nothing installs a tool that a check runs, add the install as an inferred command. A single install command shared by all checks is used in every job.

When several commands are listed for one kind of check (for example one test command per sub-folder), each is its own check and gets its own job. Commands that differ only by language version (for example tox environments `py3.12`, `py3.13`) are one check run on several versions: they are a question about versions, and the chosen version goes into the command (for example `tox run -e py${{ matrix.python }}`).

Read the language version from the project's own files. A file that names exactly one version settles it, unless another file also gives a range or a list: `.python-version`, `.nvmrc`, `.node-version`, `.tool-versions`, the `go` line of `go.mod`, `rust-toolchain.toml`. With both, ask, and recommend the single version. Files that give a range or a list only hint at it: `requires-python` or `python_requires`, `engines` in `package.json`, version classifiers, a `tox.ini` or `noxfile.py` version list. A range, a list, or no version at all is a question about versions (see "Questions"); its recommended answer is one version, the newest stable release that every hint allows (inside the range and, when a list is given too, not above its highest entry), or the newest stable release when nothing is declared, written out as major and minor (for example `"3.14"`, not `"3.x"`). Find the newest stable release from the versions the setup action can install: for Python and Node, `git ls-remote --tags --refs` on `actions/python-versions` or `actions/node-versions`, skipping tags that contain `alpha`, `beta` or `rc`.

Find the default branch with `git symbolic-ref --short refs/remotes/origin/HEAD` (strip the `origin/` prefix) or `gh repo view --json defaultBranchRef`. With neither available, use the current branch name of the main checkout and mark it as a guess in the design table.

## Missing checks

Compare the checks found with these kinds: tests, lint, type checks, build. A kind is missing when the project's files give no command for it. Count only the kinds that fit the project: type checks for languages that have them (Python with type hints, TypeScript), build for projects that produce something to build (a compiled language, a package, a bundled front end); a plain script repo or a static site with no build step has no build to miss.

Missing checks change nothing in the workflow: the jobs come only from the checks found, and the skill adds no tool, config file or command for a missing kind. A tool that has a config file but no documented command is not missing: it is an inferred command (see "Evidence"). List the missing kinds in the report as information only.

## Questions

Ask only what the project's files cannot settle, in one message, before the design table. Ask each kind below at most once, and never more than five questions in all. When a kind has several items, such as conflicts for two checks, put them in the one question, each with its own recommended answer.

**Conflicting evidence.** Two sources give different commands for the same check (see "Evidence"), for example the README says `pytest` and the Makefile's `test` target runs `pytest tests/unit`. A difference that does not change what is checked is not a conflict: `python -m pytest` and `pytest`, or `make test` whose target runs the documented command. One combined command against the same commands split per folder is a conflict, since it changes the jobs; recommend the split one. Show both commands with their evidence. Recommend the source the evidence order puts first.

**Versions and operating systems.** Ask when the language version is not settled by a single-version file (see "Evidence"), or when the files hint at an operating system other than Linux: a statement that the project supports Windows or macOS, OS-specific code paths or dependencies, a tool config listing platforms. An `Operating System :: OS Independent` classifier, or a note about a developer's own machine, is not such a hint. Show what the files say. Recommend one version on `ubuntu-latest`, or the one other OS the project needs if it does not run on Linux at all. Several versions or systems apply to the test jobs only, so say what that costs (number of runs per test job); lint, type checks, docs and build run once, on the newest chosen version and the first chosen system, unless the user asks for them too. When the version is settled and nothing hints at another OS, do not ask.

**External services and secrets.** Ask when a check's evidence shows it needs something the runner does not have: a database or other service (a `docker-compose.yml` used by the tests, a service URL in the test config, a README step that starts one), or a credential (an environment variable such as an API key that the tests read, an `.env.example` the tests need). Name the check and what it needs, with the evidence. Recommend:

- for a service that runs in a container (PostgreSQL, Redis, and so on): a service container in that job (`services:` with the image and test-only settings written in the workflow);
- for a credential: leaving the check out and listing it under "Left out". Pull requests from forks get no secrets, so a check that needs one fails on every outside contribution. The other answer is to read it from a repository secret (`${{ secrets.<NAME> }}`), which the user then has to add.

**Dependabot.** Ask whether to add Dependabot for the actions, as "Dependabot" below describes: whether to create `.github/dependabot.yml`, or, when that file exists without a GitHub Actions entry, whether to add only that entry. Recommend yes: Dependabot then opens a pull request for each new release of the actions; without it the tags stay where they were written, security fixes included.

**What not to ask.** Anything the files or these rules settle: which checks exist and their commands when the sources agree, the install command, the default branch, the cache, the triggers, permissions, timeouts, pinning, the file name. The design table shows all of these, and the user can change them there.

**How to ask.** Number the questions. Under each, give the recommended answer and one line on why. End by saying that a question left unanswered takes its recommended answer, and that replying "OK" takes all of them. When there is nothing to ask, say nothing about questions and show the design table.

Answers change the design table and the workflow:

- a conflict answer sets that check's command and evidence; the other command goes under "Left out";
- several versions or systems become a `strategy.matrix` on each test job, with `fail-fast: false` (so one failing version does not cancel the others) and the matrix value in the job `name:`;
- a job that runs on Windows gets `defaults: run: shell: bash`, so that its commands mean the same as on Linux (the Windows default, PowerShell, does not expand `*` for other programs);
- a service becomes a `services:` entry on the jobs that need it; a credential becomes an `env:` entry reading the secret on the step that needs it, or the check moves to "Left out".

## Dependabot

Look for an existing config at `.github/dependabot.yml` or `.github/dependabot.yaml`, and for Renovate in any of: `renovate.json`, `renovate.jsonc`, `renovate.json5`, `.github/renovate.json`, `.github/renovate.jsonc`, `.github/renovate.json5`, `.gitlab/renovate.json`, `.gitlab/renovate.jsonc`, `.gitlab/renovate.json5`, `.renovaterc`, `.renovaterc.json`, `.renovaterc.jsonc`, `.renovaterc.json5`, or a `"renovate"` key in `package.json`.

| Found (`dependabot.yml` below means either `.github/dependabot.yml` or `.github/dependabot.yaml`) | What to do |
|:---|:---|
| Renovate config | Do not ask and write no Dependabot config: two bots would open duplicate pull requests. Say so in the design table and the report. |
| `dependabot.yml` with a `github-actions` entry (`package-ecosystem` set to `github-actions`, quoted or not) | Do not ask and change nothing; the actions are already covered. Say so in the design table. |
| `dependabot.yml` without that entry | Ask whether to add only the entry. On yes, append the `github-actions` item of the fixed config to the existing `updates:` list, in the file's own indentation and quoting, and leave every other line as it is. |
| Both `dependabot.yml` and `dependabot.yaml` | Do not ask and change neither; say in the design table and the report that there are two configs and the user should keep one. |
| Neither | Ask whether to create `.github/dependabot.yml`. On yes, write the fixed config without its header block. |

The fixed config (the Dependabot asset that `SKILL.md` names) is: GitHub Actions only, checked weekly, a release must be 7 days old before Dependabot proposes it (`cooldown`), and all action updates come in one pull request (`groups`). The waiting time lets a broken or hijacked release be found and pulled before it reaches the project; one grouped pull request keeps the noise down. It does not touch the project's other dependencies; that is the user's own choice. Grouping applies to version updates; security alerts and security-update pull requests are separate repository settings, not part of this file. Renovate set up only at the organisation level leaves no file in the repo and cannot be seen; the user's answer to the question covers that case.

## Fixed rules of the skeleton

Every generated workflow keeps all of these. The skeleton already encodes them.

| Rule | In the workflow | Why |
|:---|:---|:---|
| Triggers | `pull_request`, and `push` to the default branch only | Checks both PRs and the main line. A push to a feature branch with an open PR would otherwise run twice. |
| No high-privilege triggers | never `pull_request_target`, `workflow_run`, `issue_comment` | They run with write tokens and secrets on code from outside the repo. A checks-only workflow never needs them. |
| Permissions | top-level `permissions: {}`; each job `contents: read` | A compromised step can then read the repo and nothing else. Leaving `permissions` out gives the repo's default token, which may allow writes. |
| Token | checkout with `persist-credentials: false` | Otherwise the token stays in `.git/config` for every later step to read. |
| Concurrency | group `${{ github.workflow }}-${{ github.event.pull_request.number \|\| github.run_id }}`, `cancel-in-progress: true` | A new push to a PR makes the old run useless, so it is cancelled. Pushes to the default branch each get their own group (the run id), so none is cancelled, not even a queued one: GitHub keeps only one pending run per group and would cancel the rest. |
| Timeout | `timeout-minutes: 15` on every job | The default is 360 minutes. A hung step would burn runner minutes for six hours. |
| No path filters | no `paths:` or `paths-ignore:` | A required check whose workflow is skipped stays pending and blocks the merge. |
| One job per check | each check its own job; jobs run in parallel | A failure then names the check that broke, and the slowest check sets the total time. |
| Runner | `ubuntu-latest` unless the user chose another OS (see "Questions") | Linux runners are the fastest to start and the cheapest. |
| Job names | each job a short readable `name:` | Users pick these names when they make checks required for merging. |

## Language setup and caching

Set up the language with its official setup action (`actions/setup-python`, `actions/setup-node`, `actions/setup-go`, `actions/setup-java`, and so on) at the version from the design table. A project managed with a tool that has its own setup action, such as uv (`astral-sh/setup-uv`) or pnpm (`pnpm/action-setup`), adds that action after the language setup and takes the cache from it.

Turn on the setup action's dependency cache only when the project has a lockfile or dependency file to key it on: `requirements*.txt`, `pyproject.toml` with dependencies, `poetry.lock`, `uv.lock`, `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `go.sum`, `Cargo.lock`. Without one the cache key never changes when dependencies do, so the cache is either stale or useless.

Example for a Python project with a `requirements.txt` that runs `pytest tests/`:

```yaml
      - uses: actions/setup-python@v7.1.0
        with:
          python-version: "3.12"
          cache: pip
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: pytest tests/
```

## Pinning actions

Reference every action by its latest **full version tag** (`@vX.Y.Z`), never a major tag (`@vX`) or a branch.

Find the latest tag without signing in:

```
git ls-remote --tags --refs https://github.com/<owner>/<repo>
```

Keep only tags of the form `vX.Y.Z` (drop pre-releases such as `-beta`), sort them by version and take the highest.

Why full tags: they are readable, Dependabot sends security alerts for actions referenced by version, and every upgrade arrives as a reviewable PR. A tag can still be moved by the action's author. Commit hashes protect against that and are the stronger choice. Tags are the default because readability and Dependabot alerts were judged worth more. The report states this trade-off so the user can choose hashes instead.
