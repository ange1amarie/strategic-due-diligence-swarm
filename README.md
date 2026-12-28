# Strategic Due Diligence Swarm

**Status: in development. One of six planned agents has a first version. There is no memo yet.**

The goal is a team of AI agents that reads a US public company's SEC filings and drafts a two-page first-screen memo. The memo is meant to help an investor answer two questions: is this business worth more time, and what would we need to find out?

The intended readers are private equity and corporate development teams. The project is also a portfolio piece.

## What works today

A first version of the financial analyst collects five annual figures for one company: revenue, gross profit, operating income, operating cash flow, and total debt. Each figure comes with its SEC data field, filing date, and a link to the filing.

This version is ordinary code. It does not call an AI model.

- It selects the latest full fiscal year by date, including years that do not end in December.
- If a later filing changed a figure, it shows both values.
- If a figure cannot be sourced, it says so. It does not guess or use zero.

### Known limits

- WD-40 Company is the only one with all five figures established, for its fiscal year ended August 31, 2026.
- Two other companies were tried with live SEC data on December 28, 2026. For Sabre, gross profit and operating cash flow were not established. For Cirrus Logic, total debt was not established.
- Companies that report revenue or debt under other data fields will show those figures as not established.

## Setup

You need Python 3.10 or later. There is nothing else to install.

```bash
git clone https://github.com/ange1amarie/strategic-due-diligence-swarm.git
cd strategic-due-diligence-swarm
```

Run the demo on saved WD-40 data, with no internet connection:

```bash
python3 main.py WDFC --offline
```

Run the tests:

```bash
python3 -m unittest
```

To download current data, tell the SEC who you are. No API key is needed.

```bash
export SEC_USER_AGENT="Your Name you@example.com"
python3 main.py WDFC
```

Each run saves a report, the findings, and a log in the `runs` folder.

## Roadmap

Everything in this section is planned, except where it says otherwise.

### Build stages

1. **One trusted slice (complete).** The financial analyst collects five figures for one company, each with its source. All five were checked by hand against the WD-40 filing.
2. **The swarm.** Lead strategist, market analyst, and risk analyst agents join, and all agents share one record of findings.
3. **Checks and approval.** Code compares figures with their sources, a reviewer agent challenges weak claims, and the run pauses for a person to approve the findings.
4. **Memo and tests.** A memo writer agent drafts the memo from approved findings. The system runs on 20 test cases across three companies, alongside a single-agent version for comparison.
5. **Release.** The repository gains a sample memo, a case study, and a demo video.

### Planned agents

| Agent | Planned job |
| --- | --- |
| Lead strategist | Turn the brief into specific questions and assign them |
| Financial analyst (first version built) | Revenue, margins, cash flow, and debt |
| Market analyst | Customers, competitors, and demand |
| Risk analyst | Customer concentration, litigation, debt terms, and dependence on key people |
| Reviewer | Find unsupported claims, contradictions, and missing evidence |
| Memo writer | Write the memo from approved findings, adding no new facts |

### Planned memo

- A verdict (pursue, pass, or needs more evidence) and the main reason for it
- The business in three sentences
- Five years of revenue, margins, cash flow, and debt
- Three reasons to continue and three reasons to stop
- What could not be verified
- The first ten questions to ask management

### Design rules

- Code, not the AI model, fetches figures and does the calculations. This is in place for the five figures above.
- Each finding will record its source, filing date, and confidence level.
- A figure that does not match its source will stop the memo.
- The memo will say so when evidence is missing.
- Test results will be published, including failures.

### Planned tools

- Python
- LangGraph, to coordinate the agents
- Claude, for all AI model calls
- SEC EDGAR, as the main data source
- One web search service, for market context only

### Out of scope for version 1

Web scraping, Crunchbase, private company data, valuation models, SWOT analysis, dashboards, and user logins.

## Disclaimer

This project is intended as a software demonstration. Nothing in this repository is investment advice.

## License

MIT. See [LICENSE](LICENSE).
