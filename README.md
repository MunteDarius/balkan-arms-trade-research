# Balkan Arms Trade Research

[![Download the Windows app](https://img.shields.io/badge/Download-Windows%20App-2563eb?logo=windows&logoColor=white)](https://github.com/MunteDarius/balkan-arms-trade-research/releases/latest/download/BalkanArmsResearch.exe) [View all releases](https://github.com/MunteDarius/balkan-arms-trade-research/releases)

**Windows users:** click **Download the Windows app** above, then open `BalkanArmsResearch.exe`. For the folder-based portable build, download `BalkanArmsResearch-Portable-Windows.zip` from the [latest release](https://github.com/MunteDarius/balkan-arms-trade-research/releases/latest).

A public-source research project on reported conventional arms and ammunition transfers in the Western Balkans and selected neighboring states. The work begins with customs data and published investigations. It does not claim to measure illicit trade directly.

## Desktop app releases

The [Releases page](https://github.com/MunteDarius/balkan-arms-trade-research/releases) hosts the downloadable Windows builds. The current app formats Comtrade monetary fields in USD in the viewer, provides hover definitions and a searchable field/code guide, and includes the preview versus key-backed mode indicator. The first release, **v1.0.0**, introduced the dark desktop interface, Comtrade collection, mirror comparison, searchable CSV viewer, optional context tools, and enlarged pop-out windows.

## Research question

What do public trade statistics and documented investigations show about reported arms and ammunition transfers involving the Western Balkans and selected Black Sea / Eastern European neighbors, and where are the limits of those records?

## Working scope

- **Core comparison group:** Serbia, Bosnia and Herzegovina, Albania, Montenegro, and North Macedonia; Kosovo is included in the qualitative reading plan. The current UN Comtrade reporter reference table does not list Kosovo as a reporting area.
- **Initial neighboring reporters:** Bulgaria, Romania, Moldova, Ukraine, and Georgia.
- **Initial data categories:** HS headings 9301–9306, queried as separate codes. Always record the classification and source-provided description.
- **Time window:** start with 2014 through the latest complete year available for each reporter. The first command examples use 2022 as a small orientation pull.
- **Russian-border context:** consider a separate, later phase for Belarus, Finland, Norway, Estonia, Latvia, Lithuania, Poland, Azerbaijan, Kazakhstan, and the Russian Federation. Do not mix this comparison group into the initial analysis without narrowing the question.

Country membership and code mappings are research choices, not findings. Check `notes/source-register.csv` and the current UN Comtrade reporter reference before each data pull.

## Start from zero on Windows PowerShell

Install Python 3.12 and Git using the official installers or `winget`, then open a new PowerShell window. From this repository folder:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1
.\.venv\Scripts\Activate.ps1
```

The setup script creates a project-local virtual environment and installs the packages in `requirements.txt`. It does not require administrator access or a Linux VM.

To install the desktop UI dependencies and build the first Windows executable distribution folder:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\build-exe.ps1
```

The default build uses PyInstaller standalone-folder mode. For a single-file build, run `.\scripts\build-exe.ps1 -Mode onefile`. The executable does not contain Comtrade extracts or API keys. The folder build includes runtime files; keep the folder together when moving or sharing the app. The one-file build extracts its bundled runtime at launch and may start more slowly.

The app collects **aggregate annual customs reports** by reporter, partner, and HS product code. `X` is a reporter’s export declaration and `M` its import declaration. These records cannot identify or follow a vessel, container, or named shipment. A mirror comparison pairs one country’s export declaration with its partner’s import declaration; a gap is a reporting discrepancy to investigate, not proof of diversion.

For key-backed Comtrade requests, create a key through the official UN Comtrade API portal and keep it private. In the app, choose **Open data folder** and create `.env` directly inside the selected local data folder (by default `Documents\BalkanArmsTradeResearch\.env`) with `SUBSCRIPTION_KEY=your_key`. The app shows **PUBLIC PREVIEW** if no key is detected (up to 500 rows per query, possibly incomplete) and **KEY-BACKED MODE** when a key is detected (requests up to 100,000 rows per query). Key validity and subscription entitlements still apply; reaching the cap may indicate truncation. Check the activity log and request manifest for the actual mode and completeness flags. `.env` is ignored by Git, and the app never logs the key value.

## Initial workflow

1. Read SEESAC and Small Arms Survey regional material, then register each exact source and publication date in `notes/source-register.csv`.
2. Pull one year, reporter, HS heading, and trade flow at a time:

   ```powershell
   python scripts/comtrade_pull.py --years 2022 --commodities 9306 --flows X,M
   ```

   The default reporters are Serbia, Bosnia and Herzegovina, Bulgaria, Romania, Ukraine, and Moldova. Outputs and a request manifest go to ignored `data/raw/`.
3. Expand reporters, years, or commodity codes in small batches. Inspect the manifest's `possibly_truncated` field before using any preview result.
4. Compare exporter records with the partner's mirror import records:

   ```powershell
   python scripts/mirror_compare.py --input data/raw/comtrade_<your-file>.csv
   ```

   The output is written to ignored `data/processed/`.
5. If useful for background due diligence, fetch and locally filter OpenSanctions' current targets export:

   ```powershell
   python scripts/opensanctions_filter.py
   ```

   A sanctions or PEP-list match is not evidence that an entity participated in arms trafficking. Verify each match against the originating authority and other primary records.
6. Write source-linked observations and limitations in [`reports/research-report.md`](reports/research-report.md). Do not describe a mirror-data gap as proof of diversion or illicit activity.

## Repository map

- `reports/research-report.md` — public, evolving report; currently a scoped draft with no findings.
- `notes/research-log.md` — dated work log.
- `notes/source-register.csv` — source, dataset, and retrieval metadata.
- `scripts/comtrade_pull.py` — UN Comtrade preview / key-backed pull.
- `scripts/mirror_compare.py` — reproducible mirror-data comparison.
- `app.py` — local PySide6 desktop interface for data pulls, mirror comparisons, searchable CSV viewing, and optional OpenSanctions filtering.
- `scripts/build-exe.ps1` — installs app dependencies in `.venv` and creates the Windows distribution folder.
- `docs/windows-user-guide.md` — how to run the app and where it writes local files.
- [`docs/stage1-pipeline-protocol.md`](docs/stage1-pipeline-protocol.md) — Stage 1 scope, request-count estimates, and a no-live-call stress-test review protocol.
- [`docs/stage1-stress-test-results.md`](docs/stage1-stress-test-results.md) — results from the 10-request public-preview orientation and local synthetic volume/duplicate-join checks.
- `scripts/opensanctions_filter.py` — optional local country filter for the current OpenSanctions targets CSV.
- `scripts/exploratory/` — scripts captured from the first PowerShell analysis session; exploratory and not yet refactored into the main CLI.
- `docs/ui-and-exe-options.md` — proposed local desktop UI and Windows packaging path.
- `data/raw/`, `data/processed/` — local data folders, excluded from Git by default.

The first local Comtrade extracts and downloaded PDFs remain outside the public repository. Check source reuse terms before publishing or bundling source data. The current report records the exploratory work and its limitations.

## Interpretation and publication rules

- Comtrade records declared trade, not illicit activity. Coverage, revisions, classification, national reporting practice, partner attribution, and reporting lags vary.
- A mirror gap is a discrepancy to investigate. It can reflect timing, valuation, freight, classification, routing, or reporting differences; it is not proof of diversion.
- Keep verified facts, claims made by sources, and hypotheses visibly separate.
- Cite exact source records and preserve retrieval dates. Check reuse terms before republishing downloaded data.
- Do not publish private-person dossiers, unsupported allegations, confidential information, or operational details that could facilitate trafficking or evasion.
- Keep API keys, raw source extracts, and processed entity-level files out of this public repository.

## Reference links

- [UN Comtrade API documentation](https://comtrade.un.org/en/api-docs)
- [UN Comtrade reporter reference table](https://comtradeapi.un.org/files/v1/app/reference/Reporters.json)
- [UN Comtrade preview limits](https://uncomtrade.org/docs/what-is-data-preview/)
- [OpenSanctions bulk data and reuse notes](https://www.opensanctions.org/docs/bulk/updates/)
- [SIPRI Arms Transfers Database](https://www.sipri.org/databases/armstransfers)
- [SEESAC](https://www.seesac.org/)
- [Small Arms Survey](https://www.smallarmssurvey.org/)

