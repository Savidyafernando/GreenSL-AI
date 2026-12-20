# PDF dependency investigation and replacement

## Scope and method

The initial investigation was read-only. It examined the GreenSL-AI working tree, Git-tracked source, requirements and lock files, tests, samples, configuration and documentation. No pyproject, Python setup file or Docker file was present. Frontend package files contain no PDF-engine requirement. The original team repository was not inspected or changed for this task.

All paths below are relative to the separate GreenSL-AI root. Original line numbers describe the code before replacement, at commit `968773c1ff87cca8077c879e774a038cbb84de21`, not the later edited files.

## Every executable use before replacement

| File | Original lines | Function | Import/symbol | Purpose and replacement |
|---|---|---|---|---|
| backend/green_assessment/services/document_extraction.py | 83, 85, 90, 92-93 | _extract_pdf_text | pymupdf as fitz; fitz.open; page.get_text("text") | Runtime digital page text, replaced by pypdf.PdfReader and page.extract_text() |
| Same file | 87, 97, 99 | _extract_pdf_text | Dependency error; pymupdf_direct / pymupdf_render_tesseract_ocr strings | Error/provenance strings, updated to identify the actual new engines |
| Same file | 102, 104, 110, 112-115 | _extract_scanned_pdf_text | pymupdf as fitz; fitz.open; fitz.Matrix(2,2); page.get_pixmap; pixmap.tobytes | Runtime page rasterization and Pillow image preparation for separate OCR, replaced by pypdfium2.PdfDocument and page.render(scale=2).to_pil() |
| Same file | 107 | _extract_scanned_pdf_text | Dependency error message | Updated renderer dependency message |
| backend/green_assessment/services/dataset_source_pipeline.py | 334, 336, 338-340 | _count_pdf_pages | pymupdf as fitz; fitz.open; pdf.page_count | Research/admin page counting, replaced by len(PdfReader(...).pages) |
| samples/generate_samples.py | 4 | Module scope | import pymupdf | Developer generator dependency, replaced by ReportLab and pypdfium2 imports |
| Same file | 72-75 | pdf | pymupdf.open; new_page; Rect; insert_textbox | New digital sample PDF/text creation, replaced by ReportLab canvas/text methods |
| Same file | 77 | pdf | get_pixmap; Matrix(2,2) | Render a controlled sample to an image, replaced by PDFium rendering |
| Same file | 78-85 | pdf | open; new_page; insert_image; rect; save; close | Create an image-only sample, replaced by ReportLab image embedding and explicit PDFium/Pillow cleanup |

The normal application reads uploaded PDFs; it does not modify them. Only the controlled sample generator creates new PDFs. The Rect above is a placement rectangle, not a text-search rectangle.

### Capabilities actually used

- Digital PDF text extraction: yes, runtime.
- Page rendering/scanned OCR preparation: yes, runtime and sample generation.
- Built-in MuPDF OCR: no. Existing local Tesseract is called separately.
- Annotation inspection/editing: no. Raster rendering may include visible annotation appearance; the replacement requests draw_annots=True.
- Search rectangles, coordinate/layout analysis, structured table extraction: no.
- PDF metadata extraction/modification in application processing: no. Read-only audit commands inspected sample metadata, but no application feature depends on that.
- PDF modification: only new controlled sample creation; no uploaded-document edits.
- Other: PDF page count for the research/admin pipeline.

## Non-executable references before replacement

| File | Original lines/reference | Classification |
|---|---|---|
| backend/requirements.txt | 6 | Declared PyMuPDF==1.28.2 |
| backend/requirements-lock.txt | 41 | Installed package lock |
| README.md | 34, 186 | Former stack and licensing discussion |
| docs/DEPENDENCY_INVENTORY.json | 20 | Former installed dependency/license declaration |
| docs/OWNERSHIP_AND_PUBLICATION.md | 16, 30 | Former licensing review item |
| docs/PUBLICATION_REVIEW.md | 43 | Historical initial-commit concern |
| docs/LOCAL_TEST_RESULTS.json | extraction_method entries | Ignored historical controlled-test output; not a runtime dependency |
| research/model_config/tokenizer.json | 27868: fitz | Ignored pretrained vocabulary token, not an import |
| backend/green_assessment/models/uda_distilbert/tokenizer.json | 27868: fitz | Same saved model vocabulary; not changed |
| .venv/Lib/site-packages | Installed distribution: 139 recorded files before removal | Ignored local installed library, not committed/vendored application code |

