# Balkan Arms Trade Research

A reproducible, public-source research project examining reported conventional arms and ammunition transfers involving the Western Balkans and selected neighboring countries. The initial focus is on understanding official trade data, tracing claims to primary sources, and documenting uncertainty.

## Scope

The initial study area is Serbia, Bosnia and Herzegovina, Albania, Montenegro, North Macedonia, Kosovo, Bulgaria, Romania, Moldova, and Ukraine. This is a working scope and will be narrowed as the research develops. Start with reported trade and published investigations; do not treat statistical anomalies as proof of illicit activity.

## Research principles

- Use public, lawful sources and preserve links, publication dates, and retrieval dates.
- Prefer primary records and explain how each source supports a claim.
- Distinguish verified facts, source claims, and hypotheses.
- Treat mirror-trade gaps as leads for follow-up, not evidence of diversion by themselves.
- Avoid collecting personal data or profiling private individuals. Focus on public institutions, documented organizations, trade categories, and published cases.
- Do not publish sensitive operational details that could facilitate trafficking or evade enforcement.
- Record methods and limitations so another reader can reproduce the analysis.

## Getting started

This project is designed to begin with reading and note-taking. No virtual machine is required. When analysis scripts are added, the planned environment is Windows PowerShell with Python in a project-local virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Install only the packages needed by a documented analysis. Keep API keys and credentials out of this repository and use environment variables for any future authenticated data access.

## Repository layout

- `notes/research-log.md` — dated log of research steps, decisions, and open questions.
- `notes/source-register.csv` — sources and how they are used.
- `data/raw/` — downloaded source data; ignored by Git by default.
- `data/processed/` — derived datasets; ignored by Git by default.
- `scripts/` — reproducible analysis scripts.

## Initial source leads

These are starting points, not endorsements or completed verification:

- SEESAC — Western Balkans small arms control publications and regional roadmaps.
- UN Comtrade — reported merchandise trade statistics; check product classification and reporting coverage.
- SIPRI Arms Transfers Database — major conventional arms transfer data.
- UN Panel of Experts reports — case-specific findings and documented networks.
- Conflict Armament Research — field-based arms tracing reports.
- Small Arms Survey — research on small arms and ammunition.
- Europol and European Commission publications — regional law-enforcement and policy context.
- BIRN / Balkan Insight and OCCRP — investigative reporting; follow cited records where available.

Add exact URLs, dates, and notes to `notes/source-register.csv` before relying on a source in analysis.

## License and data

No license has been selected yet. Source datasets retain their original licenses and terms. Do not commit third-party datasets until their reuse terms have been checked. The research notes and original code can be licensed separately once the repository owner chooses a license.
