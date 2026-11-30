# Windows app quick guide

## Start

Run `BalkanArmsResearch.exe`. The single-file build includes Python and the app libraries. No Python installation is required on the machine where it runs.

On first launch, the app proposes `Documents\BalkanArmsTradeResearch` as its local data folder. You can choose another folder at the top of the window. Data and manifests are written under that folder's `data` subfolders; nothing is uploaded by the app.

The app uses a dark theme. The **Collect data** form scrolls vertically so its controls remain accessible on shorter displays or when Windows display scaling is increased. In **View CSV**, choose **Open larger table** for a full-window table with larger text; its search stays synchronized with the main tab. Use **Open larger log** beside the Activity panel for a full-window, live-updating log.

## Collect Comtrade data

1. Enter one or more years or a range, such as `2022` or `2014:2023`.
2. Select reporter countries, HS codes, and export/import flows. The initial code is 9306.
3. Leave the key field empty for the public preview or enter a key for this run. The field is masked and the app does not save it. Alternatively, a local `.env` file in the selected data folder can contain `SUBSCRIPTION_KEY=...`.
4. Choose a CSV path or leave it blank for a timestamped file in `data\raw`. A companion manifest records request parameters, retrieval time, response status, and possible truncation.

Preview responses can be incomplete. Check the manifest before interpreting results. The app labels missing values as missing; it does not turn them into zero.

## Compare mirrors

Choose a Comtrade CSV that contains both export and import flows. The comparison is saved to `data\processed\mirror_comparison.csv` by default. A difference is a reporting discrepancy to investigate, not proof of diversion.

## View CSV data

Open **View CSV**, choose a file or select one of the recent CSVs from the project's `data\raw` and `data\processed` folders, then click **Open CSV**. Search filters all columns; click a column heading to sort. Blank fields display as an em dash, while numeric zero remains `0`. Select cells and press **Ctrl+C** to copy them into a spreadsheet. Large files over 300 MB require confirmation before loading.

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
