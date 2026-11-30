# Windows app quick guide

## Start

Run `BalkanArmsResearch.exe`. The single-file build includes Python and the app libraries. No Python installation is required on the machine where it runs.

On first launch, the app proposes `Documents\BalkanArmsTradeResearch` as its local data folder. You can choose another folder at the top of the window. Data and manifests are written under that folder's `data` subfolders; nothing is uploaded by the app. A `.env` key file belongs directly inside the selected data folder, for example `Documents\BalkanArmsTradeResearch\.env` (not directly in `Documents`).

The app uses a dark theme. The **Collect data** form scrolls vertically so its controls remain accessible on shorter displays or when Windows display scaling is increased. In **View CSV**, choose **Open larger table** for a full-window table with larger text; its search stays synchronized with the main tab. Use **Open larger log** beside the Activity panel for a full-window, live-updating log.

## Collect Comtrade data

Each returned row is a country’s annual customs report for a trade partner and HS code. `X` is the reporter’s export declaration and `M` is its import declaration. These are aggregate country-pair records; they do not track vessels, containers, or individual shipments. An empty response means no rows came back for that request, not that trade was definitely zero.

1. Enter one or more years or a range, such as `2022` or `2014:2023`.
2. Select reporter countries, HS codes, and export/import flows. The initial code is 9306.
3. Check the colored mode notice before collecting. **PUBLIC PREVIEW** requests at most 500 rows per query and may be incomplete. **KEY-BACKED MODE** requests up to 100,000 rows per query from the final-data endpoint, subject to your key being valid and entitled to that data. Even a key-backed response that reaches its cap may be truncated; a key does not guarantee every extract is complete. A key entered in the field is used for one run only. To save it locally, use **Open data folder** and create a file named `.env` there with one line: `SUBSCRIPTION_KEY=your_key`. The app never shows or logs the key value.
4. Choose a CSV path or leave it blank for a timestamped file in `data\raw`. A companion manifest records request parameters, retrieval time, response status, and possible truncation.

Check the activity log for the actual mode and the companion manifest for each request’s mode, row count, response status, and possible truncation. The app labels missing values as missing; it does not turn them into zero.

## Compare mirrors

Choose a Comtrade CSV that contains both export and import flows. The comparison pairs an exporter’s reported `X` with its partner’s mirror `M` for the same year, HS code, and country pair. The comparison is saved to `data\processed\mirror_comparison.csv` by default. Differences can reflect timing, valuation, routing, classification, or reporting practices; they are leads for review, not proof of diversion.

## View CSV data

Open **View CSV**, choose a file or select one of the recent CSVs from the project's `data\raw` and `data\processed` folders, then click **Open CSV**. Search filters all columns; click a column heading to sort. In the viewer, Comtrade value fields such as `exportValue` and `mirrorImportValue` display as current U.S. dollars (USD); the underlying CSV remains numeric. These are current, not inflation-adjusted, dollars. Imports are valued CIF when available, otherwise FOB; exports generally use FOB, so compare values with care.

Hover over a column heading or cell for a definition. Click **Field & code guide** for a searchable dictionary and for country/product code descriptions present in the open file. For example, HS `9306` is a broad heading for ammunition and munitions categories; the exact wording depends on the HS revision, so use the row's `cmdDesc` and classification metadata. `reporterCode`/`exporterCode` and `partnerCode`/`importerCode` are UN Comtrade numeric country identifiers; their `reporterDesc` and `partnerDesc` fields show the names. The CSV file preserves its original numeric values. Blank fields display as an em dash, while numeric zero displays as `$0.00` for dollar columns and `0` for other numeric columns. Large files over 300 MB require confirmation before loading.

## Optional context lookup

The OpenSanctions action downloads the current simplified CSV and writes a country-code filtered copy under `data\processed`. Check its current reuse terms before using or publishing that output. A match is not evidence of arms-trade involvement.

## Build from source

From the repository folder in PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\build-exe.ps1
```

This creates a standalone folder at `dist\BalkanArmsResearch`. For one self-contained executable, run:

```powershell
.\scripts\build-exe.ps1 -Mode onefile
```

Builds are Windows x64 artifacts. No source datasets, PDFs, or API key are included.
