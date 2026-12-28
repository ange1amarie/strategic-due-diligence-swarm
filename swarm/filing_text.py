"""Splits a filing into numbered passages, so a finding can point to one."""
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from html.parser import HTMLParser

BLOCKS = {"p", "div", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "br", "table"}
SKIP = {"script", "style", "ix:header", "title"}
ITEM = re.compile(r"^item\s+(\d{1,2}[abc]?)\s*[.:\-\u2013\u2014]?\s*(.{0,80})", re.I)
NOTE = re.compile(r"^note\s+(\d{1,2})\s*[.:\-\u2013\u2014]", re.I)
PASSAGE_SIZE = 1_000


@dataclass
class Passage:
    id: str
    section: str
    text: str


@dataclass
class Filing:
    company: str
    form: str
    accession: str
    filing_date: str
    period_end: str
    url: str
    passages: list[Passage]

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(**{**data, "passages": [Passage(**p) for p in data["passages"]]})


class _Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.current, self.skipping = [], [], 0

    def _end_line(self):
        # Angle brackets are swapped so filing text cannot imitate our prompt tags.
        line = "".join(self.current).replace("<", "\u2039").replace(">", "\u203a")
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            self.lines.append(line)
        self.current = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skipping += 1
        elif tag in BLOCKS:
            self._end_line()
        elif tag in {"td", "th"}:
            self.current.append(" ")

    def handle_startendtag(self, tag, attrs):
        if tag in BLOCKS:
            self._end_line()

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skipping = max(0, self.skipping - 1)
        elif tag in BLOCKS:
            self._end_line()

    def handle_data(self, data):
        if not self.skipping:
            self.current.append(data)


def to_passages(html):
    reader = _Reader()
    reader.feed(html)
    reader.close()
    reader._end_line()

    passages, buffer, section = [], [], "Front matter"

    def flush():
        if buffer:
            passages.append(Passage(f"P{len(passages) + 1:04d}", section, " ".join(buffer)))
            buffer.clear()

    for line in reader.lines:
        heading = ITEM.match(line)
        if heading and len(line) < 120:
            flush()
            section = f"Item {heading.group(1).upper()}"
        elif (note := NOTE.match(line)) and len(line) < 120:
            flush()
            section = f"Note {note.group(1)}"
        if buffer and sum(map(len, buffer)) + len(line) > PASSAGE_SIZE:
            flush()
        buffer.append(line)
    flush()
    return passages


def _words(text):
    return re.findall(r"[a-z]{3,}", text.lower())


def select(passages, query, max_characters):
    """Pick the passages that best match the query, in filing order."""
    wanted = set(_words(query))
    counts = [Counter(_words(p.text)) for p in passages]
    seen_in = Counter(w for c in counts for w in c if w in wanted)
    total = len(passages)

    def score(i):
        length = 1 + sum(counts[i].values()) / 150
        return sum(math.log(1 + total / seen_in[w]) * counts[i][w] / (counts[i][w] + length)
                   for w in wanted if counts[i][w])

    chosen, used = [], 0
    for i in sorted(range(total), key=score, reverse=True):
        if score(i) == 0 or used + len(passages[i].text) > max_characters:
            break
        chosen.append(i)
        used += len(passages[i].text)
    return [passages[i] for i in sorted(chosen)]
