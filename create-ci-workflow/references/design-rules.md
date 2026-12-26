# Design rules

Rules for turning what the analysis found into a CI workflow, with the reason for each. `SKILL.md` says when to apply them.

## Contents

- [When to stop](#when-to-stop)
- [Evidence](#evidence)
- [Missing checks](#missing-checks)
- [Questions](#questions)
- [Dependabot](#dependabot)
- [Trial run](#trial-run)
- [Fixed rules of the skeleton](#fixed-rules-of-the-skeleton)
- [Language setup and caching](#language-setup-and-caching)
- [Monorepos](#monorepos)
- [Job order](#job-order)
- [Run size](#run-size)
- [Pinning actions](#pinning-actions)
- [Linting the written files](#linting-the-written-files)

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

When several commands are listed for one kind of check (for example one test command per sub-folder), each is its own check and gets its own job. One documented command that chains several tools (`"test": "xo && ava && tsd"`) stays one job: splitting it would write commands the project does not document. Commands that differ only by language version (for example tox environments `py3.12`, `py3.13`) are one check run on several versions: they are a question about versions, and the chosen version goes into the command (for example `tox run -e py${{ matrix.python }}`).

Read the language version from the project's own files. A file that names exactly one version settles it: `.python-version`, `.nvmrc`, `.node-version`, `.tool-versions`, the `go` line of `go.mod`, `rust-toolchain.toml`. A range that contains that version changes nothing; a list of versions, or a range that leaves it out, makes it a question, with the single version as the recommended answer. Files that give a range or a list only hint at it: `requires-python` or `python_requires`, `engines` in `package.json`, version classifiers, a `tox.ini` or `noxfile.py` version list. A range, a list, or no version at all is a question about versions (see "Questions"); its recommended answer is one version, the newest stable release that every hint allows (inside the range and, when a list is given too, not above its highest entry), or the newest stable release when nothing is declared, written to the precision the language usually pins (major and minor for Python, for example `"3.14"`; major alone for Node, for example `"24"`; never `"3.x"`). Find the newest stable release from the versions the setup action can install: for Python and Node, `git ls-remote --tags --refs` on `actions/python-versions` or `actions/node-versions`, skipping tags that contain `alpha`, `beta` or `rc`.

Find the default branch with `git symbolic-ref --short refs/remotes/origin/HEAD` (strip the `origin/` prefix) or `gh repo view --json defaultBranchRef`. With neither available, use the current branch name of the main checkout and mark it as a guess in the design table. An answer that is clearly not a default branch (a feature branch, because `origin` is a local clone or worktree whose checked-out branch is reported) counts as unavailable: prefer `main` or `master` if `origin` has that branch, and mark it as a guess too.

## Missing checks

Compare the checks found with these kinds: tests, lint, type checks, build. A kind is missing when the project's files give no command for it. Count only the kinds that fit the project: type checks for languages that have them (Python with type hints, TypeScript), build for projects that have a build step (a compiled language, a package built before publishing, a bundled front end); a plain script repo or a static site with no build step has no build to miss.

Missing checks change nothing in the workflow: the jobs come only from the checks found, and the skill adds no tool, config file or command for a missing kind. A tool that has a config file but no documented command is not missing: it is an inferred command (see "Evidence"). List the missing kinds in the report as information only.

## Questions

Ask only what the project's files cannot settle, in one message, before the design table. Ask each kind below at most once, and never more than five questions in all. When a kind has several items, such as conflicts for two checks, put them in the one question, each with its own recommended answer.

**Conflicting evidence.** Two sources give different commands for the same check (see "Evidence"), for example the README says `pytest` and the Makefile's `test` target runs `pytest tests/unit`. A difference that does not change what is checked is not a conflict: `python -m pytest` and `pytest`, or `make test` whose target runs the documented command. One combined command against the same commands split per folder is a conflict, since it changes the jobs; recommend the split one. In a monorepo, a root command that only runs each sub-project's own script is not a conflict: it is split as "Monorepos" describes. Show both commands with their evidence. Recommend the source the evidence order puts first.

**Versions and operating systems.** Ask when the language version is not settled by a single-version file (see "Evidence"), or when the files hint at an operating system other than Linux: a statement that the project supports Windows or macOS, OS-specific code paths or dependencies, a tool config listing platforms. An `Operating System :: OS Independent` classifier, or a note about a developer's own machine, is not such a hint. Show what the files say. Recommend one version on `ubuntu-latest`, or the one other OS the project needs if it does not run on Linux at all. Several versions or systems apply to the test jobs only, so say what that costs (number of runs per test job); lint, type checks, docs and build run once, on the newest chosen version and the first chosen system, unless the user asks for them too. When the version is settled and nothing hints at another OS, do not ask.

**External services and secrets.** Ask when a check's evidence shows it needs something the runner does not have: a database or other service (a `docker-compose.yml` used by the tests, a service URL in the test config, a README step that starts one), or a credential (an environment variable such as an API key that the tests read, an `.env.example` the tests need). Name the check and what it needs, with the evidence. Recommend:

- for a service that runs in a container (PostgreSQL, Redis, and so on): a service container in that job (`services:` with the image and test-only settings written in the workflow);
- for a credential: leaving the check out and listing it under "Left out". Pull requests from forks get no secrets, so a check that needs one fails on every outside contribution. The other answer is to read it from a repository secret (`${{ secrets.<NAME> }}`), which the user then has to add.

**Installing for the trial run.** Ask when the environment is not ready for "Trial run": name what is missing and the exact commands that would install it, and where they write (a virtual environment outside the repo for Python, so the user's own packages are left alone; `node_modules/` for Node, and a lockfile too if `npm install` would create one). Recommend yes when everything installs into the project folder or a throwaway environment; otherwise recommend no. This one question needs an explicit yes: an unanswered question or a bare "OK" means no install.

**Running actionlint and zizmor.** Ask when either tool is not installed here (see "Linting the written files"): whether to install it, to run it temporarily, or to skip it. Name the exact commands. Recommend running it temporarily, since that leaves nothing installed but a download cache. Like installing, this needs an explicit answer: an unanswered question or a bare "OK" means skip. When both are installed, do not ask.

**Dependabot.** Ask whether to add Dependabot for the actions, as "Dependabot" below describes: whether to create `.github/dependabot.yml`, or, when that file exists without a GitHub Actions entry, whether to add only that entry. Recommend yes: Dependabot then opens a pull request for each new release of the actions; without it the pins stay where they were written, security fixes included.

**What not to ask.** Anything the files or these rules settle: which checks exist and their commands when the sources agree, the install command (whether to run it here is a question, see above), the default branch, the cache, the triggers, permissions, timeouts, pinning, the file name. The design table shows all of these, and the user can change them there.

**How to ask.** Number the questions. Under each, give the recommended answer and one line on why. End by saying that a question left unanswered takes its recommended answer, and that replying "OK" takes all of them, except installing and running the two workflow linters, which need an explicit answer. When the reply leaves either of those at no, say so before going on, and that the user can still say yes. When there is nothing to ask, say nothing about questions and go on to the trial run.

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

## Trial run

Running each check before writing the workflow finds the obvious failures on this machine instead of in the first CI run.

**Ready or not.** The environment is ready for a check when the tools its command runs are installed here and the project's dependencies are in place (for example `node_modules/` exists for a Node project, or the packages the install step names can be imported). Check with a cheap probe (`<tool> --version`, `python -c "import <package>"`), not by installing. When something is missing, ask before installing it (see "Installing for the trial run" under "Questions"). If the user does not say yes, mark each check that needs it "not run: <what is missing>" and go on.

**Running.** Run the command exactly as the workflow will, from the folder the job uses, with the same environment variables. Use a POSIX shell such as bash when the machine has one, since the runner does; with none, note the shell used as a difference from the runner. Run checks in the order of "Job order", so a check that needs another's output runs after it. Give each command the job's timeout; a command stopped by it is a failure, and say so. Run only the checks, which only read the code; never a command that rewrites files (a formatter without its check flag, a linter's fix mode), the left-out commands, release steps, or anything that needs a secret or a service the machine lacks (mark those "not run" with the reason).

**Results.** A check passes when its command exits with 0. Anything else is a failure: keep the exit code and the lines of output that show why. A failure that clearly comes from this machine rather than the code (a Windows-only path problem, a missing system library, another language version than the workflow's) is still reported as a failure, with that note. Record the language version and OS each check ran on, since they may differ from the workflow's. Compare `git status` before and after: list in the report every file the trial run created or changed that git does not ignore, and leave it for the user; delete nothing.

**No hiding.** Never make a failing check pass: not in the trial, and not in the workflow. No `|| true`, `; exit 0`, `continue-on-error: true`, `set +e`, skipped or deselected tests, or loosened lint settings. The user decides, after seeing the output, whether to fix the code first, drop the check, or write the workflow anyway.

## Fixed rules of the skeleton

Every generated workflow keeps all of these. The skeleton encodes all but the last, which is a ban to keep while filling it in.

| Rule | In the workflow | Why |
|:---|:---|:---|
| Triggers | `pull_request`, and `push` to the default branch only | Checks both PRs and the main line. A push to a feature branch with an open PR would otherwise run twice. |
| No high-privilege triggers | never `pull_request_target`, `workflow_run`, `issue_comment` | They run with write tokens and secrets on code from outside the repo. A checks-only workflow never needs them. |
| Permissions | top-level `permissions: {}`; each job `contents: read` | A compromised step can then read the repo and nothing else. Leaving `permissions` out gives the repo's default token, which may allow writes. |
| Token | checkout with `persist-credentials: false` | Otherwise the token stays in `.git/config` for every later step to read. |
| Concurrency | group `${{ github.workflow }}-${{ github.event.pull_request.number \|\| github.run_id }}`, `cancel-in-progress: true` | A new push to a PR makes the old run useless, so it is cancelled. Pushes to the default branch each get their own group (the run id), so none is cancelled, not even a queued one: GitHub keeps only one pending run per group and would cancel the rest. |
| Timeout | `timeout-minutes: 15` on every job | The default is 360 minutes. A hung step would burn runner minutes for six hours. |
| No path filters | no `paths:` or `paths-ignore:` | A required check whose workflow is skipped stays pending and blocks the merge. |
| One job per check | each check its own job; jobs run in parallel, except as "Job order" allows | A failure then names the check that broke, and the slowest check sets the total time. |
| Runner | `ubuntu-latest` unless the user chose another OS (see "Questions") | Linux runners are the fastest to start and the cheapest. |
| Job names | each job a short readable `name:` | Users pick these names when they make checks required for merging. |
| No hidden failures | no `\|\| true`, `continue-on-error`, or anything else that turns a failure into a pass (see "Trial run") | A check that cannot fail checks nothing. |

## Language setup and caching

Set up the language with its official setup action (`actions/setup-python`, `actions/setup-node`, `actions/setup-go`, `actions/setup-java`, and so on) at the version from the design table. A project managed with a tool that has its own setup action adds it: uv (`astral-sh/setup-uv`) after the language setup, with the cache from `setup-uv`; pnpm (`pnpm/action-setup`) before `actions/setup-node`, so that `setup-node` can cache with `cache: pnpm`; `pnpm/action-setup` takes the pnpm version from `packageManager` in `package.json`, or else needs `version:`.

Turn on the setup action's dependency cache only when the project has a lockfile or dependency file to key it on: `requirements*.txt`, `pyproject.toml` with dependencies, `poetry.lock`, `uv.lock`, `package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml`, `yarn.lock`, `go.sum`, `Cargo.lock`. Without one the cache key never changes when dependencies do, so the cache is either stale or useless. For Node only a lockfile counts: `actions/setup-node` keys its cache on the lockfile, and its docs say to turn caching off without one. It also turns npm caching on by itself when `package.json` names npm in `packageManager`; with no lockfile, set `package-manager-cache: false` on it. When the lockfile is not at the repo root, point the cache at it (`cache-dependency-path:` for `setup-node` and `setup-python`; `cache-dependency-glob:` for `setup-uv`). Say in the design table which file keys the cache, or why there is none.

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

Example for a Node project with a `package-lock.json` whose `package.json` has `"test": "vitest run"`:

```yaml
      - uses: actions/setup-node@<tag>
        with:
          node-version: "24"
          cache: npm
      - name: Install dependencies
        run: npm ci
      - name: Test
        run: npm test
```

`npm ci` installs exactly what the lockfile says and fails if it disagrees with `package.json`; use it over `npm install` when a `package-lock.json` exists, unless the evidence says otherwise. A project that turns lockfiles off on purpose (`package-lock=false` in `.npmrc`) gets `npm install` and no cache. Likewise, with `pnpm-lock.yaml` use `pnpm install --frozen-lockfile`, and with `yarn.lock` use `yarn install --frozen-lockfile` for Yarn 1 or `yarn install --immutable` for Yarn 2 and later (`packageManager` in `package.json`, or a `.yarnrc.yml`, shows the version).

## Monorepos

A repo is a monorepo when it holds several sub-projects, each with its own manifest and checks: npm, pnpm or yarn workspaces (`workspaces` in `package.json`, `pnpm-workspace.yaml`), a Cargo or uv workspace, `go.work`, or several folders with their own `package.json`, `pyproject.toml` or `Makefile`. Folders of examples, docs or test fixtures are not sub-projects, even with a manifest of their own.

- Write one CI workflow. Each check of each sub-project is its own job, with the sub-project in its id and name (for example `test-api`, `Test api`). Every job runs on every push and pull request; there are no path filters (see "Fixed rules of the skeleton").
- Take each sub-project's commands from its own files first (its `package.json` scripts, its `Makefile`), then from the root. A root command that runs every sub-project at once (`npm test --workspaces`, `turbo run test`, `nx run-many`) is split into one job per sub-project when the sub-projects state their own commands; otherwise it is one job, and say so in the design table.
- A sub-project's command runs in its folder: set `defaults: run: working-directory: <folder>` on the job, or use the workspace flag the evidence shows (`npm test --workspace=<name>`, `pnpm --filter <name> test`, `turbo run test --filter=<name>`). Such a command is built from the sub-project's script and the flag the root uses elsewhere; give both as its evidence. It is not an inferred command. Install the way the evidence says: once at the root for a workspace, in the folder for an independent sub-project.
- A sub-project with no command for a kind of check gets no job for it; list it under missing checks with the sub-project's name.

## Job order

Jobs run in parallel. Add `needs:` only when a check uses a file another job produces, for example end-to-end tests that run against the build output, or a type check that needs generated code. Order alone ("lint before tests") is no reason: it makes the run longer and hides the later check's result when the earlier one fails.

When one job needs another's output, pass it as an artifact: the producing job uploads it with `actions/upload-artifact`, and the waiting job has `needs: <job id>` and downloads it with `actions/download-artifact`, both pinned like the other actions (see "Pinning actions"). If the output is cheap to make, build it inside the waiting job instead and keep the jobs parallel; say which in the design table. When the producing job fails, the waiting job is skipped, not failed, so both must be required checks.

Example: the docs say `npm run build`, then `npm run test:e2e` against `dist/`:

```yaml
  build:
    # ... runs-on, permissions, timeout
    steps:
      # ... checkout, setup, install
      - run: npm run build
      - uses: actions/upload-artifact@<tag>
        with:
          name: dist
          path: dist/
  e2e:
    needs: build
    # ... runs-on, permissions, timeout
    steps:
      # ... checkout, setup, install
      - uses: actions/download-artifact@<tag>
        with:
          name: dist
          path: dist/
      - run: npm run test:e2e
```

## Run size

Count the job runs per push: jobs, times matrix combinations. Above 20, warn in the design table: a free GitHub account runs at most 20 Linux jobs at a time (5 on macOS), shared by all its workflows, so the rest wait in a queue and the run takes longer. Offer to narrow it (some sub-projects, some checks, fewer matrix combinations), and let the user decide; keep everything unless they narrow it. A monorepo and a matrix are the usual causes.

## Pinning actions

Pin every action to its latest **full version tag** (`@vX.Y.Z`), or, when the user chooses, to that tag's commit hash; never to a major tag (`@vX`) or a branch.

Find the latest tag without signing in:

```
git ls-remote --tags --refs https://github.com/<owner>/<repo>
```

Keep only tags of the form `vX.Y.Z` (drop pre-releases such as `-beta`), sort them by version and take the highest.

**Tags against commit hashes.**

| | Full version tag | Commit hash with version comment |
|:---|:---|:---|
| Readability | the version is the reference | a 40-character hash, the version only in a comment |
| Vulnerability alerts | Dependabot alerts cover it | none: alerts cover only actions referenced by version |
| Being re-pointed | the action's author, or whoever takes over the repo, can move the tag to other code | the hash always names the same code |
| Upgrades | a reviewable Dependabot PR | the same; Dependabot also updates a comment on the same line |

Tags are the default because readability and Dependabot alerts were judged worth more. Hashes are the stronger protection. The report states this trade-off, and the user can switch in the design table or ask afterwards. A switch asked for after the files are written changes only the `uses:` lines the skill wrote, then repeats the version check and lint of the written files.

**Commit hashes.** Write `uses: <owner>/<repo>@<40-character hash> # vX.Y.Z`, with the comment on the same line. Get the hash from the tag:

```
git ls-remote --tags https://github.com/<owner>/<repo> 'refs/tags/vX.Y.Z' 'refs/tags/vX.Y.Z^{}'
```

(no `--refs`, which hides the second line). An annotated tag prints two lines: take the `^{}` one, the commit; the other is the tag object and does not work. A lightweight tag prints one line: take it. After writing, run this again for every `uses:` and compare, hash and comment. Do not rely on zizmor for this: its offline run does not flag a wrong version comment.

**An existing `actions.lock`.** `.github/workflows/actions.lock` is GitHub's workflow dependency lockfile, generated by the `gh actions-lock` extension; it records the commit behind each `uses:`. When the repo has one, keep using it: write tags as usual (hashes only if the user asks), and tell the user in "For you to do" to run `gh actions-lock` (install: `gh extension install github/gh-actions-lock`), then commit the lockfile together with the new workflow, since a new workflow is not locked until then. Never edit the lockfile by hand and never run `gh actions-lock` yourself: it signs in to GitHub with the user's account and rewrites files they did not ask about. In a repo without one, neither create `actions.lock` nor recommend it.

## Linting the written files

After writing, check the written files with two tools: actionlint for syntax, expressions and runner labels, on the workflow file only (it does not read Dependabot configs); zizmor for security problems, on the workflow file and any Dependabot config written or changed.

**Finding and running them.** Probe with `actionlint -version` and `zizmor --version`. A tool that is missing can be run temporarily, without installing it:

```
uvx --from actionlint-py actionlint <files>
uvx zizmor --offline <files>
```

`uvx` (from uv) downloads the tool into its cache and runs it. Without uv, Docker works too, from the repo root. In bash on Linux or macOS:

```
docker run --rm -v "$PWD:/repo" -w /repo rhysd/actionlint:latest <files>
docker run --rm -v "$PWD:/repo" -w /repo ghcr.io/zizmorcore/zizmor:latest --offline <files>
```

On Windows the mount needs a Windows path. In Git Bash, turn off its path conversion and use `pwd -W`: `MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W):/repo" -w /repo <image> <args>`. Otherwise Git Bash rewrites `/repo` into a Windows path and Docker refuses it, or `$PWD` mounts an empty folder. In PowerShell, use `-v "${PWD}:/repo"`.

 Use whichever the user agreed to in the questions. If they declined, or nothing can run the tool, mark it "not checked: <why>" and go on; a missing tool never stops the skill. Run zizmor with `--offline`: its online audits need a GitHub token and look beyond the written files.

**Reading the results.** actionlint exits with 0 when it finds nothing and 1 when it finds problems. It also checks `run:` scripts with shellcheck when shellcheck is installed; say whether it was. zizmor exits with 0 when it finds nothing and with 11 to 14 when it has findings (11 for the lowest severity, 14 for high), so a non-zero exit alone is not an error: read the findings. Tool errors are exit codes 2 and 3 from actionlint, and 1 to 3 from zizmor; report them as "not checked" with the message.

**The expected finding.** zizmor's default policy wants every action pinned to a commit hash, so each `uses:` with a version tag gives an `unpinned-uses` finding (severity high). When the user kept tags, that is the trade-off "Pinning actions" chose: label these findings "known: version tags by design", point to the Pinning item of the report for the trade-off, and fix nothing for them. With an existing `actions.lock`, label them "known: locked once you rerun `gh actions-lock`" instead. With commit hashes there is no expected finding: an `unpinned-uses` finding is a real one.

**Other findings.** Every other finding in the lines the skill wrote is a real problem: fix it there and run both tools again, until only the expected findings remain. Report each fix. Findings in lines the skill did not write (the user's own entries in an existing `dependabot.yml`) are reported, not fixed. If a fix would change what the user approved in the design table (a trigger, a check, a permission), show the finding and the change and ask before making it; if the user declines, leave the finding and report it as it stands. If a finding cannot be fixed after three rounds, stop fixing and report it as it stands.

**Nothing added to the project.** Never add `.github/actionlint.yaml`, a `zizmor.yml`, an `# zizmor: ignore[...]` comment, or any other setting that silences a finding: a loosened rule left in the project would hide later problems from the user. The tools' results go only in the report.

