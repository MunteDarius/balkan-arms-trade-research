# Stage 1 pipeline stress-test results

## Summary

This was a mixed live-preview and synthetic-data stress pass against repository commit `79dd611` (`v1.1.0`). The live portion used the no-key public preview API for the 10-request orientation slice. The wider 660-request thesis core was simulated locally at the preview cap for file-size and throughput measurements; no 660-request live run was made and no API key was used.

The small live pull completed without request errors. Its 2022 HS 9306 data contained no duplicate reporter/partner/year/heading keys within either flow, but a deliberate duplicate-key fixture reproduced a cartesian expansion in mirror comparison. This is a correctness issue to resolve before relying on a mirror result when duplicates exist.

## Live orientation slice

- **Query:** five core reporters (Albania, Bosnia and Herzegovina, Montenegro, North Macedonia, Serbia) × 2022 × HS 9306 × exports/imports.
- **Requests:** 10, all in `preview` mode. The run used no subscription key.
- **Retrieval interval:** 2026-11-30 18:08:06–18:08:51 UTC.
- **Manifest:** 10 rows; 6 `ok`, 4 `empty`, 0 errors, 0 no-response rows.
- **Returned records:** 135 total; maximum 41 for any one request; 0 rows at the configured 500-row cap.
- **Mirror comparison:** 125 bilateral comparison rows after excluding world aggregates: 4 both-reports-present, 71 exporter-only, and 50 mirror-importer-only.
- **Duplicate source keys:** 0 in the export rows and 0 in the import rows for this slice.
- **Local files:** orientation CSV 64,334 bytes; manifest 985 bytes. Raw output and comparison remain in the local scratch folder, not in the repository.

Four empty requests mean no rows were returned for those query combinations; they are not evidence of zero trade. Also, a preview result below the 500-row cap cannot establish completeness. UN Comtrade documents its no-key preview as limited to 500 rows and a restricted set of endpoints ([API documentation](https://comtrade.un.org/en/api-docs)).

## Local synthetic volume simulation

To estimate local handling cost without making hundreds of live requests, a synthetic file represented the 660 planned reporter × year × HS heading × flow combinations, with exactly 500 rows per combination (330,000 rows total).

| Measurement | Result |
|---|---:|
| Synthetic CSV size | 15.76 MiB |
| CSV write time | 0.89 seconds |
| Existing app CSV loader time | 0.22 seconds |
| Loaded DataFrame memory | 196.72 MiB |
| Existing mirror compare time | 2.06 seconds |
| Mirror output rows | 330,000 |
| Mirror output size | 17.37 MiB |

These figures describe this generated schema and this Windows machine. They are not a forecast of Comtrade response sizes. The CSV is small on disk relative to its in-memory table, so file size alone understates the memory needed by the CSV viewer.

For context only, the key-backed collector is configured for up to 100,000 rows per request. Multiplying that cap across 660 requests gives a theoretical 66 million rows. The synthetic measurements would scale to roughly 3.1 GiB of CSV at the same average row width; this is a linear sizing illustration, not an observed API result. A key-backed test is needed to learn actual response sizes. The app's 300 MB large-file confirmation is not evidence that larger files will fit in available memory.

## Duplicate-key join probe

A synthetic fixture contained two exporter rows and three importer rows at the same current join key (period, HS code, exporter, importer), with customs dimensions differing between rows. The compare function returned **6 rows** (2 × 3) where a one-row-per-bilateral-key output was expected. The join currently does not validate uniqueness or define an aggregation policy for these additional dimensions.

This proves that the code can expand duplicates; it does not prove that the 2022 live orientation data expanded. That slice had no duplicate keys. Before using a full mirror comparison, choose a research-appropriate policy: include the relevant dimensions in the join key or aggregate source rows explicitly with documented units and rules. Do not deduplicate by dropping rows arbitrarily.

## Stage 1 status

- **Validated:** current collector makes 10 orientation requests and records their mode/status in the manifest; 2022 HS 9306 public-preview output did not reach 500 rows per request; the app CSV loader and compare path handled a 330,000-row synthetic file on this machine.
- **Issue confirmed:** duplicate keys can multiply mirror output rows. This needs an explicit join or aggregation policy before the comparison is used for thesis results.
- **Not validated:** key-backed final-data access, the 660 live requests, whether any live response reaches 100,000 rows, or completeness of public-preview responses below 500 rows.
- **No data expansion:** no reporters, years, or product codes outside the Stage 1 plan were queried. No live data rows are included in this public report.

