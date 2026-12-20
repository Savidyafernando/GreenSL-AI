# GreenSL-AI local separation report

## Location and boundaries

New application: the separate local `GreenSL-AI` folder. Personal machine paths are omitted from this publication copy.

The existing GreenConstructAI team repository was read only. No team files, databases, environment files, Git state or team services were changed. The new project has its own application entry point, dependencies, local database, model copy and empty Git history. Original research scripts/results were recovered from the accessible `green-building-system` folder, not assumed to exist inside the team integration.

Before/after SHA-256 checks of 55 relevant original team source/model files found zero changes. No command wrote to the team repository.

## Folder structure

```text
GreenSL-AI/
  frontend/                  independent Next.js app and assessment routes
    src/app/green-assessment/
    src/lib/green-assessment/
    src/components/          new independent header and footer
  backend/
    main.py                  FastAPI entry point, CORS, health, startup seeding
    green_assessment/        recovered assessment package
      routers/ services/ seed/
      models/uda_distilbert/ local V1 model, ignored
      green_assessment.db    new local database, ignored
      uploads/ extracted_text/ local runtime data, ignored
  research/
    training/                recovered V1 and V2 scripts; not run
    dataset_preparation/     recovered preparation tools; not run
    results/v1/ results/v2/  saved aggregate evaluations and confusion matrices
    model_config/            non-weight metadata, publication review pending
    private/                 local datasets/predictions, ignored
  samples/                   newly authored DEMO / TEST generator and documents
  tests/                     unit and opt-in live/browser checks
  docs/                      setup, provenance, limits and publication review
  .venv/ .runtime/           local dependencies/logs/screenshots, ignored
```

## Features separated

Project management, upload categories, digital extraction, OCR, DOCX, text preparation, local V1 inference, topic rules, evidence review, numeric input extraction, deterministic UDA scoring, manual assessment, score summary, pre-assessment bands, gap analysis, three recommendation modes, and the research/admin dataset page are present. Current project data persists locally. No complete versioned audit history or final assessment-report PDF generator was found or invented.

Unrelated Plan Analyzer, Materials Recommendation, Fire Safety, 3D visualization, MongoDB and shared platform routing were not copied. The standalone app needs neither original repository at runtime.

## Necessary adaptations and local fixes

- Created independent backend/main.py and frontend shell; retained working /green-assessment workflow paths.
- Selected local ports 3100/8100, project-relative storage and optional environment overrides.
- Installed a fresh virtual environment and independent frontend dependencies; no original environment was copied.
- Copied V1 weights only for local operation; excluded weights and private research text from Git.
- Replaced the missing-weight dummy OTHER prediction with a clear missing-model error. No model download or architecture change was introduced.
- Updated only the new frontend's Next.js from 16.2.4 to 16.5.3 after npm audit found advisories. The final audit reported zero known vulnerabilities at test time; this is not a guarantee of future security.
- Fixed two extraction bugs only in the new copy: bare `disposed` no longer creates wastewater evidence from solid construction waste, and `fixtures and accessories` preserves efficiency context. Existing UDA threshold tables and score evaluator were not changed.
- Added small mobile wrapping/grid corrections. Browser checks found and then cleared overflow on analysis, assessment and recommendation pages.
- Clarified two inherited score-page claims as pre-assessment wording rather than certification.

## Recorded verification

- Independent frontend production build succeeded.
- Backend compilation succeeded; pip check reported no broken requirements.
- 28 pytest cases passed, including the recovered twelve extraction cases, level boundaries, real conflict separation, manual criteria, missing-model error, empty project, manual assessment and deletion cleanup. Test database and file storage are isolated.
- 24 browser route/viewport checks passed: twelve routes at 1440 px and 390 px, with no uncaught page errors or horizontal page overflow.
- Browser project creation, clean no-document validation, upload, automatic analysis/scoring navigation and confirmed project deletion succeeded.
- New controlled demo Project 2: six documents, six chunks, one candidate, five evidence-review items and zero OTHER results. The model actually loaded from the new folder on CPU; CUDA was unavailable in this fresh installed build.
- Direct PDF, python-docx and rendered-page Tesseract OCR methods all succeeded; page references were retained where supported.
- Eleven expected numeric inputs were verified against sample content; proposed marks were compared against the existing deterministic evaluator.
- EE3 confirmation and a temporary corrected value survived repeated full preparation. The demo value was restored to 45 via the normal review endpoint; evidence_confirmed provenance was verified in the new database.
- Repeat runs created no extra chunks, evidence or scoring summaries. Adding another document processed only that document where applicable.
- Score Summary and all recommendation modes agreed on current score/level. Repeated recommendation GETs did not change assessments.
- Accuracy-only evaluation of the local copied V1 model: 292 test samples, 232 correct, 79.45%. The original private test CSV was used locally. No training or dataset regeneration occurred.

These are controlled functionality checks and an accuracy recheck, not new validation of the official guideline or proof of real-client compliance. Deprecation warnings from existing Pydantic class config and datetime APIs remain non-blocking.

## Controlled demo results

| Criterion | Detected input | Proposed marks |
|---|---:|---:|
| EE3 | 45% electricity demand | 2 / 8 |
| EE4 | 108 kWh/m2/year | 5 / 5 |
| EE6 | power factor 0.99 | 2 / 2 |
| EQ1 | 900 ppm with CO2 monitoring | 2 / 2 |
| MR2 | 5% material cost | 2 / 2 |
| MR4 | 30% regional material cost | 3 / 3 |
| MR7 | 55% construction waste recycling/salvage | 2 / 2 |
| SM10 | 6% carpool/vanpool parking | 2 / 2 |
| WE1 | 12% rainwater contribution | 2 / 2 |
| WE2 | 50% recycled wastewater reuse | 3 / 4 |
| WE4 | 65% efficient fixtures | 2 / 2 |

Current proposed total: **27 / 99**, Below Certification Threshold. This is the actual computed result, not a target manufactured for the demo. Low-cost potential: 33 / 99 (+6); maximum-score potential: 41 / 99 (+14), Certified pre-assessment level; target 32: potential pathway 32 / 99 (+5). All potential scores remain conditional, not guaranteed.

## GitHub readiness and pending decisions

A new local Git repository is initialized. No team Git history was copied. No remote repository was created and nothing was pushed. The candidate files include application source, tests, controlled samples, dependency manifests, docs and aggregate research evidence. Exact candidate paths are in UPLOAD_MANIFEST.txt when generated. Runtime data, local weights and text datasets/predictions are excluded.

At separation time, GitHub CLI was not found on PATH. During the later publication review, the existing Git Credential Manager credentials authenticated as Savidyafernando, and the GitHub API verified Savidyafernando/GreenSL-AI as private. The local origin is https://github.com/Savidyafernando/GreenSL-AI.git. Nothing has been pushed. University/team ownership, UDA content permissions and applicable dependency licenses still require approval. No open-source license has been chosen.

Initial commit preparation does not mean publication clearance. During the later review, the owner confirmed permission for the source, shared styling and UDA-derived content. Model weights/metadata, private data, dependencies requiring separate license review, and any remote push remain outside that permission. The local app remains a research prototype; authentication, security hardening and the limitations listed separately are not solved merely by separating it. See PUBLICATION_REVIEW.md for the final initial-commit review.

## Run again

From GreenSL-AI, terminal one:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8100
```

Terminal two:

```powershell
cd frontend
npm run dev
```

Frontend: http://127.0.0.1:3100. Backend docs: http://127.0.0.1:8100/docs. If already running, open these URLs without starting duplicate services. Current background logs are in the ignored .runtime folder. No VS Code terminal-control integration was used.