There were no direct PDF-engine imports in the existing tests or training scripts. Tests/workflows depended on the application extraction service indirectly. Private data, runtime outputs, installed packages and build caches were searched separately from owned source to avoid mistaking historical strings or vocabulary for executable imports. Git history is intentionally unchanged and still contains the former references.

## Replacement decision shown before editing

- pypdf handles digital extraction and page count. Its ordinary text extraction is sufficient for the APIs the code actually used. https://pypdf.readthedocs.io/en/stable/user/extract-text.html
- pypdfium2 handles raster rendering, not OCR. PDFium calls are serialized with a process-local lock because its upstream API warns against concurrent calls from different threads. Page, bitmap and image handles are explicitly closed. https://pypdfium2.readthedocs.io/en/stable/python_api.html
- Existing Pillow/pytesseract/Tesseract remain responsible for OCR. Their configuration and cleaning pipeline are unchanged.
- ReportLab's BSD-style core replaces the developer-only PDF creation capability. The generator uses built-in Helvetica, not optional packaged fonts. It is not required by normal backend processing.
- pdfminer.six and pdfplumber were considered. Both upstream projects publish MIT license text, but no current coordinate/table-layout feature required adding them. They were not installed. https://github.com/pdfminer/pdfminer.six/blob/master/LICENSE and https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt

No single library is treated as a replacement for every capability. Licenses and notice obligations are documented in THIRD_PARTY_NOTICES.md; this is a technical dependency choice, not legal clearance or a license applied to GreenSL-AI.

## Dependency map

```text
Uploaded PDF
  -> pypdf.PdfReader -> per-page digital text and existing page markers
  -> existing document-level low-text check
       -> enough text: use digital text
       -> otherwise: PDFium render at 2x -> Pillow image -> local Tesseract
  -> existing clean_extracted_text
  -> saved extracted text -> existing page-aware text chunking
  -> local DistilBERT V1 + deterministic topic rules
  -> evidence decisions and specialist review
  -> criterion-specific numeric extraction
  -> existing stored UDA scoring rules -> assessment/score/level
  -> existing deterministic gaps and recommendations
```

DOCX, spreadsheets and direct image uploads keep their existing extractors. The research/admin source pipeline reuses the PDF text service and uses pypdf for page count.

## Behavior changes and retained limitations

- New extraction-method values: pypdf_direct and pdfium_render_tesseract_ocr. Response fields, endpoint paths and frontend code are unchanged. Existing saved method strings remain honest historical provenance.
- Different PDF engines can produce different whitespace/reading order or raster pixels on other documents. Identical predictions for every possible PDF are not guaranteed.
- Existing 2x render resolution and numbered page markers are retained. Visible annotation appearance is rendered; no annotation editing/search feature was added.
- The existing whole-document low-text threshold is preserved, including its limitation for mixed digital/scanned PDFs. This task does not silently add a new per-page fallback policy.
- Invalid/unreadable PDFs return DocumentExtractionError; no password cracking or new password workflow is provided.
- Rendering is serialized per process for safety. This may limit concurrent scanned-document throughput.
- No existing upload, extracted text, evidence, review, score, model/tokenizer or recommendation is automatically rewritten. The checked-in controlled sample documents are left byte-for-byte unchanged; the revised generator is tested in temporary folders.

## Verification and publication boundary

The complete backend suite runs after uninstalling the former library. Focused tests are in tests/test_pdf_processing.py: digital extraction without OCR, multipage markers/count, image-only 2x rendering, rotation, real local OCR, concurrent calls/resource release, malformed PDFs, missing dependency errors, and all sample-generator outputs.

An ignored baseline under .runtime/pdf-migration captured all six original samples, their extracted inputs and actual V1 predictions, protected-code hashes, existing database row hashes and Git HEAD. Fresh extraction after replacement produced the same whitespace-normalized text, every checked numeric input, every top model label and the reported confidence on those six samples. Fifty protected backend/frontend files were unchanged. Existing database rows were unchanged at that comparison point.

