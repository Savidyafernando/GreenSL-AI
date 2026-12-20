# Source map and separation decisions

Only source and explicitly identified research artifacts were read from the existing projects. No source project was moved or modified. The new project does not use either original folder at runtime.

## Latest integrated implementation

Verified source repository: the local `R26-IT-091-latest` team project. Personal machine paths are omitted from this publication copy.

| Original location | New location | Decision |
|---|---|---|
| backend/green_assessment/*.py, routers, services, seed | backend/green_assessment/ | Copied latest working module, no team FastAPI app |
| frontend/src/app/green-assessment/ | frontend/src/app/green-assessment/ | Preserved workflow pages and authored module CSS |
| frontend/src/lib/green-assessment/ | same relative path | API fallback changed to independent port 8100 |
| backend/green_assessment/models/uda_distilbert/ | same relative path, Git-ignored | V1 weights/tokenizer/config copied for local use only |
| Shared Header, Footer, ModuleHeroBanner | not copied | Replaced with independent GreenSL-AI shell and dashboard |
| Shared globals.css, global layout, team package files | not copied | Module CSS plus new small standalone CSS and minimal package manifest |
| backend/app.py | not copied | New backend/main.py mounts only assessment routers |
| Existing database, uploads, extracted text | not copied | New application creates a new empty seeded database |
| Other modules, .git/history, venv, node_modules, .next | not copied | Fresh environment, dependencies and repository |

Changes inside the new copy: standalone entry point, default ports, environment-overridable local database/model paths, Tesseract override, missing-model error instead of a fake prediction, portable evaluation/research paths, and independent branding. Live tests also exposed two inherited extraction issues: a bare `disposed` match could confuse solid construction waste with wastewater, and noun coordination in `fixtures and accessories` could remove the efficiency context. These two cases were fixed only in the new extractor, with regression tests. No scoring-band or recommendation-ranking code was changed. Hash comparisons check the unchanged score and recommendation authority files.

## Original research implementation

Verified original standalone folder: the local `green-building-system` research project.

| Verified original file/folder | New location |
|---|---|
| backend/app/ml/train_distilbert.py | research/training/train_distilbert.py |
| backend/app/ml/train_distilbert_v2.py | research/training/train_distilbert_v2.py |
| backend/app/scripts/* dataset preparation scripts | research/dataset_preparation/ |
| backend/app/services/uda_v2_dataset_expansion.py | research/dataset_preparation/uda_v2_dataset_expansion.py |
| backend/app/tests/test_uda_evidence_value_extraction.py | tests/test_uda_evidence_value_extraction.py |
| backend/ml_outputs/uda_training_results.json | research/results/v1/uda_training_results.json |
| backend/ml_outputs/uda_confusion_matrix.csv | research/results/v1/uda_confusion_matrix.csv |
| backend/ml_outputs/v2/*.json and confusion matrix | research/results/v2/ |
| backend/dataset_exports/*.csv and stats JSON | research/private/datasets/, Git-ignored |
| backend/ml_outputs/*predictions.csv and v2 predictions | research/private/predictions/, Git-ignored |

Training and preparation code has only import/output-path adaptations. This recovery does not rerun training, regenerate a dataset, or imply that every historical experiment is fully reproducible without its original source corpus/database. Evaluation metrics are unchanged. Personal Windows paths are sanitized in the publication JSON copies; unmodified reports remain in ignored research/private/publication_originals. Historical paths are not runtime dependencies.

The original preparation services that are already in the latest module are reused there. The V2 expansion helper is separately retained under research. Research preparation can read a deliberately populated local annotation database; that database was not copied. Dataset balancing/preparation is an explicit research task, never an application-startup operation.

A direct read-only comparison found 30 matching Python file locations between the original app package and the integrated module. Twenty-three were identical after package-import normalization. The differing files were database.py, routers/framework_data.py, routers/projects.py, seed/uda_seed.py, services/dataset_source_pipeline.py, services/document_extraction.py and services/uda_model_inference.py. The new application uses the integrated versions as its baseline, not a blind copy of the older app entry point. The comparison is saved in IMPLEMENTATION_COMPARISON.json.

## Current code walkthrough

- Entry/API composition: backend/main.py and backend/green_assessment/api.py.
- Automatic workflow: routers/projects.py, prepare_project_uda_analysis().
- Local classifier: services/uda_model_inference.py, _load_model(), predict_uda_criteria().
- Topic rules: services/uda_label_suggestions.py, suggest_uda_label_for_text().
- Evidence decisions/review: services/uda_project_analysis.py.
- Numeric extraction: services/uda_evidence_value_extraction.py, extract_scoring_value().
- Scoring input/review/provenance: services/uda_evidence_scoring.py.
- Score authority: services/uda_scoring.py, evaluate_uda_criterion(); seed/uda_seed.py.
- Totals/assessment routes: routers/uda_assessments.py.
- Research level mapping: services/uda_preassessment_levels.py.
- Gap/recommendations: services/uda_recommendations.py, build_uda_recommendations().
- Frontend requests: frontend/src/lib/green-assessment/api.js.
- Original experiment methodology: research/training/ and research/results/.
