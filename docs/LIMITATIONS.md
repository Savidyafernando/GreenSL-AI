# Honest prototype limitations

- This is not official UDA certification and is not qualified professional advice.
- V1 fixed public holdout accuracy was 0.3064516129, with macro F1 0.2574094987. V2 was worse on that same holdout. The rule baseline was stronger on this test.
- AI confidence is a softmax score, not a calibrated probability of compliance. The classifier identifies topics, never awards points.
- Forty-four seeded criteria total 99 marks in this implementation. Fourteen currently have machine rules; many others require specialist judgement. Do not claim fully automatic assessment of all criteria.
- The code preserves working seeded thresholds, including their original boundary behavior and gaps. It is not a fresh independent legal/official guideline audit.
- Extraction is heuristic. Context, document revisions, multiple measurements in a paragraph and negative statements may be misunderstood. It often returns a single chosen value per criterion/chunk.
- Conflict tolerances are simple and not equally suitable for all units. A confirmed value does not prove all later document revisions are compatible.
- Confirmed/corrected values are protected on normal rerun, but this is not a complete source-version/audit system. Deleted sources and conflicting updates need careful inspection.
- Some legacy paths may keep prior assessment marks when evidence becomes unresolved; do not assume refresh alone revokes every stale score. Specialist corrections to zero and manual-score provenance also need broader edge-case validation.
- PDF OCR fallback is based on low extracted text for the document, not complete per-page scan detection. Mixed PDFs can have missed scanned pages. DOCX has no reliable rendered page numbering.
- No drawing understanding is implemented. An uploaded drawing does not become an engineering compliance check.
- Low-cost means qualitative categories, not verified local monetary costs. Target selection is greedy and potential, not a guarantee of certification or an optimal design.
- No user authentication/authorization or production upload hardening is provided in the recovered local prototype. Do not expose it publicly without security work. The research annotation tools are not restricted by a real role system.
- Full report-generation and versioned history were not found. SQLite stores current projects, evidence and assessments; dataset CSV exports exist.
- Copied university/team code, UDA texts, datasets, model metadata/weights and third-party dependencies need ownership/license clearance before publication.
