"""Pull a small, documented UN Comtrade annual trade slice.

Without SUBSCRIPTION_KEY, uses the public preview endpoint (max 500 rows/request).
With SUBSCRIPTION_KEY, uses the key-backed final-data endpoint. Never log or commit keys.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

import comtradeapicall as ct
import pandas as pd
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
try:
    from scripts import Cancelled
except ImportError:  # python scripts/comtrade_pull.py
    sys.path.insert(0, str(ROOT))
    from scripts import Cancelled

REPORTERS = {
    "albania": "8",
    "bosnia": "70",
    "bulgaria": "100",
    "croatia": "191",
    "georgia": "268",
    "moldova": "498",
    "montenegro": "499",
    "north_macedonia": "807",
    "romania": "642",
    "serbia": "688",
    "ukraine": "804",
    "belarus": "112",
    "finland": "246",
    "norway": "579",
    "estonia": "233",
    "latvia": "428",
    "lithuania": "440",
    "poland": "616",
    "armenia": "51",
    "azerbaijan": "31",
    "kazakhstan": "398",
    "russia": "643",
}
DEFAULT_REPORTERS = "serbia,bosnia,bulgaria,romania,ukraine,moldova"
DEFAULT_MAX_RECORDS = 100_000
PREVIEW_MAX_RECORDS = 500


def get_data_root() -> Path:
    return Path(os.environ.get("BALKAN_RESEARCH_HOME", ROOT)).expanduser().resolve()


def parse_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def parse_years(value: str) -> list[str]:
    years: list[str] = []
    for part in parse_list(value):
        if ":" in part:
            start_text, end_text = part.split(":", maxsplit=1)
            start, end = int(start_text), int(end_text)
            if start > end:
                raise ValueError(f"Year range runs backwards: {part}")
            years.extend(str(year) for year in range(start, end + 1))
        else:
            years.append(str(int(part)))
    if not years:
        raise ValueError("Provide at least one year.")
    return list(dict.fromkeys(years))


def _stop(should_cancel) -> bool:
    return bool(should_cancel and should_cancel())


def _interruptible_sleep(seconds: float, should_cancel) -> bool:
    """Sleep in short steps so a stop request is noticed before the next call.

    Returns True if the caller should halt.
    """
    if seconds <= 0:
        return _stop(should_cancel)
    deadline = time.monotonic() + seconds
    while True:
        if _stop(should_cancel):
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(0.1, remaining))


def resolve_subscription_key(
    subscription_key: str | None = None, env_file: str | Path | None = None,
) -> tuple[str | None, str]:
    """Resolve a key without printing or persisting it; return its source label too."""
    typed_key = (subscription_key or "").strip()
    if typed_key:
        return typed_key, "entered for this run"
    process_key = (os.getenv("SUBSCRIPTION_KEY") or "").strip()
    if process_key:
        return process_key, "Windows environment"
    path = Path(env_file) if env_file else ROOT / ".env"
    if path.is_file():
        file_key = (dotenv_values(path, interpolate=False).get("SUBSCRIPTION_KEY") or "").strip()
        if file_key:
            return file_key, "selected data folder .env"
    return None, "no key detected"


def _cancelled_manifest_rows(jobs, *, mode: str, max_records: int, pulled_at: str) -> list[dict[str, object]]:
    return [
        {
            "requested_reporter": reporter_name,
            "reporterCode": REPORTERS[reporter_name.lower()],
            "period": period, "cmdCode": commodity, "flowCode": flow,
            "mode": mode, "maxRecords": max_records, "retrieved_at_utc": pulled_at,
            "status": "cancelled", "record_count": 0, "possibly_truncated": False,
            "detail": "Stopped by user before this request",
        }
        for reporter_name, period, commodity, flow in jobs
    ]


def fetch_one(*, key: str | None, period: str, reporter: str, commodity: str, flow: str, max_records: int):
    common = dict(
        typeCode="C",
        freqCode="A",
        clCode="HS",
        period=period,
        reporterCode=reporter,
        cmdCode=commodity,
        flowCode=flow,
        partnerCode=None,
        partner2Code=None,
        customsCode=None,
        motCode=None,
        maxRecords=max_records,
        format_output="JSON",
        aggregateBy=None,
        breakdownMode="classic",
        countOnly=None,
        includeDesc=True,
    )
    if key:
        return ct.getFinalData(subscription_key=key, **common), "key-backed"
    return ct.previewFinalData(**common), "preview"


def run_pull(
    *, years: list[str], reporter_names: list[str], commodity_codes: list[str],
    flows: list[str], sleep_seconds: float = 1.1, output: str | Path | None = None,
    subscription_key: str | None = None, env_file: str | Path | None = None,
    log=print, progress=None, should_cancel=None,
) -> tuple[Path, Path]:
    """Run the pull for both the CLI and desktop UI; return data and manifest paths."""
    unknown = [name for name in reporter_names if name.lower() not in REPORTERS]
    if unknown:
        raise ValueError(f"Unknown reporter name(s): {', '.join(unknown)}")
    if any(flow not in {"X", "M"} for flow in flows):
        raise ValueError("Flow codes must be X (exports) or M (imports).")
    if not commodity_codes or any(not code.isdigit() for code in commodity_codes):
        raise ValueError("Provide numeric HS commodity codes.")
    if not years or not reporter_names or not flows:
        raise ValueError("Select at least one year, reporter, and flow.")

    key, key_source = resolve_subscription_key(subscription_key, env_file)
    max_records = DEFAULT_MAX_RECORDS if key else PREVIEW_MAX_RECORDS
    mode = "key-backed" if key else "public preview"
    log(f"Mode: {mode}; maxRecords={max_records} per request; key source: {key_source}.")
    if key:
        log("Key-backed access is subject to Comtrade key validity and subscription entitlements; reaching the row cap may still mean truncation.")
    else:
        log("Public preview responses are limited and may be incomplete.")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    data_root = get_data_root()
    raw_dir = data_root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_path = Path(output) if output else raw_dir / f"comtrade_{stamp}.csv"
    if not output_path.is_absolute():
        output_path = data_root / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = output_path.with_name(output_path.stem + "_manifest.csv")

    frames: list[pd.DataFrame] = []
    manifest: list[dict[str, object]] = []
    jobs = list(product(reporter_names, years, commodity_codes, flows))
    request_count = len(jobs)
    stopped = False
    for index, (reporter_name, period, commodity, flow) in enumerate(jobs):
        if _stop(should_cancel) or (index > 0 and _interruptible_sleep(sleep_seconds, should_cancel)):
            stopped = True
            pulled_at = datetime.now(timezone.utc).isoformat()
            manifest.extend(_cancelled_manifest_rows(
                jobs[index:], mode=mode, max_records=max_records, pulled_at=pulled_at,
            ))
            log(f"Stopped by user after {index} of {request_count} requests. Saving partial output.")
            break
        completed = index + 1
        reporter_code = REPORTERS[reporter_name.lower()]
        pulled_at = datetime.now(timezone.utc).isoformat()
        row: dict[str, object] = {
            "requested_reporter": reporter_name, "reporterCode": reporter_code,
            "period": period, "cmdCode": commodity, "flowCode": flow,
            "mode": mode, "maxRecords": max_records, "retrieved_at_utc": pulled_at,
        }
        try:
            result, actual_mode = fetch_one(
                key=key, period=period, reporter=reporter_code,
                commodity=commodity, flow=flow, max_records=max_records,
            )
            row["mode"] = actual_mode
            if result is None:
                row.update(status="no_response", record_count=0, possibly_truncated=False, detail="No dataframe returned")
                log(f"[{completed}/{request_count}] No response: {reporter_name} {period} HS {commodity} {flow}")
            else:
                frame = pd.DataFrame(result)
                row["record_count"] = len(frame)
                row["possibly_truncated"] = len(frame) >= max_records
                row["status"] = "ok" if len(frame) else "empty"
                row["detail"] = "At or above requested row cap; completeness is not established" if len(frame) >= max_records else ""
                if not frame.empty:
                    frame["requested_reporter"] = reporter_name
                    frame["retrieval_mode"] = actual_mode
                    frame["retrieved_at_utc"] = pulled_at
                    frames.append(frame)
                log(f"[{completed}/{request_count}] {row['status']}: {reporter_name} {period} HS {commodity} {flow} ({len(frame)} rows)")
        except Cancelled:
            raise
        except Exception as exc:  # avoid logging exception text that could expose a key
            row.update(status="error", record_count=0, possibly_truncated=False, detail=type(exc).__name__)
            log(f"[{completed}/{request_count}] Request failed: {reporter_name} {period} HS {commodity} {flow}: {type(exc).__name__}")
        manifest.append(row)
        if progress:
            progress(completed, request_count)

    if frames:
        pd.concat(frames, ignore_index=True, sort=False).to_csv(output_path, index=False, encoding="utf-8")
    else:
        pd.DataFrame().to_csv(output_path, index=False, encoding="utf-8")
    pd.DataFrame(manifest).to_csv(manifest_path, index=False, encoding="utf-8")
    log(f"Data: {output_path}")
    log(f"Manifest: {manifest_path}")
    if stopped:
        raise Cancelled()
    return output_path, manifest_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", default="2022", help="Comma-separated years or inclusive ranges, e.g. 2022 or 2014:2024")
    parser.add_argument("--reporters", default=DEFAULT_REPORTERS, help="Comma-separated reporter keys from the REPORTERS mapping")
    parser.add_argument("--commodities", default="9306", help="Comma-separated HS headings; queried separately")
    parser.add_argument("--flows", default="X,M", help="Trade flow codes: X exports, M imports")
    parser.add_argument("--sleep", type=float, default=1.1, help="Seconds between API requests")
    parser.add_argument("--output", help="Output CSV path (default: timestamped file in data/raw)")
    args = parser.parse_args()
    try:
        years = parse_years(args.years)
        run_pull(years=years, reporter_names=parse_list(args.reporters),
                 commodity_codes=parse_list(args.commodities), flows=parse_list(args.flows),
                 sleep_seconds=args.sleep, output=args.output)
    except Cancelled:
        return 130
    except ValueError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


