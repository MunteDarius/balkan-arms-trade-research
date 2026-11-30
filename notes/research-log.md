# Research log

Use one dated entry per work session. Record actions, exact sources, findings, limitations, and next steps.

## 2026-11-30 — Public project scope and workflow

- **Question:** How can public records document reported arms and ammunition trade across the Western Balkans and selected neighbors?
- **Sources consulted:** UN Comtrade API docs and current reporter reference; UN Comtrade preview-limit help; OpenSanctions bulk and CSV documentation; initial regional source leads from the shared Claude chat.
- **Actions:** Established an initial country grouping, a 2014-to-latest-complete-year working window, public-source handling rules, and scripts for trade retrieval, mirror comparison, and an optional local OpenSanctions filter.
- **Findings:** No dataset has been downloaded or analyzed. No factual findings are published.
- **Confidence / limitations:** Working scope only. Kosovo is not listed as a reporting area in the current UN Comtrade reporter reference; trade reporting and HS classifications vary by country and year. Preview retrieval can be truncated at 500 records.
- **Next steps:** Read SEESAC and Small Arms Survey regional overviews, then run one 2022 Comtrade orientation pull and inspect its manifest before expanding the query.

## 2026-11-30 — Review of PowerShell analysis transcript

- **Inputs:** User-supplied PowerShell transcript and the researcher's local data and scripts.
- **Actions:** Reviewed environment setup, the 2022 HS 9306 preview pull, selected 2014–2023 bilateral mirror queries, HS6 drill-down, and PDF page mapping. Preserved the exploratory scripts under `scripts/exploratory/`.
- **Observed workflow:** The initial activation attempt was blocked by PowerShell execution policy. A later activation succeeded after a `CurrentUser RemoteSigned` change; a stray `y` was then interpreted as a command. The first pip upgrade/install ran before virtual-environment activation, so it affected the global Python environment; the packages were installed again after activation. Use `python -m pip` within the venv and the project setup script going forward.
- **Data observations:** The 2022 preview returned records for Serbia and Bosnia and Herzegovina but none for Bulgaria, Romania, Ukraine, or Moldova in that request. Selected 2014–2023 bilateral queries contain missing exporter values in early years, despite a separate broad query returning data for those years. Treat missingness as unresolved, not zero. Preview output is not yet fully reproducible from a committed manifest.
- **Publication:** No extracted Comtrade CSVs or PDFs were added to the public repository. UN Comtrade's current use agreement restricts redistribution/publication except as expressly permitted; source terms must be checked before publishing or bundling data.
- **Packaging direction:** Recommended a local-first PySide6 UI, sharing a separate analysis core with the CLI, then a Windows standalone-folder build with `pyside6-deploy`. The one-file executable is a later option; it still requires internet for live requests and must not embed restricted data or credentials.
- **Next steps:** Reproduce and validate selected queries; investigate missing bilateral years; record query/retrieval metadata; add PDF extraction dependencies only to an optional requirements file; prototype the UI after the analysis functions are stabilized.
