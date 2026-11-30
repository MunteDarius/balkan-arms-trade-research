# Stage 1 Comtrade pipeline stress-test protocol

## Purpose and boundary

Stage 1 checks whether the existing UN Comtrade collection and mirror-comparison pipeline can produce complete, auditable files for the thesis sample. This is a protocol and expected-workload estimate only. It does not authorize or perform live API calls, add reporters, add datasets, or expand the thesis geography.

The completed no-key orientation and synthetic volume results are recorded in [`stage1-stress-test-results.md`](stage1-stress-test-results.md). The 660-request key-backed core remains unrun.

The unit of analysis is an annual reporter–partner–HS-heading–flow record. Comtrade data are aggregate reported trade. They cannot identify a vessel, container, or named consignment. Public investigations and UN or NGO reports may be linked later to a country–year–HS cell, with their source and evidentiary status kept separate from customs data.

## Fixed Stage 1 scope

- **Reporters:** Albania (AL), Bosnia and Herzegovina (BA), Montenegro (ME), North Macedonia (MK), and Serbia (RS).
- **Years:** 2014–2024 inclusive. Treat 2025 as potentially incomplete unless the source metadata establish otherwise.
- **Products:** HS headings 9301, 9302, 9303, 9304, 9305, and 9306, each queried separately.
- **Flows:** exports (X) and imports (M).
- **Frequency/type:** annual commodities (`A` / `C`), HS classification.
- **Kosovo:** document as a non-reporter gap for this Comtrade sample; do not encode missing reports as zero.
- **No additional reporters or sources** in this stress-test stage.

## Expected request counts

The current collector creates one request for each reporter × year × HS code × flow. Therefore:

`requests = reporters × years × HS headings × flows`

| Run | Reporters | Years | HS headings | Flows | Requests | Inter-request sleep only |
|---|---:|---:|---:|---:|---:|---:|
| Orientation slice | 5 | 1 (2022) | 1 (9306) | 2 | 10 | 9.9 seconds |
| Thesis core | 5 | 11 (2014–2024) | 6 | 2 | 660 | 724.9 seconds (about 12.1 minutes) |

The timing estimate uses the current 1.1-second delay between requests. It excludes server response time, retries, disk I/O, and user review. These estimates assume the current app behavior remains one request per combination; confirm against the actual run manifest before interpreting a run.

## Key and preview behavior

The collector selects its mode from a provided key or `SUBSCRIPTION_KEY` in the selected data folder's `.env` file. The current code uses the preview endpoint without a key and the final-data endpoint with a key. The configured `maxRecords` values are 500 for preview and 100,000 for key-backed requests. A key-backed request can still reach its configured row cap, so a manifest row at or above `maxRecords` must remain flagged as potentially truncated. Do not infer completeness solely from having a key.

Before a future authorized pull, make a small orientation run first and confirm that its manifest says `mode=key-backed` if that is the intended mode. Do not paste the key into logs, source files, issue reports, or GitHub. Stage 1 planning itself requires no key and makes no network requests.

## Pre-run checks

1. Confirm the selected data folder and that `.env` is located directly inside it, with a non-empty `SUBSCRIPTION_KEY` assignment if key-backed access is intended.
2. Confirm the selected reporters are exactly AL, BA, ME, MK, and RS; the years are 2014–2024; the HS codes are 9301–9306 as separate values; and both X and M are selected.
3. At the start of any future authorized live run, confirm the activity log reports the intended mode. Afterward, compare the manifest row count with the expected count. Stop and resolve any mismatch before interpreting the output.
4. Confirm output is written locally under the chosen research folder and that the app does not write credentials to the CSV, manifest, or repository.

## Pass/fail review after a future authorized pull