Live workflow and browser results were checked on a fresh controlled project. Old projects were not rerun merely to exercise the new library. The API workflow checked real upload/OCR/analysis/scoring, confirmation/correction survival, idempotency and recommendation/score consistency.

### Completed results

| Check | Result |
|---|---|
| Complete existing backend suite plus new PDF tests | 38 passed; non-blocking existing deprecation warnings remain |
| Missing former-library check | pymupdf, fitz and mupdf module specs absent after uninstall |
| Requirements/lock | No former-library dependency; pypdf 7.4.2, pypdfium2 5.15.2, development ReportLab 4.5.1 |
| Package consistency / syntax | pip check and compileall passed |
| Six original controlled documents | Original PDF/DOCX bytes, normalized extracted text, tested inputs, V1 top labels and confidence unchanged |
| New controlled Project 3 | Six documents/chunks, eleven scored inputs, proposed 27 / 99 |
| Previous Project 2 | Remained 27 / 99; existing project, upload, chunk, evidence, summary, assessment and master rows unchanged |
| Extraction methods | Digital pypdf_direct; scanned pdfium_render_tesseract_ocr; DOCX python-docx |
| Specialist persistence | Confirmed value and temporary correction survived reruns; controlled value restored normally |
| Repeat/new document workflow | No duplicate chunks/evidence/summaries; new documents processed without rebuilding earlier documents |
| Recommendations | Current 27; low-cost potential 33; maximum-score potential 41; target-32 potential 32; same current score/level as score API |
| Frontend build | Passed, no frontend code changes |
| Stable-server browser checks | 24 route/viewport checks passed, no uncaught page errors or horizontal overflow; UI upload, automatic analysis/scoring, empty state and temporary-project deletion passed |
| Existing source protection | Fifty protected scoring, ML, review, API schema/route and frontend files unchanged |
| Git history and index | Initial HEAD unchanged; no staged changes, commit or push |

Initial browser attempts overlapped a production rebuild or server startup and failed readiness checks. After a separate frontend launch and explicit HTTP 200 readiness verification, the full browser suite passed. These were test orchestration failures, not hidden application fixes.

### Files changed

- backend/green_assessment/services/document_extraction.py
- backend/green_assessment/services/dataset_source_pipeline.py
- backend/requirements.txt, requirements-dev.txt and requirements-lock.txt
- samples/generate_samples.py and samples/README.md
- tests/test_pdf_processing.py (new)
- README.md, docs/DEPENDENCY_INVENTORY.json, docs/OWNERSHIP_AND_PUBLICATION.md and docs/PUBLICATION_REVIEW.md
- docs/PDF_DEPENDENCY_REPLACEMENT.md and docs/THIRD_PARTY_NOTICES.md (new)
- docs/third_party/pdf_dependencies/ (39 unchanged upstream notice texts, no binaries)

No frontend page, database architecture, extraction-value rule, UDA scoring rule/threshold, model file or recommendation logic was intentionally changed. Existing records were verified rather than rewritten.

No original team repository modification, model retraining, project-wide license, commit, staging or push is authorized by this task. The current uncommitted migration must be reviewed before a later commit/push. Existing history is not erased or amended, and replacing a dependency does not settle past licensing or other ownership/data permissions.

## Final reference search

A broader text search also included ignored local installed packages and runtime artifacts, excluding binary files, Git internals, JavaScript dependencies/build output and bytecode. It found 24 audit/historical documentation matches, two unchanged tokenizer vocabulary entries, six private baseline/runtime references and one installed-package metadata reference. The last is pypdfium2-5.15.2.dist-info/METADATA line 1024, an upstream documentation link mentioning MuPDF, not an import or dependency requirement.

An AST scan of all project Python source found zero pymupdf/fitz/mupdf imports. All three requirements files are clear of those package names, pip check passes, and the removed modules cannot be found in the standalone virtual environment. No remaining textual match was treated as a reason to edit trained tokenizer files or falsify historical extraction provenance. Git HEAD remains the same initial commit and the index has no staged changes.
