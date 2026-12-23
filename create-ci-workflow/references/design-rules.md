# Design rules

Rules for turning what the analysis found into a CI workflow, with the reason for each. `SKILL.md` says when to apply them.

## Contents

- [Evidence](#evidence)
- [Fixed rules of the skeleton](#fixed-rules-of-the-skeleton)
- [Language setup and caching](#language-setup-and-caching)
- [Pinning actions](#pinning-actions)

## Evidence

Look for each check's command in this order and take the first source that states it. Record the file and the line or section as its **evidence**:

1. Existing CI config: workflows under `.github/workflows/`, or another CI system's config (`.gitlab-ci.yml`, `.circleci/`, `azure-pipelines.yml`).
2. Task runners: `tox.ini`, `noxfile.py`, `Makefile`, `package.json` `scripts`, `justfile`, `Taskfile.yml`, `pyproject.toml` script tables.
3. Docs written for agents or developers: `CLAUDE.md`, `AGENTS.md`, `README`, `CONTRIBUTING`.
4. Tool config files: for example `[tool.pytest.ini_options]` or `pytest.ini`, `.pylintrc`, `ruff.toml`, `.eslintrc*`, `tsconfig.json`, `mypy.ini`.

When two sources at the same level give different commands for the same check, prefer the one split into separate commands (one per folder or sub-project), since each becomes its own job and a failure names its folder. List the other source and its command under "Left out" in the design table.

Leave out commands that are not checks even when they are documented: install or release targets, single-test examples, and tools the docs call manual or that need downloads, credentials or a specific local setup. List each under "Left out" with the reason.

When only a tool config file shows a check, write the tool's usual invocation (for example `pytest` for a pytest config) and mark it as an **inferred command** everywhere it appears: in the design table and in the report. A tool the project never mentions gets no job.

Install steps follow the same rule. Use the install command the evidence gives; when several sources give one, take the one that installs every tool the checks run. If nothing installs a tool that a check runs, add the install as an inferred command. A single install command shared by all checks is used in every job.

When several commands are listed for one kind of check (for example one test command per sub-folder), each is its own check and gets its own job.

Read the language version from the project's own declaration: `requires-python` or `python_requires`, `.python-version`, `.nvmrc`, `.node-version`, `engines` in `package.json`, `go.mod`, `rust-toolchain.toml`. With none, use one version, the newest stable release, written out as major and minor (for example `"3.14"`, not `"3.x"`), and say in the design table that it is a default. Find the newest stable release from the versions the setup action can install: for Python and Node, `git ls-remote --tags --refs` on `actions/python-versions` or `actions/node-versions`, skipping tags that contain `alpha`, `beta` or `rc`.

Find the default branch with `git symbolic-ref --short refs/remotes/origin/HEAD` (strip the `origin/` prefix) or `gh repo view --json defaultBranchRef`. With neither available, use the current branch name of the main checkout and mark it as a guess in the design table.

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
| Runner | `ubuntu-latest` unless the project shows it needs another OS | Linux runners are the fastest to start and the cheapest. |
| Job names | each job a short readable `name:` | Users pick these names when they make checks required for merging. |

## Language setup and caching

Set up the language with its official setup action (`actions/setup-python`, `actions/setup-node`, `actions/setup-go`, `actions/setup-java`, and so on) at the version from the design table.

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