| Check | Pass condition | Interpretation |
|---|---|---|
| Request arithmetic | The manifest has one row per planned combination: 10 for orientation or 660 for the core. | Missing manifest rows indicate an incomplete run even if a CSV exists. |
| Query identity | Every row records the requested reporter, period, HS code, flow, retrieval time, mode, and `maxRecords`. | These fields make the extract auditable and reproducible. |
| Truncation | No row is silently treated as complete when `record_count >= maxRecords`; any such row is investigated or re-queried under an authorized plan. | A key does not prove a response was complete. |
| Empty vs missing | Empty responses remain distinguishable from failed/no-response requests; neither becomes a numeric zero. | Absence of a record is not proof of zero trade. |
| Classification | HS heading codes remain separate from HS6 subheadings and from other HS revisions. | For example, 9306 is not interchangeable with 930690. |
| Mirror join | Comparison keys are period, HS code, exporter, and importer; duplicate rows are checked before interpreting gaps. | Prevents inflated row counts or misleading comparisons. |
| World aggregates | Partner code 0 / 000 is excluded from bilateral mirror comparisons. | World totals are not bilateral shipments. |
| Mirror coverage | Count pairs with both reports, exporter-only records, and importer-only records separately. | A Balkan-only reporter set cannot provide two-sided mirrors for most extra-regional partners. |
| Provenance pack | Retain the raw CSV, companion manifest, query settings, and retrieval date together. | A supervisor can audit the extract and reconstruct the requested scope. |

## Mirror coverage interpretation

Five reporters create at most `5 × (5 − 1) = 20` directed intra-sample reporter pairs for which both sides could appear in this pull. This is a ceiling, not a promise of 20 observed mirrors: both countries must have returned records for the same year, HS heading, and partner relationship. Exports to a country outside this five-reporter set have no corresponding importer-reported mirror in the Stage 1 extract.

Report the counts of both-reports-present, exporter-only, and importer-only rows. A mirror discrepancy can reflect timing, valuation, freight, classification, routing, partner attribution, or reporting practice. It is a lead for source review, not evidence by itself of diversion or illicit activity.

## Current implementation notes

- The puller records per-request status, mode, row count, cap, retrieval time, and a possible-truncation flag in a companion manifest.
- The mirror comparison validates required columns and raises a `ValueError` when fields such as `primaryValue` are missing. The desktop task handler displays a failure and clears its busy state for that error.
- The Cursor canvas labels a missing-`primaryValue` `SystemExit` worker issue as known. The current desktop compare path does not use `SystemExit` for this validation: it raises `ValueError`, which is handled explicitly. Keep the canvas checklist aligned with the current code; investigate any actual stuck-worker report separately.
- A separate Cursor read-only review identifies a substantive mirror-join risk: `mirror_compare.py` joins on period, HS code, exporter, and importer without first checking for duplicate rows at that key. If source rows differ on other dimensions (for example, customs or partner2), the join can expand into multiple combinations. Before relying on mirror outputs, inspect duplicate keys and document or implement an explicit aggregation/key policy.
- `possibly_truncated` is a cap-based warning, not a completeness guarantee. Preview results can be incomplete even below 500 rows; record the access mode and do not call a preview extract complete based only on row count.
- The CSV viewer displays empty cells as an em dash, and its current copy handler copies display text. This may copy the em dash into a spreadsheet; preserve this limitation when preparing citation-ready tables.
- The read-only review also notes that OpenSanctions downloads have no configured maximum size or pinned dataset version. This is outside the Comtrade Stage 1 test, but should be addressed before relying on that optional download in a broader release.
- Some review observations describe an earlier code snapshot. In the current working tree, `TaskThread` catches `SystemExit`, the UI provides cancellation and close-wait behavior, and the compare schema check raises `ValueError`. Re-check findings against the current files before treating the review as a current defect list.
- Charts and case-report linking are not part of this stress test. They should use only a reviewed extract and an explicitly documented source-linking method in a later phase.

## Intended deliverables

For a completed, authorized Stage 1 run, preserve:

- raw Comtrade CSV;
- request manifest CSV;
- the selected query parameters and retrieval date in a short run note;
- mirror comparison CSV, if generated;
- a brief result summary separating missingness, mirror coverage, and discrepancies from any interpretation.

This protocol is not evidence that a live run has occurred or that the dataset is complete.
