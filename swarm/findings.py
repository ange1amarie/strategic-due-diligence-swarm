"""The record that every agent writes to."""
from dataclasses import dataclass, field


@dataclass
class Source:
    data_field: str
    value: int
    filing_date: str
    form: str
    accession: str
    url: str


@dataclass
class Finding:
    name: str
    period_end: str
    status: str                      # "found" or "missing"
    value: int | None = None         # US dollars
    kind: str = "reported fact"      # or "calculation"
    confidence: str = "none"         # high, medium, or none
    sources: list[Source] = field(default_factory=list)
    earlier_values: list[Source] = field(default_factory=list)
    note: str = ""

    @property
    def claim(self):
        if self.status == "missing":
            return f"{self.name} could not be established for the year ended {self.period_end}."
        return f"{self.name} was ${self.value:,} for the year ended {self.period_end}."
