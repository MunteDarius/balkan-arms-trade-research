# Research Report — Reported arms and ammunition transfers in the Western Balkans and selected neighbors

> **Status:** Working research plan. No trade datasets have been downloaded or analyzed yet; no findings are published.
> **Last updated:** 2026-11-30
> **Report version:** 0.2

## Executive summary

This project will assemble and compare public records of reported conventional arms and ammunition transfers involving the Western Balkans and selected neighboring reporting countries. The first quantitative phase uses UN Comtrade annual data for HS headings 9301–9306, with an initial orientation pull for 2022. Later phases may compare exporter declarations with mirror importer declarations and add findings from regional reports and investigations.

These sources describe reported trade and published cases. They cannot, by themselves, measure illicit trafficking or establish that a discrepancy reflects diversion.

## Research question and scope

- **Primary question:** What do public trade statistics and documented investigations show about reported arms and ammunition transfers involving the Western Balkans and selected Black Sea / Eastern European neighbors, and what can those records not establish?
- **Core geographic group:** Albania, Bosnia and Herzegovina, Montenegro, North Macedonia, and Serbia. Kosovo remains in the qualitative reading plan; it is not listed as a reporter in the current UN Comtrade `Reporters.json` reference table. Do not infer missing reporter data.
- **Initial neighboring reporters:** Bulgaria, Romania, Moldova, Ukraine, and Georgia.
- **Later comparator group, if the question is narrowed:** Belarus, Finland, Norway, Estonia, Latvia, Lithuania, Poland, Azerbaijan, Kazakhstan, and the Russian Federation.
- **Working period:** 2014 through the latest complete year available for each reporter. Record actual coverage per request; do not assume every country reports every year.
- **Initial commodity scope:** HS 9301–9306, queried one heading at a time. Store the source-provided code descriptions and classification metadata.
- **Out of scope for this first pass:** real-time tracking of specific shipments, identification or profiling of private people, and claims about unlawful conduct not established by reliable records.

The six-country starter selection in the first example script is Serbia, Bosnia and Herzegovina, Bulgaria, Romania, Ukraine, and Moldova. Expand it only in documented batches.

## Key terms and interpretation

- **Reporter:** The country or area submitting a trade record to UN Comtrade.
- **Partner:** The reported trading partner on that record.
- **Mirror comparison:** An exporter’s reported export to a partner compared with that partner’s reported import from the exporter.
- **Mirror gap:** A numerical difference between those two reports. Timing, valuation, freight, classification, routing, revisions, and reporting practices can all contribute. A gap is a question for follow-up, not proof of diversion.

## Data and source register

The source register is maintained in [`../notes/source-register.csv`](../notes/source-register.csv). Every entry used in a finding should have an exact title, publisher, URL, retrieval date, and a note describing what it supports and its limitations.

| ID | Dataset or source | Planned use | Status |
|---|---|---|---|
| D01 | UN Comtrade annual merchandise trade records | Reported values, quantities, reporter/partner pairs, and product codes | Not downloaded |
| D02 | OpenSanctions default targets export | Optional local context lookup; not evidence of an arms-trafficking link | Not downloaded |
| S01 | SEESAC regional small-arms publications | Regional terminology, policy, and documented context | To read |
| S02 | Small Arms Survey | Small-arms trade and stockpile context | To read |
| S03 | Conflict Armament Research | Published field tracing cases | To read |
| S04 | UN Panel of Experts reports | Case-specific, source-attributed findings | To read |
| S05 | BIRN / Balkan Insight and OCCRP | Investigative case studies; follow cited records | To read |
| S06 | Europol and European Commission firearms materials | Regional law-enforcement and policy context | To read |
| S07 | SIPRI Arms Transfers Database | Major conventional weapons baseline, distinct from HS trade statistics | To review |

## Method

