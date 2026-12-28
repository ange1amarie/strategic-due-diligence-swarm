"""Turns the shared record into a page a person can check by hand."""

TITLES = {"lead_strategist": "Lead strategist", "financial_analyst": "Financial analyst",
          "market_analyst": "Market analyst", "risk_analyst": "Risk analyst",
          "web_context": "Market context from the web"}


def _cell(text):
    return str(text).replace("|", "/").replace("\n", " ")


def _source_line(s):
    link = f"[{s.form} filed {s.filing_date}]({s.url})"
    if s.form == "web page":
        age = f", {s.filing_date}" if s.filing_date else ""
        return f'  - "{s.quote}" ([{_cell(s.section)}]({s.url}){age})'
    if s.quote:
        return f'  - "{s.quote}" ({s.section}, passage {s.passage_id}, {link})'
    return f"  - {s.data_field} = {s.value:,}: {link}"


def to_markdown(company, result, origin, cost):
    findings, rejected, runs = result["findings"], result.get("rejected", []), result["runs"]
    figures = [f for f in findings if f.agent == "financial_analyst"]
    lines = [f"# {company}: findings", "",
             "Software demonstration. Not investment advice.", "",
             f"Data from {origin}. AI model cost: ${cost:.4f}.", "",
             "| Agent | Result | Seconds | Detail |", "| --- | --- | ---: | --- |"]
    order = list(TITLES)
    for r in sorted(runs, key=lambda r: order.index(r.agent)):
        lines.append(f"| {TITLES[r.agent]} | {r.status} | {r.seconds} | {_cell(r.detail) or '-'} |")

    if figures:
        lines += ["", f"## Five figures, fiscal year ended {figures[0].period_end}", "",
                  "| Figure | US dollars | Type | Confidence |", "| --- | ---: | --- | --- |"]
        for f in figures:
            value = f"{f.value:,}" if f.status == "found" else "not established"
            lines.append(f"| {f.name} | {value} | {f.kind} | {f.confidence} |")
        lines += ["", "Sources:", ""]
        for f in figures:
            lines.append(f"- {f.name}")
            lines += [_source_line(s) for s in f.sources] or ["  - none"]
            lines += [_source_line(s) + " (earlier filing, different value)" for s in f.earlier_values]

    for agent in ("market_analyst", "risk_analyst", "web_context"):
        found = [f for f in findings if f.agent == agent and f.status == "found"]
        if found:
            lines += ["", f"## {TITLES[agent]}", ""]
            if agent == "web_context":
                lines += ["From web pages, not the filing. Less reliable, and not checked against it.", ""]
            for f in found:
                lines.append(f"- {f.claim} ({f.kind}, {f.confidence} confidence)")
                lines += [_source_line(s) for s in f.sources]

    lines += ["", "## Open points", "",
              "The analysts read selected passages, then searched the rest of the filing for these points. "
              "A point listed here was not found. That does not prove the filing is silent.", ""]
    answered = {f.question for f in findings if f.status == "found" and f.question}
    gaps = [f"- {f.name}: {f.note}" for f in findings if f.name and f.note]
    for label, partly in (("Not answered", False), ("Partly answered", True)):
        gaps += [f"- {label}: {f.question} {f.note}" for f in findings
                 if not f.name and f.status == "missing" and (f.question in answered) == partly]
    gaps += [f"- {TITLES[r.agent]} {'did not run' if r.status == 'not run' else 'failed'}: {_cell(r.detail)}"
             for r in runs if r.status != "ok"]
    lines += gaps or ["- Nothing was flagged."]
    if rejected:
        lines += ["", "## Rejected by the evidence check", "", "These claims are not findings.", ""]
        lines += [f"- {TITLES[r.agent]}: \"{r.claim}\" Rejected because {r.reason}." for r in rejected]
    return "\n".join(lines) + "\n"
