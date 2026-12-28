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


TABLE_SIZE = 5_000                   # a table is kept whole up to this length
UNITS = re.compile(r"\bin (thousands|millions|billions)\b", re.I)


@dataclass
class Passage:
    id: str
    section: str
    text: str
    units: str = ""                  # "thousand" if its table is stated in thousands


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
        self.lines, self.current, self.skipping, self.tables = [], [], 0, 0

    def _end_line(self):
        # Angle brackets are swapped so filing text cannot imitate our prompt tags.
        line = "".join(self.current).replace("<", "\u2039").replace(">", "\u203a")
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            self.lines.append((line, self.tables > 0))
        self.current = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skipping += 1
        elif tag in BLOCKS:
            self._end_line()
            self.tables += tag == "table"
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
            if tag == "table":
                self.tables = max(0, self.tables - 1)

    def handle_data(self, data):
        if not self.skipping:
            self.current.append(data)


def _is_table_row(line, in_table):
    # Filings also use tables to lay out bullet points. Real rows hold short cells or figures.
    return in_table and not line.startswith("\u2022") and len(line) < 400


def _is_subheading(line, table_row):
    return (not table_row and 3 < len(line) < 80 and line[0].isupper()
            and not re.search(r"[.:;,]$|\d{4}|table of contents|^\(|^F-\d", line, re.I))


def to_passages(html):
    reader = _Reader()
    reader.feed(html)
    reader.close()
    reader._end_line()

    passages, buffer = [], []
    section, subheading, units, table_units = "Front matter", "", "", ""

    def flush():
        nonlocal table_units
        if buffer:
            label = f"{section}: {subheading}" if subheading else section
            passages.append(Passage(f"P{len(passages) + 1:04d}", label, " ".join(buffer), table_units))
            buffer.clear()
        table_units = ""

    was_table = False
    for line, in_table in reader.lines:
        if re.fullmatch(r"(F-)?\d{1,3}|table of contents", line, re.I) and not in_table:
            continue                 # page furniture
        row = _is_table_row(line, in_table)
        item, note = ITEM.match(line), NOTE.match(line)
        if (item or note) and len(line) < 120:
            flush()
            section = f"Item {item.group(1).upper()}" if item else f"Note {note.group(1)}"
            subheading = units = ""
        elif _is_subheading(line, row):
            flush()
            subheading, units = line, ""
        elif row and not was_table and buffer:
            # Start a passage with the table, keeping the sentence that introduces it.
            introduction = buffer.pop() if len(buffer[-1]) < 600 else ""
            flush()
            if introduction:
                buffer.append(introduction)
        elif was_table and not row:
            flush()
            units = ""

        stated = UNITS.search(line)
        if stated:
            units = stated.group(1).lower().rstrip("s")
        limit = TABLE_SIZE if row else PASSAGE_SIZE
        if buffer and sum(map(len, buffer)) + len(line) > limit:
            flush()
        buffer.append(line)
        if row:
            table_units = units
        was_table = row
    flush()
    return passages


COMMON = set("""a about above after all also and any are because been but can does each for from had has
have how into its may more much not only other our over same such than that the their them there these they
this those through under was were what when where which who will with would company companies passage
passages given give gives provided shown stated""".split())


def _words(text):
    """Meaningful words, with simple endings removed so "increases" matches "increased"."""
    found = []
    for word in re.findall(r"[a-z]{3,}", text.lower()):
        if word not in COMMON:
            found.append(re.sub(r"(ing|ed|es|s|e)$", "", word) if len(word) > 4 else word)
    return found


def select(passages, query, max_characters):
    """Pick the passages that best match the query, in filing order."""
    wanted = set(_words(query))
    # Subheadings count too: "Americas Sales" may appear only in the heading.
    counts = [Counter(_words(f"{p.section} {p.section} {p.text}")) for p in passages]
    seen_in = Counter(w for c in counts for w in c if w in wanted)
    total = len(passages)

    def score(i):
        length = 1 + sum(counts[i].values()) / 150
        return sum(math.log(1 + total / seen_in[w]) * counts[i][w] / (counts[i][w] + length)
                   for w in wanted if counts[i][w])

    chosen, used = [], 0
    for i in sorted(range(total), key=score, reverse=True):
        if score(i) == 0:
            break
        if used + len(passages[i].text) > max_characters:
            continue                 # too long to fit, but a shorter one may
        chosen.append(i)
        used += len(passages[i].text)
    return [passages[i] for i in sorted(chosen)]


def select_for(passages, queries, max_characters):
    """Give each query an equal share of the space, then combine the results."""
    share = max_characters // len(queries)
    chosen = {p.id for query in queries for p in select(passages, query, share)}
    return [p for p in passages if p.id in chosen]
