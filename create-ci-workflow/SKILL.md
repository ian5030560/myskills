---
name: create-ci-workflow
description: "Create a GitHub Actions CI workflow that runs a project's own checks (tests, lint, type checks, build): analyse the repo for each command and its evidence, ask only what the files cannot settle, try the commands locally, show a design table for approval, then write a least-privilege workflow with pinned action versions and, if wanted, a Dependabot config for the actions, and check the written files with actionlint and zizmor. Use when a repo needs CI set up. Not for publishing, deployment, or editing or reviewing an existing workflow."
license: "MIT, except assets/ci-skeleton.yml (BSD-3-Clause, see that file)"
compatibility: "Needs git and network access to github.com (git ls-remote, no sign-in). The GitHub CLI (gh) helps find the default branch but is optional. actionlint and zizmor are used if installed, or run temporarily with the user's consent (for example with uvx)."
metadata:
  version: "0.8.0"
---

Create one CI workflow file, normally `.github/workflows/ci.yml`, that runs the checks the project already has, and, when the user agrees, `.github/dependabot.yml` so that the pinned actions get update pull requests. A **check** is a command that answers pass or fail for the code: tests, lint, type checks, build. Publishing and deployment are out of scope; if the user asks for them, note the request in the report and write nothing for it.

Reply in the language the user is talking to you in. Run the steps in order. `references/design-rules.md` holds the rules and the reasons behind them; read it before step 1.

## Steps

### 1. Analyse

First read every workflow under `.github/workflows/` and decide whether any of them already checks pull requests, as "When to stop" in `references/design-rules.md` describes. If one does, stop here.

Then find every check and its **evidence** (the file and line or section that shows how to run it), following the evidence order in `references/design-rules.md`. Also record:

- each check's install step, from the same evidence order;
- in a monorepo, each sub-project with its folder and its own checks (see "Monorepos" in `references/design-rules.md`);
- which checks need another check's output (see "Job order" in `references/design-rules.md`);
- the language and its declared version;
- the default branch;
- whether a lockfile or dependency file exists to key a cache on;
- whether each check's tools and the project's dependencies are already installed here (see "Trial run" in `references/design-rules.md`);
- whether actionlint and zizmor are installed here (see "Linting the written files" in `references/design-rules.md`);
- whether `.github/workflows/actions.lock` exists (see "Pinning actions" in `references/design-rules.md`);
- whether a Dependabot or Renovate config exists (see "Dependabot" in `references/design-rules.md`);
- the kinds of check the project does not have (see "Missing checks" in `references/design-rules.md`).

A command with no evidence is left out. A command taken only from a tool's config file is an **inferred command** and stays marked as one in every later step.

If no check is left with a command and evidence, stop here (see "When to stop").

Done when every check the project's files mention has a command and evidence, or is noted as left out with the reason.

### 2. Ask

Ask what the analysis could not settle, following "Questions" in `references/design-rules.md`. If the environment is not ready for step 3, ask in the same message whether you may install what is missing (see "Installing for the trial run"); likewise, if actionlint or zizmor is missing, ask how to run it (see "Running actionlint and zizmor"). If there is nothing to ask, go straight to step 3.

Done when the user has answered.

### 3. Trial run

Run each check's command here, as "Trial run" in `references/design-rules.md` describes, with the answers from step 2 applied. Install nothing the user has not agreed to; a check whose tools are missing is "not run", with the reason. Never hide a failure.

Done when every check is marked passed, failed (with its output) or not run (with the reason).

### 4. Show the design table

Before writing any file, show the user this table and wait for their approval:

| Item | Content |
|:---|:---|
| File | `.github/workflows/ci.yml`, or the name chosen because that file exists (see "When to stop") |
| Dependabot | create `.github/dependabot.yml`, add the GitHub Actions entry to the existing file (named), or none (and why: declined, Renovate, already covered) |
| Triggers | `pull_request`; `push` to `<default branch>` |
| Checks | one row per check (per sub-project in a monorepo): job id, folder, command, evidence, inferred or not |
| Job order | "all in parallel", or each `needs:` with the output it waits for |
| Run size | number of job runs per push, and the warning from "Run size" in `references/design-rules.md` when it applies |
| Install | per check: install command and evidence, inferred or not |
| Runner and version | runner and language version, each with where it came from (a file, the user's answer, or the recommended default); the matrix on the test jobs and its number of runs per test job, if any |
| Services and secrets | per check: each service container or secret it uses, or "none" |
| Cache | on (keyed on which file) or off (and why) |
| Permissions | none at top level; `contents: read` per job |
| Pinning | full version tags (`@vX.Y.Z`), with each action's tag, and that the user may switch to commit hashes; with `actions.lock`, that it will cover them once rerun |
| Trial run | per check: passed, failed or not run, with the local version and OS |
| Left out | each documented command not used, with the reason |

Look up each action's latest full version tag before showing the table (see "Pinning actions" in `references/design-rules.md`). If the user switches to commit hashes, look up each hash and show it in the updated table.

If a check failed, show its output above the table and say that approving the table means writing the workflow anyway (the other choices are in "No hiding" under "Trial run"). If the user asks for changes, update the table and show it again. Done when the user approves the table; until then, no file is written.

### 5. Write the workflow

Copy `assets/ci-skeleton.yml` to the file named in the design table, without its license header block and without the comments that describe what to fill in. Then:

- fill in the default branch;
- repeat the job block once per check in the design table, in the table's order, each with a short readable `name:` (for example `Test api`);
- add the language setup and install steps from the table, and the cache only if the table turns it on;
- add the sub-project folders (`working-directory` or a workspace flag), `needs:` and the artifact steps from the table, as "Monorepos" and "Job order" in `references/design-rules.md` describe;
- add the matrix, service containers and secrets from the table, as "Questions" in `references/design-rules.md` describes;
- write each `uses:` as the table pins it: `@vX.Y.Z`, or `@<commit hash> # vX.Y.Z`.

Keep every fixed rule of the skeleton (see "Fixed rules of the skeleton" in `references/design-rules.md`). Add a YAML comment above each inferred command saying it is inferred and from which file.

If the design table says so, write `assets/dependabot.yml` to `.github/dependabot.yml` without its header block, or add its `github-actions` entry under `updates:` of the existing `dependabot.yml` or `dependabot.yaml` in place, leaving every other line as it is (see "Dependabot" in `references/design-rules.md`).

Done when every row of the design table has its job, every inferred command has its comment, and the Dependabot row is carried out.

### 6. Verify and lint the written files

1. For every `uses:` line in the written files, run `git ls-remote` on the action's repo again (see "Pinning actions") and confirm the tag (in the ref, or in the comment after a hash) exists and is still the highest full version tag, and that a commit hash is that tag's commit. Fix any that is not.
2. Run actionlint and zizmor on the files "Linting the written files" in `references/design-rules.md` names, the way the user agreed in step 2. Fix every finding in the lines you wrote except the expected ones, and run them again; add no config file or ignore comment for either tool.

Done when every `uses:` line has been checked, and each tool has passed, has only the expected findings, has findings left that the rules say to report as they stand, or is marked not checked with the reason.

### 7. Report

Report in the conversation (no report file):

- **Files written:** the path of each file.
- **Checks:** each job with its command and evidence. List inferred commands separately.
- **Verified:** which action tags (and commit hashes against their version comments) were checked against `git ls-remote`.
- **Lint:** actionlint's and zizmor's results, each with its version, or "not checked" and why; what was fixed after their findings; findings left as they stand, with the reason; and zizmor's expected findings labelled as known (see "Linting the written files").
- **Trial run:** each check's result from step 3: passed, failed (with the key lines of its output) or not run (with the reason), the local version and OS it ran on, and any file the trial run left in the project.
- **Not verified:** the checks not run in step 3; a local pass on another language version or OS than the workflow's; and the workflow itself, which has not run on GitHub yet, so runner-specific failures can only show up there.
- **Pinning:** the form written, the tag-versus-hash trade-off from "Pinning actions" in `references/design-rules.md`, and that the user can ask to switch to the other form. With `actions.lock`, add that the lockfile does not cover the new workflow until `gh actions-lock` is rerun.
- **For you to do:** with `actions.lock`, rerun `gh actions-lock` and commit the lockfile with the workflow (see "Pinning actions"); commit and push the file yourself; add each repository secret the workflow reads, by name; then, in the repository's GitHub settings, make the CI jobs required status checks for merging, since a workflow alone does not block a failing PR; with a matrix, each combination is its own check, so name them all.
- **Missing checks:** the kinds of check found missing in step 1 (for example no linter), as information only: the skill adds no tool to the project.
- **Dependabot:** what was done with `dependabot.yml`: created, entry added (to which file), or nothing and why (declined, Renovate, already covered). If the user declined it, say that the pinned actions will not update themselves: new versions, including security fixes, come only when someone edits the pins by hand. If Renovate is used, say that no Dependabot config was written so the two bots do not open duplicate pull requests.
- **Existing workflows:** if the repo had workflows (none of them checking pull requests), say that they were left unchanged.

Done when the report covers every item above. Stop there: committing and pushing are the user's.
