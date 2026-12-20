# GreenSL-AI

**AI-Assisted Green Building Certification Pre-Assessment System for Sri Lanka**

GreenSL-AI helps a project team review building documents against the UDA Blue Green Sri Lanka guidelines at the design stage. It identifies possible evidence, proposes supported scoring inputs, applies stored deterministic rules, and shows improvement opportunities.

**This is a preliminary assessment and is not an official UDA certification.** The name GreenSL-AI is this software's name. It does not mean the application uses a separate GREENSL rating framework. The running framework identifier remains `UDA_BLUE_GREEN`.

## Research problem and objectives

Building reports contain useful information across many pages and document types. Early review can be slow, and a number or topic mention alone does not establish compliance. This research prototype helps users find evidence, check proposed inputs and understand gaps before qualified assessment.

The objectives are to keep evidence traceable to its document and page, separate AI classification from score calculation, preserve specialist decisions, and present practical design or documentation improvements without claiming guaranteed certification.

## Features actually implemented

- Create, list, view and delete projects in a separate local SQLite database.
- Upload PDFs, DOCX and supported tabular documents with document categories.
- Automatically extract text, use local OCR for low-text PDFs, prepare text sections, classify evidence, and evaluate supported scoring inputs through one workflow.
- Use a locally saved DistilBERT V1 classifier and deterministic topic rules as separate signals.
- Show candidate evidence, specialist-review items, OTHER results, and source document/page references.
- Extract criterion-specific numeric inputs and detect supported absence/conflict cases.
- Apply stored deterministic UDA rules for 14 supported criteria; keep other criteria manual/review.
- Confirm/correct scoring values, correct evidence labels, exclude evidence, and enter manual assessments.
- Show category scores, current proposed total, pre-assessment level and marks to the next level.
- Generate deterministic low-cost, maximum-score and target-score opportunities.
- Retain projects and assessment history in the local database. There is no full versioned change-history system.
- Preserve the separate Dataset Annotation research/admin page and CSV exports. Project users do not label training data during the normal assessment workflow.

**Not found in the copied application:** a completed assessment PDF/report-generation feature. Existing exports are dataset/annotation CSV exports, not official assessment reports. Drawing interpretation, user authentication, cloud multi-user access and an official certification workflow are not implemented here.

## Technology stack

Frontend: Next.js 16.5.3, React 19.2.4 and authored CSS. Backend: Python 3.12, FastAPI, SQLAlchemy and SQLite. Documents: pypdf for PDF text/page counts, pypdfium2/PDFium for OCR rendering, python-docx, openpyxl, pandas, Pillow and local Tesseract via pytesseract. ReportLab is a development dependency for controlled sample generation. AI: PyTorch and Hugging Face Transformers, using local saved V1 files. Tests: pytest, HTTPX and Playwright.

No Plan Analyzer, Materials Recommendation, Fire Safety, Node backend, MongoDB, Gemini API or external recommendation API is required.

## Architecture

```text
Browser :3100
   -> Next.js assessment pages
   -> FastAPI :8100 /api/green-assessment
       -> local uploads -> PDF/DOCX text or OCR -> text sections
       -> DistilBERT V1 + topic rules -> evidence and specialist review
       -> criterion-specific numeric extraction
       -> stored UDA scoring rules -> proposed/manual assessments
       -> total/category scores + research pre-assessment bands
       -> deterministic gaps and recommendations
       -> separate SQLite database and local evidence files
```

The independent entry point is `backend/main.py`. The assessment package stays named `green_assessment` to preserve working imports. Existing route paths under `/green-assessment` are retained so internal workflow links do not need a risky rewrite. `/` opens the independent GreenSL-AI dashboard.

## AI model and research methodology

The deployed model is **DistilBERT V1**, fine-tuned from `distilbert-base-uncased` for 45 labels: 44 UDA criteria plus OTHER. It classifies text; it does not generate advice or calculate UDA marks. Inference uses the saved tokenizer, up to 256 tokens, batches of 16, softmax and saved label mappings. It uses CUDA when available and otherwise CPU. Confidence is not calibrated certainty.

V1 used 1,800 balanced examples (40 per label): 1,261 train, 247 validation and 292 test. Of the full dataset, 262 examples were public-document text and 1,538 were synthetic/guideline-derived. Not all public labels were independently specialist-verified. Saved settings: four epochs, batch size eight, learning rate 2e-5, weight decay 0.01, seed 20260820 and CPU training with fp16 disabled.

