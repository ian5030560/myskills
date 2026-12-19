# myskills

Personal Agent Skills collection.

| Skill | What it does |
|-------|--------------|
| [`pdf`](#pdf) | Extract, manipulate and secure PDFs |
| [`write-paper-notes`](#write-paper-notes) | Turn a PDF paper into structured study notes |
| [`evaluate-paper`](#evaluate-paper) | Appraise a PDF paper against your research question and say how to use it |

## Installation

Each skill installs on its own with the skills CLI:

```bash
npx skills add ian5030560/myskills --skill <name>
```

Each skill also needs the following on the machine where your AI runs it:

| Skill | Python packages | Other software | Network | Your AI must be able to |
|-------|-----------------|----------------|---------|-------------------------|
| `pdf` | `pip install PyMuPDF` | Tesseract, only for OCR (per-OS install commands are in [`pdf/SKILL.md`](pdf/SKILL.md)) | No | Run Python scripts |
| `write-paper-notes` | `pip install PyMuPDF` | — | No | Run Python scripts and read images |
| `evaluate-paper` | None (Python 3 standard library) | — | Yes (OpenAlex, Crossref) | Run Python scripts and read PDFs |

## pdf

Five Python scripts powered by PyMuPDF:

| Tool | Purpose |
|------|---------|
| `pdf_text_extractor.py` | Plain text extraction (no OCR) |
| `pdf_images_extractor.py` | Image extraction with optional Tesseract OCR |
| `pdf_table_extractor.py` | Table detection and Markdown conversion |
| `pdf_manager.py` | Merge, split, rotate pages, manage metadata |
| `pdf_security.py` | AES-256 encrypt/decrypt PDFs |

**How to use:** ask your AI for the task (for example "extract the tables from this PDF" or "merge these two PDFs") and give it the file paths.

**Output:** files in the output folder you name, or the current folder.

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
3. **External assessment** — a standard checklist chosen by study design (CASP, AMSTAR 2 or MMAT; none if no checklist fits), plus article and journal metrics from OpenAlex and Crossref and a retraction check
4. **Content judgement** — source and version, whether the content answers your question, whether the evidence supports the claims, measurement, and scope of inference
5. **Conclusion** — the usage label first, then what you still need to confirm yourself

Among the metrics, only a retraction can change the label; citation counts and journal numbers are side clues.

**Metrics:** OpenAlex and Crossref need no key. If you already have an MCP tool for JIF or CiteScore, the AI uses it; otherwise those numbers are marked "not obtained". The skill never asks for a key or an email address.

**Output:** the report is written to a temporary folder and shown in the conversation. It is copied to `<output-dir>/<pdf-stem>/appraisal.md` only when you agree (or when you asked to save up front).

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
for d in pdf/scripts write-paper-notes/scripts evaluate-paper/scripts benchmarks/olmocr benchmarks/compare-models; do pylint $d/*.py --rcfile=.pylintrc; done
```

Manual development tools (not skills, not run by pytest):

- [`benchmarks/olmocr/`](benchmarks/olmocr/README.md) — scores `write-paper-notes`' text extraction on part of olmOCR-Bench and compares it with a committed baseline
- [`benchmarks/compare-models/`](benchmarks/compare-models/rubric.md) — runs `evaluate-paper` on several Claude models through `claude -p` and compares the reports; `check.py` checks them mechanically and `rubric.md` is the manual rubric

Design notes: domain terms are in [`GLOSSARY.md`](GLOSSARY.md) and design decisions in [`docs/adr/`](docs/adr/).