1. Confirm reporter and partner codes against the current UN Comtrade reference tables. The current reporter table does not list Kosovo as a reporting area; document that limitation rather than filling it with assumptions.
2. Pull annual records by one reporter, year, HS heading, and flow at a time. Start with 2022 and heading 9306, then expand to 2014 onward and headings 9301–9306 in manageable batches.
3. Keep the Comtrade response fields, retrieval timestamp, request parameters, endpoint mode, and a request manifest. Public preview requests are capped at 500 rows; rows at the cap are flagged as potentially truncated.
4. Compare only bilateral country-partner rows. Exclude partner code 0 world totals. Pair reporter A’s exports to B with reporter B’s imports from A by year and commodity code.
5. Review any notable differences against source metadata and primary reports. Record plausible non-illicit explanations and the reporting limits.
6. Publish only derived tables that can be explained and reproduced, with source IDs, units, dates, code versions, and reuse terms.

The scripts are in [`../scripts/`](../scripts/). Raw and processed downloads stay local under `data/` and are ignored by Git by default.

## Findings

**No findings yet.** Data has not been downloaded or analyzed. This section will be replaced with source-linked observations only after the first reproducible data pull and review.

For each eventual finding, report:

- **Observation:** What the records directly show.
- **Evidence:** Dataset ID, query parameters, records or figure, and source references.
- **Interpretation:** What the observation may mean and plausible alternatives.
- **Confidence:** High, medium, or low, with reasons.
- **Limitations:** Coverage, reporting lags, classification, missingness, revisions, or other caveats.

## Tables and figures

None published yet. Any future table must identify units, period, classification, source IDs, missing values, and whether values are reported or estimated.

## Limitations and uncertainty

UN Comtrade contains national trade declarations and revisions, not a verified census of illicit activity. Reporting coverage and lags vary. HS categories are broad customs headings, and classification revisions can affect comparisons over time. Mirror data may differ for benign methodological or timing reasons. OpenSanctions is an aggregated risk dataset; a match is not a finding about arms transfers and must be traced to the originating authority. Published investigative reports may contain allegations or conclusions specific to their evidence and scope.

## Conclusions and next steps

No conclusion is available yet. Next: read the regional overview sources, establish the exact date window, run one 2022 Comtrade orientation pull, inspect its request manifest and code descriptions, and then decide whether to expand the period and reporters.

## Data availability and reuse

- **Derived data in this repository:** None yet.
- **Original source data:** To be linked in the source register. Do not republish complete third-party datasets until their reuse terms have been checked.
- **Raw and processed files:** Kept locally in ignored `data/raw/` and `data/processed/` folders by default.
- **Code:** Public scripts in `scripts/`; document the commit used for each published result.
- **License:** No repository license selected yet. Preserve the source dataset’s own terms and choose a license for original materials separately.

## Research integrity and publication notes

- Use lawful public sources and cite them accurately.
- Separate verified facts, source claims, and hypotheses.
- Do not publish personal dossiers, unsupported allegations, confidential information, API keys, or operational detail that could facilitate trafficking or evasion.
- Treat anomalies as prompts for verification, not proof of illicit conduct.
- Retain an audit trail of queries, revisions, and analysis decisions.

## References

- [UN Comtrade API documentation](https://comtrade.un.org/en/api-docs)
- [UN Comtrade reporter reference table](https://comtradeapi.un.org/files/v1/app/reference/Reporters.json)
- [UN Comtrade preview limits](https://uncomtrade.org/docs/what-is-data-preview/)
- [OpenSanctions bulk data and reuse documentation](https://www.opensanctions.org/docs/bulk/updates/)
- [OpenSanctions simplified CSV schema](https://www.opensanctions.org/docs/bulk/csv/)
- [comtradeapicall package documentation](https://pypi.org/project/comtradeapicall/)

## Change log

| Version | Date | Changes |
|---|---|---|
| 0.1 | 2026-11-30 | Initial public report template |
| 0.2 | 2026-11-30 | Added working scope, status, data plan, methods, limitations, and code map |

