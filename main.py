"""Run the financial analyst on one company.

  python3 main.py WDFC --offline
"""
import argparse
import json
import sys
import time
import urllib.error
from dataclasses import asdict
from datetime import datetime, timezone

from swarm import config, financial_analyst, report, sec


def run(ticker, offline):
    started = time.monotonic()
    facts, origin = sec.load_company(ticker, offline)
    findings = financial_analyst.analyze(facts)
    page = report.to_markdown(facts["entityName"], findings, origin)

    now = datetime.now(timezone.utc)
    folder = config.RUNS_DIR / f"{now:%Y%m%dT%H%M%S%f}-{ticker.upper()}"
    folder.mkdir(parents=True)
    (folder / "report.md").write_text(page, encoding="utf-8")
    (folder / "findings.json").write_text(
        json.dumps([{"claim": f.claim, **asdict(f)} for f in findings], indent=2), encoding="utf-8")
    (folder / "log.json").write_text(json.dumps({
        "time": now.isoformat(), "company": facts["entityName"],
        "agents": ["financial_analyst"], "data": origin,
        "filings": sorted({s.url for f in findings for s in f.sources}),
        "seconds": round(time.monotonic() - started, 3),
        "model_calls": 0, "model_cost_usd": 0,
    }, indent=2), encoding="utf-8")
    return page, folder, findings


def main():
    parser = argparse.ArgumentParser(description="Five sourced figures for one US public company.")
    parser.add_argument("ticker", help="stock ticker, for example WDFC")
    parser.add_argument("--offline", action="store_true", help="use the SEC data saved in this repository")
    args = parser.parse_args()
    try:
        page, folder, findings = run(args.ticker, args.offline)
    except (LookupError, RuntimeError, urllib.error.URLError) as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    print(page)
    print(f"Saved to {folder.relative_to(config.ROOT)}")
    return 0 if all(f.status == "found" for f in findings) else 2


if __name__ == "__main__":
    sys.exit(main())
