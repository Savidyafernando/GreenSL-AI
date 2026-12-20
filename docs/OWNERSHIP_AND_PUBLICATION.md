# Ownership and publication review - required before GitHub upload

No open-source license has been applied. Possession of a local file does not prove the right to publish or relicense it. Source recovery and local testing are not permission to redistribute.

## Permission recorded for this initial commit

During the publication review, the project owner explicitly confirmed permission for the recovered source, shared styling and UDA-derived content. This confirmation permits their inclusion in the local initial commit. It is a user-provided permission statement, not independent legal verification or an approval to push. No permission is inferred for private datasets, prediction text, model weights or model metadata, which remain excluded.

## Review required

1. Confirm university/IP rules for your research and any supervisor approval.
2. Confirm ownership of the individual Green Assessment source. The copied frontend module CSS may contain team/shared styling contributions. Do not present those contributions as solely your research work. The team Header/Footer/banner and unrelated module code were not copied.
3. Confirm permission to redistribute seeded UDA guideline text, rule tables and recommendation knowledge. Public availability of a guideline does not automatically grant a software/data license.
4. Confirm document/corpus licenses, personal information handling and the right to publish weak/provisional labels. Public-document text is not automatically unrestricted text. Synthetic/guideline-derived examples may still reflect source restrictions.
5. Confirm rights to distribute the fine-tuned DistilBERT weights and tokenizer/config, including upstream model terms and training-source permissions. Keep the metadata pending review too.
6. Review upstream dependency licenses and retained notices for the actual packages/builds distributed. The current PDF stack is pypdf plus pypdfium2/PDFium, with ReportLab for development samples. See THIRD_PARTY_NOTICES.md; do not assume all installed packages or optional assets have the same terms.
7. Review reports, sample artifacts and any saved metadata for local paths or identifying information before public release. Prediction CSVs contain source text and are excluded.

## Intended GitHub proposal

- Name: GreenSL-AI.
- Visibility: private first.
- Account: Savidyafernando, verified using existing Git Credential Manager credentials against GitHub's authenticated-user API. This is not inferred from the commit author name.
- Existing repository: Savidyafernando/GreenSL-AI, verified private through GitHub's API. Origin is https://github.com/Savidyafernando/GreenSL-AI.git.
- Remote creation and push: wait for explicit user confirmation after showing account and exact upload list.
- Credentials: use GitHub CLI/browser authentication locally, never paste a password or token into chat.

The initial commit may include the user-approved source, dependency manifests/lockfiles, tests, controlled samples, documentation and aggregate research reports/matrices. Model metadata is excluded as well as weights and private datasets/predictions. Personal machine paths are sanitized in the publication result copies; unmodified originals stay local and ignored. Check `docs/UPLOAD_MANIFEST.txt` for the exact reviewed file list. All databases/uploads, environments and build caches remain excluded.

The former PyMuPDF runtime dependency has been replaced, not relicensed. This change does not retrospectively resolve any obligations from earlier use or establish legal compliance. Current dependency terms still need review for the intended distribution, particularly PDFium's bundled component notices and any optional assets. The retained licenses apply to their named dependencies only. No project-wide license has been chosen. The upstream base DistilBERT repository declares Apache 2.0, but that alone does not clear this fine-tuned model's training-data rights. See https://huggingface.co/distilbert/distilbert-base-uncased/blob/main/LICENSE.

Do not add a LICENSE file until ownership and the intended license are agreed. A private GitHub repository is still a remote upload and needs approval.
