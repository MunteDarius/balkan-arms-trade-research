"""Download and locally filter OpenSanctions' current default targets CSV.

The filtered output is for source-led context only. A match is not evidence of
arms trafficking. Keep both downloaded files out of the public repository.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
try:
    from scripts import Cancelled
except ImportError:
    sys.path.insert(0, str(ROOT))
    from scripts import Cancelled
URL = "https://data.opensanctions.org/datasets/latest/default/targets.simple.csv"
REGION_CODES = {
    "AL", "BA", "BG", "HR", "ME", "MK", "RS", "RO", "MD", "UA", "GE",
    "BY", "FI", "NO", "EE", "LV", "LT", "PL", "AM", "AZ", "KZ", "RU",
}


def run_filter(*, log=print, should_cancel=None) -> tuple[Path, Path]:
    data_root = Path(os.environ.get("BALKAN_RESEARCH_HOME", ROOT)).expanduser().resolve()
    raw_dir = data_root / "data" / "raw"
    processed_dir = data_root / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / "opensanctions_targets.simple.csv"
    output_path = processed_dir / "opensanctions_region_targets.csv"

    if should_cancel and should_cancel():
        raise Cancelled()
    response = requests.get(URL, timeout=120, stream=True)
    partial_path = raw_path.with_name(raw_path.name + ".partial")
    try:
        response.raise_for_status()
        with partial_path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if should_cancel and should_cancel():
                    raise Cancelled()
                if chunk:
                    handle.write(chunk)
        partial_path.replace(raw_path)
    except Cancelled:
        partial_path.unlink(missing_ok=True)
        log("Stopped by user. The previous local copy was left unchanged.")
        raise
    finally:
        response.close()

    frame = pd.read_csv(raw_path, dtype=str, keep_default_na=False)
    if "countries" not in frame.columns:
        raise ValueError("The downloaded file has no 'countries' column; review the current export schema before proceeding.")

    wanted_columns = [column for column in ["id", "name", "schema", "countries", "sanctions", "dataset", "last_seen", "last_change"] if column in frame.columns]
    # OpenSanctions' simplified CSV uses semicolons for multi-value fields.
    pattern = r"(?:^|;)\s*(?:" + "|".join(sorted(REGION_CODES)) + r")\s*(?:;|$)"
    mask = frame["countries"].str.upper().str.contains(pattern, regex=True, na=False)
    selected = frame.loc[mask, wanted_columns].copy()
    selected.to_csv(output_path, index=False, encoding="utf-8")
    log(f"Downloaded source: {raw_path}")
    log(f"Matched {len(selected)} rows by country-code field: {output_path}")
    log("This broad list includes sanctions/PEP targets and other risk-associated entities; it does not imply any arms-trafficking connection.")
    return raw_path, output_path


def main() -> int:
    try:
        run_filter()
    except Cancelled:
        return 130
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