| Saved experiment | Accuracy | Macro F1 |
|---|---:|---:|
| V1 full test, 292 examples | 0.7945205479 | 0.8096198246 |
| V1 public holdout, 62 examples | 0.3064516129 | 0.2574094987 |
| V1 synthetic subset, 230 examples | 0.9260869565 | 0.8932012432 |
| V2 on the same V1 public holdout | 0.2419354839 | 0.1878454878 |

The saved deterministic topic-rule baseline public accuracy was 0.4677419355. V2 did not improve the fixed real/public benchmark and is **not deployed**. V2 training source is retained only as an experiment. These are historical experiment results, not newly measured standalone performance or controlled-demo accuracy. Original JSON reports and confusion matrices are in `research/results/`.

Training source was recovered from the original standalone project, not invented or extracted from the weights. It is in `research/training/`; paths/imports were adapted for this project. Training output goes to ignored research folders, not the deployed V1 folder. No training is run by application startup. Dataset preparation scripts are research tools, never part of normal user processing. The original research database and source-document corpus were not copied.

## Deterministic assessment methodology

The authoritative copied configuration is `backend/green_assessment/seed/uda_seed.py`. The rule evaluator is `services/uda_scoring.py`. Value extraction is in `services/uda_evidence_value_extraction.py`, and provenance/review orchestration is in `services/uda_evidence_scoring.py`.

The current seed contains **44 criteria, seven categories and 99 configured maximum marks**. These totals are not rescaled to 100. Supported machine criteria are EE3, EE4, EE6, EQ1, SM2, SM10, MR1, MR2, MR3, MR4, MR7, WE1, WE2 and WE4. Other criteria remain manual/review. The backend research pre-assessment bands are below 40, Certified from 40, Silver from 50, Gold from 60 and Platinum from 70. These labels do not issue certification.

A clear extracted input can produce a **proposed** deterministic score even if the AI classification needs review. A topic mention alone does not earn marks. Conflicting values are compared within the same metric. Specialist confirmation/correction and manual scores take precedence over weaker proposals under the existing implementation. Its current edge cases and incomplete protections are listed in `docs/LIMITATIONS.md`.

Low-cost mode uses qualitative cost levels and next-band gains. Maximum-score mode prioritizes available additional marks. Target mode uses a greedy potential pathway, not a guarantee or globally optimal design. Detailed recommendation knowledge covers the existing twelve criteria; newer automatic EE6 and EQ1 use generic guidance where detailed knowledge is absent.

## Installation

Use Python 3.12 and Node.js 20.9 or later. Start in the GreenSL-AI folder. The instructions below use Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
cd frontend
npm ci
cd ..
```

The base requirements install the platform's available torch build. A CUDA-specific build is optional and should be selected using the official PyTorch installation instructions for your machine; no platform-specific pip command is hidden in requirements.txt. Local Tesseract must be installed separately for image-only PDFs. On Windows the existing conventional Tesseract installation location is detected, or set `TESSERACT_CMD` / put it on PATH. No OCR API key is needed.

PDF extraction and rendering use separate libraries. Text ordering/spacing and OCR pixels can differ between PDF engines; the page markers, current document-level OCR fallback and existing downstream rules are preserved. Extraction methods now report `pypdf_direct` or `pdfium_render_tesseract_ocr`. Existing extracted documents are not automatically rewritten. See `docs/PDF_DEPENDENCY_REPLACEMENT.md` for the migration audit and tests.

`backend/requirements-lock.txt` records the exact packages installed during the Windows/Python 3.12 check. It includes development tools. The ordinary requirements files are the clearer starting point for a different platform.

`.env.example` files contain placeholders only. Defaults work on local ports 3100/8100, so real environment files are not required. If needed, create a local ignored frontend `.env.local` using the example and restart/rebuild Next.js. For backend settings, set environment variables or create a local `.env` and pass `--env-file backend/.env` when starting Uvicorn.

### Local trained model

The default expected location is:

```text
backend/green_assessment/models/uda_distilbert/
    config.json
    id2label.json
    label2id.json
    tokenizer.json
    tokenizer_config.json
    model.safetensors
```

This machine has a local copied V1 model. The whole runtime model folder is ignored by Git. A clone will need an authorized model transfer or a future documented download source. No public download URL or publication permission has been verified. The backend will not silently download or invent model predictions when weights are missing. Non-ML pages can load, but analysis returns a clear error. See `docs/MODEL_AND_DATA.md` before publishing weights or data.

The separate `research/model_config/` folder is also excluded pending rights review. A new user must obtain the complete matching fine-tuned V1 bundle (weights, tokenizer, config and label mappings); downloading only the base DistilBERT model will not reproduce this classifier. Private training datasets and text-containing predictions are excluded. They are not needed for ordinary inference. An authorized original test CSV is needed only for optional accuracy evaluation. Published aggregate evaluation metrics are unchanged; personal machine paths in the copied JSON logs are sanitized.

## Run the backend

From the GreenSL-AI root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8100
```

