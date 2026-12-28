"""Financial analyst, first version: five annual figures, each with its source.

There is no AI model in this step. Code selects every figure, so none can come
from a model's memory.

SEC records carry an "fy" field. It is the year of the *filing*, not of the
figure: a 2026 report labels its 2025 comparison column fy=2026 too. This module
therefore selects by period dates and never reads "fy".
"""
from datetime import date

from .findings import Finding, Source
from .sec import filing_url

ANNUAL_FORMS = {"10-K", "10-K/A"}

# Each figure is the sum of its parts. Each part lists equivalent data fields.
FIGURES = {
    "Revenue": [["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"]],
    "Gross profit": [["GrossProfit"]],
    "Operating income": [["OperatingIncomeLoss"]],
    "Operating cash flow": [["NetCashProvidedByUsedInOperatingActivities"]],
    "Total debt": [["DebtCurrent"], ["LongTermDebtNoncurrent"]],
}


def _is_annual(record):
    if record.get("form") not in ANNUAL_FORMS:
        return False
    if "start" not in record:        # a balance on one date, such as debt
        return True
    days = (date.fromisoformat(record["end"]) - date.fromisoformat(record["start"])).days
    return 350 <= days <= 380        # allows 52-week and 53-week years


def _annual_records(facts, tag):
    concept = facts["facts"].get("us-gaap", {}).get(tag, {})
    return [r for r in concept.get("units", {}).get("USD", []) if _is_annual(r)]


def latest_year_end(facts):
    """The most recent full year in any annual income or cash flow figure."""
    ends = [
        r["end"]
        for parts in FIGURES.values() for tags in parts for tag in tags
        for r in _annual_records(facts, tag) if "start" in r
    ]
    if not ends:
        raise LookupError("No annual (10-K) figures found for this company.")
    return max(ends)


def _source(facts, tag, record):
    return Source(
        data_field=f"us-gaap:{tag}", value=record["val"], filing_date=record["filed"],
        form=record["form"], accession=record["accn"],
        url=filing_url(int(facts["cik"]), record["accn"]),
    )


def _find_part(facts, tags, year_end):
    """Return (current source, earlier differing sources, problem)."""
    current, earlier = [], []
    for tag in tags:
        records = [r for r in _annual_records(facts, tag) if r["end"] == year_end]
        if not records:
            continue
        newest = max(r["filed"] for r in records)
        latest = [r for r in records if r["filed"] == newest]
        if len({r["val"] for r in latest}) > 1:
            return None, [], f"{tag} has two different values in the same filing"
        current.append(_source(facts, tag, latest[0]))
        for r in records:
            if r["val"] != latest[0]["val"]:
                earlier.append(_source(facts, tag, r))
    if not current:
        return None, [], f"no annual value under {' or '.join(tags)}"
    if len({s.value for s in current}) > 1:
        both = "; ".join(f"{s.data_field} = {s.value:,}" for s in current)
        return None, [], f"data fields disagree: {both}"
    return current[0], earlier, ""


def analyze(facts, year_end=None):
    """Return five findings. A figure that cannot be sourced is marked missing."""
    year_end = year_end or latest_year_end(facts)
    findings = []
    for name, parts in FIGURES.items():
        sources, earlier, problems = [], [], []
        for tags in parts:
            source, changed, problem = _find_part(facts, tags, year_end)
            if problem:
                problems.append(problem)
            else:
                sources.append(source)
                earlier += changed
        if problems:
            # A missing part is never treated as zero.
            findings.append(Finding(name, year_end, "missing", sources=sources,
                                    note="; ".join(problems)))
            continue
        notes = []
        if earlier:
            notes.append("an earlier filing gave a different value")
        if len({s.accession for s in sources}) > 1:
            notes.append("the parts come from different filings")
        findings.append(Finding(
            name, year_end, "found", value=sum(s.value for s in sources),
            kind="calculation" if len(parts) > 1 else "reported fact",
            confidence="medium" if notes else "high",
            sources=sources, earlier_values=earlier, note="; ".join(notes),
        ))
    return findings
