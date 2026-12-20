# PDF dependency notices - not a GreenSL-AI license

This document identifies dependency terms and retained upstream notices. It does not apply an open-source license to GreenSL-AI, constitute legal advice, or verify university, team, UDA, model or data ownership. Previous owner statements remain statements, not independently verified legal facts.

| Dependency | Installed version | Use | Upstream declaration |
|---|---|---|---|
| pypdf | 7.4.2 | Runtime digital PDF text and page count | BSD-3-Clause |
| pypdfium2 | 5.15.2 | Runtime scanned-page rendering | Apache-2.0 / BSD-3-Clause for the wrapper; separate PDFium/component notices |
| ReportLab | 4.5.1 | Development-only controlled sample generator | BSD-style core license |
| pytesseract | 0.3.13 | Existing Python OCR adapter | Apache-2.0 declaration in installed metadata |
| Tesseract | Separately installed executable | Existing OCR engine | Apache-2.0 upstream declaration; language data and bundled components have their own notices |

## Notice retention

Installed wheel notice texts are copied unchanged to `third_party/pdf_dependencies/` for pypdf, pypdfium2 and ReportLab. Only notice text was copied; no library source or executable binary was vendored. These texts retain their original copyright holders and disclaimers. Their authors' names/contact addresses are upstream attribution, not project-user private data, and should not be scrubbed from required notices.

- pypdf: retain its copyright, BSD conditions and disclaimer with redistributed source/binaries; no endorsement is implied. https://github.com/py-pdf/pypdf/blob/main/LICENSE
- pypdfium2: retain the applicable wrapper license and all notices required by the actual PDFium binary/build and its components. The copied set is the upstream wheel's complete license bundle, including platform/feature-specific entries that may not all apply to this Windows build. Do not discard notices blindly or describe the binary as covered by only one license. https://pypdfium2.readthedocs.io/en/stable/readme.html#licensing
- PDFium: binary distributions need its BSD-style notice and applicable dependency licenses. If producing an installer, container, executable or different-platform wheel bundle later, check the exact build, not just the Python wrapper declaration. No such bundled release was created here.
- ReportLab: the scoped core notice is retained. Its wheel also contains optional fonts with separate terms, including a GPL-labelled DarkGarden font asset. GreenSL-AI's generator uses built-in Helvetica and neither embeds nor copies those optional font assets. Do not redistribute the entire font folder without reviewing those asset licenses. Core BSD licensing is not a statement that every optional asset has identical terms.
- Tesseract/pytesseract: preserve applicable Apache license, copyright and NOTICE material if those components or their language data are redistributed. Tesseract is currently an externally installed program, not included as a binary in this repository. https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE

No upstream documentation/example code was copied to implement the replacement. The pypdfium2 documentation separately identifies CC-BY-4.0 terms for its docs/examples; the retained wheel includes that license text because the upstream bundle supplies it.

## Scope of the technical result

The current application no longer imports or declares the former PyMuPDF dependency, and it has been uninstalled from this project's environment. That does not erase historical Git references or retrospectively establish that past use was compliant. Ownership, publication permission and the intended application license remain separate decisions. Model artifacts/private datasets remain excluded. No commit, push or project-wide license addition is part of this migration.
