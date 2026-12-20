# Initial publication review

## Repository and account

All review and Git operations were performed in the new GreenSL-AI repository, never in the original team repository. The initial index contained 106 files. The local branch is main. No team Git history is included.

Existing Git Credential Manager authentication was checked against GitHub's authenticated-user API and returned Savidyafernando. GitHub's repository API confirmed Savidyafernando/GreenSL-AI is private and the account has push access. The exact configured origin is:

https://github.com/Savidyafernando/GreenSL-AI.git

The repository-local author email uses the account's verified GitHub noreply format rather than a personal email. No credential or token was printed, stored in project files, or placed in the remote URL. GitHub CLI was not required for this check.

## Included and excluded files

The exact local initial-commit paths are listed in UPLOAD_MANIFEST.txt. The intended commit includes application source, setup files, tests, newly authored controlled sample documents, documentation, training/preparation source and aggregate research metrics/confusion matrices.

Excluded and left intact locally:

- Trained model weights, runtime tokenizer/config and label mappings.
- The five files under research/model_config, pending metadata/upstream rights review.
- Private training/test CSVs, annotation audits and text-containing prediction CSVs.
- Project databases, uploaded/extracted documents, logs, local test reports and screenshots.
- Environment files other than placeholder-only .env.example files.
- Dependency folders, virtual environments and build caches.
- The unused legacy prototypeData.js helper containing illustrative confidence values and older criterion codes. A source search found no runtime imports; those numbers are not experimental results.

No files were deleted from the original repositories. Publication exclusions remove files from the new Git index only, not from the local running application.

## Security and privacy review

The staged contents were checked for common API/token formats, private keys, password-bearing URLs, password/key assignments, personal machine paths, email addresses, large files and private-data paths. Pattern scanning is not a guarantee against every possible secret, so the explicit file list and content review remain important.

The initial scan found personal Windows paths in SOURCE_MAP.md, SEPARATION_REPORT.md and the two training-result JSON files. The publication copies were sanitized. Original evaluation logs were preserved under ignored research/private/publication_originals, and the numeric metrics were checked to be unchanged.

The six included PDF/DOCX files are the newly generated DEMO / TEST pack, not uploaded client documents. Their metadata was checked for unexpected personal authorship. The scanned sample remains image-only; its DEMO / TEST label was verified with local OCR. .env.example files contain only local URLs and empty optional path values, not secrets.

## Contribution and permissions

The README states the individual contribution as assistive criterion classification combined with deterministic extraction, scoring, review and recommendations. It does not claim to invent DistilBERT or to issue official certification. Reused team styling and recovery from the GreenConstructAI integration are acknowledged; unrelated team modules were not included.

The owner explicitly confirmed permission for the source, shared styling and UDA-derived content during this review. This is a recorded owner statement, not an independent legal audit. It does not approve publishing datasets, weights or metadata, and it does not approve a push.

No application open-source license has been applied. This initial-commit review originally identified PyMuPDF's AGPL/commercial terms as unresolved. In the later working-copy migration, that runtime dependency was replaced with pypdf and pypdfium2/PDFium, and sample generation moved to ReportLab. See PDF_DEPENDENCY_REPLACEMENT.md and THIRD_PARTY_NOTICES.md. This records a technical change, not a legal compliance finding or rewriting of the initial commit. Upstream DistilBERT declares Apache 2.0 at https://huggingface.co/distilbert/distilbert-base-uncased/blob/main/LICENSE; this does not independently clear fine-tuned training-data rights. No dependency binaries are included; scoped PDF-dependency license notices are retained in docs/third_party/.

## README completeness

The reviewed README includes the project overview, implemented features, technology stack, architecture, DistilBERT data/methodology and limitations, deterministic scoring, historical model evaluation, installation, both startup commands, model setup, application use, tests and acknowledgements. Public holdout weakness is reported separately from overall accuracy.

A new user must obtain an authorized complete fine-tuned V1 bundle before inference: weights, tokenizer, config and matching label maps. The base pretrained model alone is not equivalent. There is no verified public model download. Private training datasets are not needed for ordinary inference; an authorized test CSV is required only for optional evaluation.

## Commit and push boundary

Requested local commit message:

Initial release: GreenSL-AI standalone green building pre-assessment system

The upload manifest is a file list, not an instruction to upload. Remote creation, visibility changes, force-push and pushing were not authorized during this review. A separate explicit confirmation is required before any push. Keep the repository private and do not push while any relevant ownership, dependency-license or data-publication permission remains unresolved. No project functionality, model training or assessment rules were changed in this publication-preparation task.
