# Strategic Due Diligence Swarm

**Status: in development. This repository does not contain any code yet.**

This project is a plan for a team of AI agents that reads a US public company's SEC filings and drafts a two-page first-screen memo. The memo is meant to help an investor answer two questions: is this business worth more time, and what would we need to find out?

The intended readers are private equity and corporate development teams. The project is also a portfolio piece.

## What is here today

| File | Contents |
| --- | --- |
| `README.md` | This description and the roadmap |
| `LICENSE` | The MIT License |

There is no software to install or run, no sample memo, and no test results.

## Setup

No setup is needed, because there is nothing to run. To get a copy of the two files above:

```bash
git clone https://github.com/ange1amarie/strategic-due-diligence-swarm.git
```

## Roadmap

Everything in this section is planned. None of it has been built.

### Build stages

1. **One trusted slice.** A financial analyst agent collects five figures for one company, each with its source. The stage is complete when all five match the filing in a check by hand.
2. **The swarm.** Lead strategist, market analyst, and risk analyst agents join, and all agents share one record of findings.
3. **Checks and approval.** Code compares figures with their sources, a reviewer agent challenges weak claims, and the run pauses for a person to approve the findings.
4. **Memo and tests.** A memo writer agent drafts the memo from approved findings. The system runs on 20 test cases across three companies, alongside a single-agent version for comparison.
5. **Release.** The repository gains setup instructions, a sample memo, a case study, and a demo video.

### Planned agents

| Agent | Planned job |
| --- | --- |
| Lead strategist | Turn the brief into specific questions and assign them |
| Financial analyst | Revenue, margins, cash flow, and debt |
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

- Code, not the AI model, will fetch figures and do the calculations.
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
