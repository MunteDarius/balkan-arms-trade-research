# Cursor handoff: Balkan Arms Trade Research

## Purpose of this handoff

Use this note to review the existing code in Cursor and orient work in the local application repository. The current product is a Windows desktop research utility focused on reported arms-trade records and mirror-data comparison.

The project owner is considering a broader, worldwide research tool and additional public datasets. That is an exploratory direction only. **Do not change the scope, add global data sources, refactor, or publish anything as part of the initial review.** Start with a read-only code review and present recommendations for the owner to discuss before implementation.

## Initial task for Cursor

Review the current code and report:

1. The app architecture and how UI actions reach the data scripts.
2. High-priority correctness, reliability, security, and packaging concerns, with file names and line references.
3. Which parts are tightly tied to the current regional scope or UN Comtrade schema.
4. A staged technical plan for evaluating a possible global expansion, including questions that need research before selecting more datasets.
5. A concise list of suggested manual checks for the owner to run before a future release.

Do not edit files during this initial review. Return findings and wait for the owner to choose the next step.

## Repository and release

- Repository: <https://github.com/MunteDarius/balkan-arms-trade-research>
- Current default branch: `main`
- First public desktop release: [v1.0.0](https://github.com/MunteDarius/balkan-arms-trade-research/releases/tag/v1.0.0)
- Windows download: [latest single-file EXE](https://github.com/MunteDarius/balkan-arms-trade-research/releases/latest/download/BalkanArmsResearch.exe)
- Portable package: available as an asset on the release page.

The release is a local desktop app. It does not include research extracts, PDFs, or API keys. Runtime data is stored outside the repository by default in `Documents\BalkanArmsTradeResearch`.

## Current application

`app.py` is a PySide6 desktop interface with four tabs:

- **Collect data** — select years, reporters, HS codes, and trade flows; optionally use a Comtrade API key.
- **Compare mirrors** — compare exporter-reported exports with partner-reported imports from a Comtrade CSV.
- **View CSV** — search and sort a local CSV, copy selected cells, and open a larger synchronized pop-out table.
- **Optional context** — download and filter a current OpenSanctions targets file locally.

The interface has a dark theme, a vertically scrollable data collection form, and an activity panel with a larger live-updating pop-out. Long-running work uses a `QThread` worker so the UI remains responsive during requests and file reads.

## Main code map

- `app.py` — widgets, table model, asynchronous task wrapper, and UI event handlers.
- `scripts/comtrade_pull.py` — reporter mapping, input parsing, UN Comtrade requests, output CSV, and request manifest.
- `scripts/mirror_compare.py` — mirror-record matching and discrepancy output.
- `scripts/opensanctions_filter.py` — optional download and country-code filter.
- `scripts/build-exe.ps1` — PyInstaller Windows builds (`onedir` and `onefile`).
- `requirements.txt`, `requirements-app.txt` — CLI and app dependencies.
- `docs/windows-user-guide.md` — app usage and data locations.
- `reports/research-report.md`, `notes/source-register.csv`, `notes/research-log.md` — research scope, cited source tracking, and work log.
- `scripts/exploratory/` — preserved exploratory scripts; these are not the primary app path.

## Data and interpretation constraints

- Comtrade records reported trade. They do not establish illicit activity.
- Mirror discrepancies can come from timing, valuation, classification, routing, partner attribution, or reporting practices. Treat them as leads, not findings of diversion.
- Public-preview requests may be truncated; the request manifest records limits and possible truncation. Full access may require a user-provided API key.
- The current reporter mapping and defaults are regionally scoped. Do not assume every country or reporting area is supported or comparable.
- Keep source, retrieval date, classification, units, reporter/partner roles, and missingness visible in any future data model.
- The repository excludes raw local extracts and credentials. Preserve that separation.

## Review boundaries

For the initial review, make no code or repository changes. Do not create tags/releases, upload binaries, change repository visibility, or add data sources. If the owner later approves a prototype, agree on the research question, first user workflow, source coverage, licensing/reuse constraints, and success criteria before changing the application.
