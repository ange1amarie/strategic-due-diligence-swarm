"""Checks a model's claim against the filing. Ordinary code, no AI.

A claim passes only if its quote really appears in the passage it names, and
every number in the claim also appears in that quote.

It does not check numbers written as words, or whether the quote truly supports
the claim. The reviewer agent will cover the second point in a later stage.
"""
import re

from .findings import Finding, Rejected, Source

MIN_QUOTE_LENGTH = 25
NUMBER = re.compile(
    r"(?<![\w.,-])\(?-?\$?\s?(\d[\d,]*(?:\.\d+)?)(?!-[A-Za-z])(?![\w])\)?"
    r"\s*(%|percent|thousand|million|billion|trillion)?", re.I)


def _normalize(text):
    text = text.translate(str.maketrans("\u2018\u2019\u201c\u201d\u2013\u2014\u00a0", "''\"\"-- "))
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"\s+([.,;:%)])", r"\1", text).strip().lower()


def numbers(text):
    """Every number in the text, with its unit, such as ('24.5', 'million')."""
    found = set()
    for value, unit in NUMBER.findall(_normalize(text)):
        value = value.replace(",", "")
        if "." in value:
            value = value.rstrip("0").rstrip(".")
        found.add((value, {"percent": "%"}.get(unit, unit)))
    return found


def _table_numbers(quote, units):
    """In a table stated in thousands, 532,651 may be claimed as 532,651 thousand."""
    if not units:
        return set()
    return {(value, units) for value, unit in numbers(quote) if not unit and "." not in value}


def check(draft, agent, question, filing, shown):
    """Return a Finding if the draft survives, otherwise a Rejected record."""
    def reject(reason):
        return Rejected(agent=agent, claim=draft.claim, reason=reason, question=question,
                        passage_id=draft.passage_id, quote=draft.quote)

    passage = {p.id: p for p in shown}.get(draft.passage_id)
    if passage is None:
        return reject(f"it cites passage {draft.passage_id!r}, which the agent was not given")
    if len(draft.quote.strip()) < MIN_QUOTE_LENGTH:
        return reject("its quote is too short to check")
    if _normalize(draft.quote) not in _normalize(passage.text):
        return reject(f"its quote does not appear in passage {passage.id}")

    # Naming the report's own fiscal year is allowed without quoting it.
    allowed = (numbers(draft.quote) | _table_numbers(draft.quote, passage.units)
               | {(filing.period_end[:4], "")})
    extra = numbers(draft.claim) - allowed
    if extra:
        listed = ", ".join(sorted(f"{v} {u}".strip() for v, u in extra))
        return reject(f"these numbers are not in its quote: {listed}")

    return Finding(
        agent=agent, claim=draft.claim, status="found", kind=draft.kind,
        confidence=draft.confidence, question=question, period_end=filing.period_end,
        sources=[Source(filing_date=filing.filing_date, form=filing.form,
                        accession=filing.accession, url=filing.url, passage_id=passage.id,
                        section=passage.section, quote=draft.quote.strip())])
