# myskills

Personal Agent Skills collection.

| Skill | What it does |
|-------|--------------|
| [`write-paper-notes`](#write-paper-notes) | Turn a PDF paper into structured study notes |
| [`evaluate-paper`](#evaluate-paper) | Appraise a PDF paper against your research question and say how to use it |
| [`create-ci-workflow`](#create-ci-workflow) | Create a GitHub Actions CI workflow that runs your project's own checks |
| [`code-design`](#code-design) | Design new code structure or review and refactor existing code across any language |
| [`evaluate-skill`](#evaluate-skill) | Evaluate a skill's with-skill vs without-skill performance across one or more models |

## Installation

Each skill installs on its own with the skills CLI:

```bash
npx skills add ian5030560/myskills --skill <name>
```

Each skill also needs the following on the machine where your AI runs it:

| Skill | Python packages | Network | Your AI must be able to |
|-------|-----------------|---------|-------------------------|
| `write-paper-notes` | `pip install PyMuPDF` | No | Run Python scripts and read images |
| `evaluate-paper` | None (Python 3 standard library) | Yes (OpenAlex, Crossref) | Run Python scripts and read PDFs |
| `create-ci-workflow` | None (needs `git`; `gh`, actionlint and zizmor optional) | Yes (github.com) | Run shell commands and write files |
| `code-design` | None | No | Read Markdown files |
| `evaluate-skill` | None (Python 3 standard library) | Optional (only when looking up unfamiliar CLI docs) | Run Python scripts and optionally invoke local CLIs or subagents |

## write-paper-notes

Turn a PDF academic paper into study notes with a fixed skeleton.

**How to use:** ask your AI to write notes for a paper and give it the PDF path. DOCX and other formats must be saved as PDF first. Notes are written in the language you use with the AI.

**How it works:**

1. **Extract** — `scripts/extract_text.py` writes the text in reading order (two-column aware, running headers and footers removed, split words rejoined; no OCR); `scripts/render_pages.py` renders every page as an image with a faint coordinate grid
2. **Write** — the AI reads the text and page images, crops figures with `scripts/crop_figure.py` (it draws a generous box; the script trims captions, body text and headers off the edges and re-renders the figure at 200 dpi), rebuilds tables as Markdown, and writes the notes
3. **Self-check** — the AI checks the notes against the style guide and fixes them until every rule passes
4. **Clean up** — the extracted text and page images are deleted

Every paper gets the same sections (Introduction, Related Work, Method, Results, Conclusion), and only content found in the paper is written.

**Output**, in `<output-dir>/<pdf-stem>/`:

```
notes.md
images/      # cropped figures linked from notes.md
```

## evaluate-paper

Appraise one PDF paper against your research question before you rely on it. The report gives a **usage label** (main report, background, comparison, or not for now) with reasons. It never gives a score or a grade.

**How to use:** give your AI the PDF path and your research question. If you give no question, the AI proposes one from the conversation and waits for you to confirm it. Suggested order: appraise first with `evaluate-paper`, then write notes with `write-paper-notes` for the papers worth keeping.

**How it works:**

1. **Article ID card** — bibliographic details, DOI, venue, article type, version read, review status
2. **First gate** — the AI reads only the title and abstract. A paper clearly unrelated to your question stops here with a short report: label "not for now" and where the paper differs from your question. Related, adjacent or unclear papers go on.
3. **External assessment** — a standard checklist chosen by study design (AMSTAR 2 or MMAT; none if no checklist fits), plus article and journal metrics from OpenAlex and Crossref and a retraction check
4. **Content judgement** — source and version, whether the content answers your question, whether the evidence supports the claims, measurement, and scope of inference
5. **Conclusion** — the usage label first, then what you still need to confirm yourself

Among the metrics, only a retraction can change the label; citation counts and journal numbers are side clues.

**Metrics:** OpenAlex and Crossref need no key. If you already have an MCP tool for JIF or CiteScore, the AI uses it; otherwise those numbers are marked "not obtained". The skill never asks for a key or an email address.

**Output:** the full report is written to a temporary folder. The conversation shows the conclusion, the number of items still to confirm and the article ID card (and says so if the retraction check is incomplete); ask if you want the full report there. The file is copied to `<output-dir>/<pdf-stem>/appraisal.md` only when you agree (or when you asked to save up front).

## create-ci-workflow

Set up CI for a repository: one GitHub Actions workflow that runs the tests, lint, type checks and build the project already has, and, if you want, a Dependabot config for the actions it uses.

**How to use:** open your project and ask your AI to set up CI.

**How it works:**

1. **Analyse** — finds each check command and the file that shows it. It stops if a workflow already checks pull requests, or if the project has no checks.
2. **Ask** — only what your files cannot settle, each question with a recommended answer
3. **Trial run** — runs the checks on your machine; it installs nothing without your yes
4. **Design table** — you approve it before any file is written
5. **Write** — least-privilege permissions, one job per check, actions pinned to full version tags (or commit hashes, if you prefer)
6. **Verify and lint** — rechecks the action versions, then runs actionlint and zizmor (installing or fetching them only with your yes; otherwise they are reported as not checked)
7. **Report** — what was and was not verified, and what you still have to do

It never commits or pushes, and it does not set up publishing or deployment. Whether a check actually passes on GitHub is only known after the first run there.

**Output:** `.github/workflows/ci.yml` and, if you agree, `.github/dependabot.yml`.

## code-design

Design new functions, classes, modules, interfaces, types, and domain boundaries, or review and refactor existing code structure across any programming language.

**How to use:** ask your AI to design a new module or API, or pass it existing code to review or refactor. Discussion and findings follow the language you use with the AI, while code identifiers match your codebase and align with your project's `GLOSSARY.md` when one exists.

**How it works:**

1. **Shared vocabulary and core principles** — frames every analysis around eight fixed terms (**Module**, **Interface**, **Depth**, **Leverage**, **Locality**, **Seam**, **Adapter**, **Deletion Test**), four core principles (hide one changing decision, pass the **Deletion Test**, co-locate what changes together, require two real **Adapters** for a **Seam**), and universal rules for naming, turning naming friction into responsibility splits, contract/rationale comments, and ADRs
2. **Two modes** — *Design New Code* identifies changing decisions and state-mutation needs, designs important interfaces at least twice under contrasting constraints (comparing **Depth**, **Locality**, and **Seam** placement), and self-checks contracts; *Review or Refactor Existing Code* prioritizes high-churn hotspots, scans for cross-module jump friction and **Deletion Test** failures, and pairs every finding with its location, trade-off reason, and concrete refactoring move
3. **On-demand topic references** — loads only the matching reference files (`references/functions-and-errors.md`, `references/modules-and-abstraction.md`, `references/types-and-domain.md`, `references/dependencies.md`), each serving simultaneously as design guidance and a review red-flag checklist

**Scope:** pure structural guidance with no scripts or external dependencies. Software testing strategies (TDD, mocks, test doubles) and language-specific syntax or formatter/linter rules are out of scope.

## evaluate-skill

Evaluate any AI agent skill's execution effectiveness by comparing **with-skill** vs **without-skill** runs across one or more models, using your current agent, local headless CLIs, or manual prompt packs.

**How to use:** ask your AI to evaluate a skill (for example, "evaluate `code-design` using `claude` on `sonnet` and `haiku`"). The AI detects available local CLIs and subagents, asks at most one short round only for missing details, drafts 3–5 cases if `benchmarks/<skill-name>/evals.json` does not exist yet, and waits for your approval on an **Execution Plan** (defaulting to a Case 1 **Smoke Run** option) before invoking any model.

**How it works:**

1. **Three-tier isolation** — prefers `strict-cli` (fresh temp workspace per run; discovers flags via local `<cli> --help`, then built-in references for `claude`/`codex`/`gemini`, then official docs, plus a `custom` template), falls back to `subagent` (with a project-context caveat), or exports a clean `manual` prompt pack (`scripts/run_eval.py`)
2. **Mechanical pre-checks** — `scripts/precheck.py` checks `expected_references`, `must_contain`, `must_not_contain`, `expected_files`, and an optional `check_script` hook, passing objective facts as hard constraints into grading prompts
3. **Score-free report & blind comparison** — `scripts/report.py` marks each expectation only `✔`, `✘`, or `部分` (no numeric total scores), runs 2× position-swap **Blind Comparison** when enabled or tied, warns at the top on **Same-Family Judge** runs, displays missing metrics as `未回傳／不支援`, and separates shared failures (likely unclear skill rules) from single-model gaps

**Scope:** execution effectiveness only. Trigger-rate optimization and security scanning are out of scope.

**Output:** `benchmarks/<skill-name>/runs/<YYYYMMDD-HHMM>/report.md` (with `response.md`, `meta.json`, and `precheck.json` per run). Never commits automatically.

## Development

```bash
pip install PyMuPDF Pillow PyYAML pytest pylint
```

Run both from the repo root.

Test:

```bash
pytest tests/
```

Lint (each folder separately):

```bash
for d in write-paper-notes/scripts evaluate-paper/scripts evaluate-skill/scripts benchmarks/olmocr benchmarks/compare-models; do pylint $d/*.py --rcfile=.pylintrc; done
```

Manual development tools (not skills, not run by pytest):

- [`benchmarks/olmocr/`](benchmarks/olmocr/README.md) — scores `write-paper-notes`' text extraction on part of olmOCR-Bench and compares it with a committed baseline
- [`benchmarks/compare-models/`](benchmarks/compare-models/rubric.md) — runs `evaluate-paper` on several Claude models through `claude -p` and compares the reports; `check.py` checks them mechanically and `rubric.md` is the manual rubric
- [`benchmarks/create-ci-workflow/`](benchmarks/create-ci-workflow/rubric.md) — the rubric and trial records for `create-ci-workflow`

Design notes: domain terms are listed in [`GLOSSARY-MAP.md`](GLOSSARY-MAP.md) and design decisions in [`docs/adr/`](docs/adr/).

## License

MIT, see [`LICENSE`](LICENSE). The exceptions are `evaluate-paper`'s AMSTAR 2 checklist, which is CC BY 4.0 (credit the source), and `create-ci-workflow`'s workflow skeleton, adapted from scientific-python/cookie under the BSD 3-Clause License (notice in the file); the MMAT file is our own paraphrase, and the tool itself belongs to its authors.
