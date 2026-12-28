"""Turns findings into a page a person can check by hand."""


def to_markdown(company, findings, origin):
    lines = [
        f"# {company}: five figures",
        "",
        "Software demonstration. Not investment advice.",
        "",
        f"Fiscal year ended {findings[0].period_end}. Data from {origin}.",
        "",
        "| Figure | US dollars | Type | Confidence | Filed |",
        "| --- | ---: | --- | --- | --- |",
    ]
    for f in findings:
        value = f"{f.value:,}" if f.status == "found" else "not established"
        filed = ", ".join(sorted({s.filing_date for s in f.sources})) or "-"
        lines.append(f"| {f.name} | {value} | {f.kind} | {f.confidence} | {filed} |")

    lines += ["", "## Sources"]
    for f in findings:
        lines += ["", f"**{f.name}**"]
        lines += [f"- {s.data_field} = {s.value:,}: [{s.form} filed {s.filing_date}]({s.url})"
                  for s in f.sources] or ["- none"]
        lines += [f"- Earlier filing said {s.data_field} = {s.value:,}: "
                  f"[{s.form} filed {s.filing_date}]({s.url})" for s in f.earlier_values]

    lines += ["", "## Could not be verified", ""]
    lines += [f"- {f.name}: {f.note}" for f in findings if f.note] or ["- Nothing was flagged."]
    return "\n".join(lines) + "\n"
