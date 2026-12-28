"""The shared record that every agent writes to."""
from dataclasses import dataclass, field


@dataclass
class Source:
    """Where a finding came from: an SEC data field, or a passage in a filing."""
    filing_date: str
    form: str
    accession: str
    url: str
    data_field: str = ""
    value: int | None = None
    passage_id: str = ""
    section: str = ""
    quote: str = ""


@dataclass
class Finding:
    agent: str
    claim: str
    status: str                      # "found" or "missing"
    kind: str = "reported fact"      # or "calculation" or "judgment"
    confidence: str = "none"         # high, medium, low, or none
    question: str = ""
    name: str = ""                   # set for the five figures
    value: int | None = None         # US dollars, set for the five figures
    period_end: str = ""
    sources: list[Source] = field(default_factory=list)
    earlier_values: list[Source] = field(default_factory=list)
    note: str = ""


@dataclass
class Rejected:
    """A claim that failed the evidence check. Kept so a person can see it."""
    agent: str
    claim: str
    reason: str
    question: str = ""
    passage_id: str = ""
    quote: str = ""


@dataclass
class AgentRun:
    agent: str
    status: str                      # "ok", "failed", or "not run"
    seconds: float = 0.0
    detail: str = ""
