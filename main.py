"""Run the team on one company.

  python3 main.py WDFC --offline
"""
import argparse
import json
import sys
import time
import urllib.error
from dataclasses import asdict
from datetime import datetime, timezone

from swarm import agents, config, graph, report, sec
from swarm.model import Budget, Claude


def run(ticker, brief=agents.DEFAULT_BRIEF, offline=False, model=None):
    started = time.monotonic()
    budget = model.budget if model else Budget(config.MAX_COST_PER_RUN)
    model = model or Claude(budget)
    facts, origin = sec.load_company(ticker, offline)
    try:
        filing = sec.load_annual_report(facts, offline)
    except (LookupError, OSError) as error:
        print(f"Warning: the annual report could not be loaded ({error}).", file=sys.stderr)
        filing = None    # the financial analyst can still work

    result = graph.build(model).invoke({"brief": brief, "facts": facts, "filing": filing})
    page = report.to_markdown(facts["entityName"], result, origin, budget.spent)

    now = datetime.now(timezone.utc)
    folder = config.RUNS_DIR / f"{now:%Y%m%dT%H%M%S%f}-{ticker.upper()}"
    folder.mkdir(parents=True)

    def save(name, data):
        (folder / name).write_text(json.dumps(data, indent=2), encoding="utf-8")

    (folder / "report.md").write_text(page, encoding="utf-8")
    save("findings.json", {"questions": result.get("questions", {}),
                           "findings": [asdict(f) for f in result["findings"]],
                           "rejected": [asdict(r) for r in result.get("rejected", [])]})
    save("log.json", {
        "time": now.isoformat(), "company": facts["entityName"], "brief": brief, "data": origin,
        "agents": [asdict(r) for r in result["runs"]],
        "sources": sorted({s.url for f in result["findings"] for s in f.sources}),
        "seconds": round(time.monotonic() - started, 2),
        "model": config.MODEL if budget.calls else None, "model_calls": budget.calls,
        "model_cost_usd": round(budget.spent, 4), "cost_limit_usd": budget.limit})
    return page, folder, result


def main():
    parser = argparse.ArgumentParser(description="Sourced findings on one US public company.")
    parser.add_argument("ticker", help="stock ticker, for example WDFC")
    parser.add_argument("--brief", default=agents.DEFAULT_BRIEF, help="one line on what you want to know")
    parser.add_argument("--offline", action="store_true", help="use the SEC data saved in this repository")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")   # filings use characters some consoles reject
    try:
        page, folder, result = run(args.ticker, args.brief, args.offline)
    except (LookupError, RuntimeError, urllib.error.URLError) as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    print(page)
    print(f"Saved to {folder.relative_to(config.ROOT)}")
    return 0 if all(r.status == "ok" for r in result["runs"]) else 2


if __name__ == "__main__":
    sys.exit(main())
