"""Download and locally filter OpenSanctions' current default targets CSV.

The filtered output is for source-led context only. A match is not evidence of
arms trafficking. Keep both downloaded files out of the public repository.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests
import os

ROOT = Path(__file__).resolve().parents[1]
URL = "https://data.opensanctions.org/datasets/latest/default/targets.simple.csv"
REGION_CODES = {
    "AL", "BA", "BG", "HR", "ME", "MK", "RS", "RO", "MD", "UA", "GE",
    "BY", "FI", "NO", "EE", "LV", "LT", "PL", "AM", "AZ", "KZ", "RU",
}


def run_filter(*, log=print) -> tuple[Path, Path]:
    data_root = Path(os.environ.get("BALKAN_RESEARCH_HOME", ROOT)).expanduser().resolve()
    raw_dir = data_root / "data" / "raw"
    processed_dir = data_root / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / "opensanctions_targets.simple.csv"
    output_path = processed_dir / "opensanctions_region_targets.csv"

    response = requests.get(URL, timeout=120, stream=True)
    response.raise_for_status()
    with raw_path.open("wb") as handle:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                handle.write(chunk)

    frame = pd.read_csv(raw_path, dtype=str, keep_default_na=False)
    if "countries" not in frame.columns:
        raise SystemExit("The downloaded file has no 'countries' column; review the current export schema before proceeding.")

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
    run_filter()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