API docs: http://127.0.0.1:8100/docs. Health: http://127.0.0.1:8100/health.

## Run the frontend

In another terminal:

```powershell
cd frontend
npm run dev
```

Open **http://127.0.0.1:3100**. Production check: `npm run build`, then `npm start` instead of `npm run dev`. Do not run both on the same port.

## Use the application

1. Create a project.
2. Upload relevant building reports under Documents.
3. Click **View UDA Document Analysis**. Extraction/OCR, text sections, evidence analysis and proposed scoring run automatically.
4. Review detected evidence and proposed values. Confirm/correct only after checking source documents. Review ambiguous and manual items separately.
5. Open Score Summary to see the current proposed score and pre-assessment level.
6. Compare Low-Cost, Maximum Score and Target Score opportunities. Potential improvements are not guaranteed certification.

To create controlled examples locally: `python samples/generate_samples.py`. The sample files are labelled DEMO / TEST, contain no client data, and are not model-training data.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q backend research tests samples
```

With the local backend running, generate samples and run the explicit integration test:

```powershell
.\.venv\Scripts\python.exe samples/generate_samples.py
$env:PYTHONPATH = 'backend'
.\.venv\Scripts\python.exe tests/smoke_standalone.py
```

The integration test creates a new DEMO / TEST project only in the new database. It tests digital PDF, DOCX, scanned OCR, analysis, scoring, rerun persistence, a corrected value, new-document processing and recommendation consistency. It compares marks against the actual existing rule evaluator, not invented demo scores. Its detailed local report is ignored by Git. Unit tests use an isolated temporary database.

Optional accuracy evaluation, with authorized local test data:

```powershell
$env:PYTHONPATH = 'backend'
.\.venv\Scripts\python.exe -m green_assessment.evaluate_accuracy
```

This reports only accuracy and does not train. Do not run either training script just to start or demonstrate the application.

## Limitations and future work

Public-language classification is weak compared with the synthetic test subset. Many criteria require specialist judgement. OCR, single-value extraction, negation and conflict heuristics are imperfect. Review provenance is not a complete audit/versioning system. This local research prototype is not hardened for public internet deployment. Future work should prioritize more independently reviewed real text, stronger value/contradiction validation, complete stale-evidence handling, access control and qualified assessment validation, rather than merely raising the score.

## Research contribution and acknowledgements

The individual component combines assistive local text classification, deterministic evidence interpretation, traceable scoring and specialist review for Sri Lankan design-stage pre-assessment. It is not a claim to invent Transformers or to replace professional assessment.

The Green Assessment source was separated from the GreenConstructAI team repository, with research scripts/results recovered from the earlier standalone project. Shared/team styling is acknowledged as reused work, not claimed as the individual's sole original contribution. During initial-commit preparation, the owner explicitly confirmed permission for the source, shared styling and UDA-derived content. This statement is not an independent legal finding or approval to upload private artifacts. The new header/footer replace shared platform components; unrelated team modules and team Git history were not copied. **No open-source license has been selected or granted.** Dependency terms still need review before distribution. See `docs/OWNERSHIP_AND_PUBLICATION.md` and `docs/SOURCE_MAP.md`.

References: UDA Blue Green Sri Lanka Green Building Guidelines (source of the seeded prototype rule text; confirm permission before redistribution); [DistilBERT research paper](https://arxiv.org/abs/1910.01108); Hugging Face Transformers, PyTorch, FastAPI, SQLAlchemy, Next.js, pypdf, pypdfium2/PDFium, ReportLab and Tesseract and their respective upstream licenses. Dependency notices and binary-distribution conditions are documented in `docs/THIRD_PARTY_NOTICES.md`. This is not legal advice or verification of ownership/publication permissions.

## GitHub status

The personal repository is **Savidyafernando/GreenSL-AI** and was verified as **private** during the local publication review. Its origin URL is `https://github.com/Savidyafernando/GreenSL-AI.git`. Model weights, model metadata, text datasets, prediction CSVs, databases, uploads, environments and caches are excluded. Remote configuration is not upload permission. Nothing will be pushed until the user confirms the exact file list and unresolved ownership/licensing concerns are cleared. No open-source license has been applied.
