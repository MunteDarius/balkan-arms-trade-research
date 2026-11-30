"""Compare declared exports with partner-reported mirror imports.

A mirror gap is a lead for follow-up, not proof of diversion or illicit trade.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
try:
    from scripts import Cancelled
except ImportError:
    sys.path.insert(0, str(ROOT))
    from scripts import Cancelled

def get_data_root() -> Path:
    import os
    return Path(os.environ.get("BALKAN_RESEARCH_HOME", ROOT)).expanduser().resolve()


def run_compare(input_path: str | Path, output_path: str | Path | None = None, log=print, should_cancel=None) -> Path:
    data_root = get_data_root()
    input_path = Path(input_path)
    if not input_path.is_absolute():
        input_path = data_root / input_path
    output_path = Path(output_path) if output_path else data_root / "data" / "processed" / "mirror_comparison.csv"
    if not output_path.is_absolute():
        output_path = data_root / output_path

    if should_cancel and should_cancel():
        raise Cancelled()
    frame = pd.read_csv(input_path, dtype={"reporterCode": "string", "partnerCode": "string", "cmdCode": "string", "period": "string", "flowCode": "string"})
    required = {"reporterCode", "partnerCode", "cmdCode", "period", "flowCode", "primaryValue"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Input is missing required UN Comtrade columns: {', '.join(missing)}")

    frame["reporterCode"] = frame["reporterCode"].str.replace(r"\.0$", "", regex=True)
    frame["partnerCode"] = frame["partnerCode"].str.replace(r"\.0$", "", regex=True)
    frame["cmdCode"] = frame["cmdCode"].str.replace(r"\.0$", "", regex=True)
    frame["primaryValue"] = pd.to_numeric(frame["primaryValue"], errors="coerce")
    # Partner 0 is a world/aggregate total, not a bilateral country pair.
    bilateral = frame[frame["partnerCode"].notna() & ~frame["partnerCode"].isin(["0", "000"])].copy()

    exports = bilateral[bilateral["flowCode"].eq("X")].rename(
        columns={"reporterCode": "exporterCode", "partnerCode": "importerCode", "primaryValue": "exportValue"}
    )
    imports = bilateral[bilateral["flowCode"].eq("M")].rename(
        columns={"reporterCode": "importerCode", "partnerCode": "exporterCode", "primaryValue": "mirrorImportValue"}
    )
    keys = ["period", "cmdCode", "exporterCode", "importerCode"]
    export_columns = keys + ["exportValue"]
    import_columns = keys + ["mirrorImportValue"]
    if "reporterDesc" in exports.columns:
        export_columns.append("reporterDesc")
    if "partnerDesc" in exports.columns:
        export_columns.append("partnerDesc")
    if "cmdDesc" in exports.columns:
        export_columns.append("cmdDesc")

    merged = exports[export_columns].merge(imports[import_columns], on=keys, how="outer", indicator=True)
    merged["absolute_gap"] = (merged["exportValue"] - merged["mirrorImportValue"]).abs()
    merged["gap_pct_of_mirror_import"] = (merged["exportValue"] - merged["mirrorImportValue"]) / merged["mirrorImportValue"].where(merged["mirrorImportValue"].ne(0)) * 100
    merged["comparison_status"] = merged["_merge"].map({"both": "both reports present", "left_only": "exporter report only", "right_only": "mirror importer report only"})
    merged = merged.drop(columns="_merge").sort_values(keys, kind="stable")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output_path, index=False, encoding="utf-8")
    log(f"Wrote {len(merged)} bilateral comparison rows to {output_path}")
    log("Interpret differences as reporting discrepancies for verification, not evidence of illicit activity.")
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="CSV produced by scripts/comtrade_pull.py")
    parser.add_argument("--output", help="Output path (default: data/processed/mirror_comparison.csv)")
    args = parser.parse_args()
    try:
        run_compare(args.input, args.output)
    except Cancelled:
        return 130
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
