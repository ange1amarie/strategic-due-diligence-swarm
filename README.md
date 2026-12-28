# Strategic Due Diligence Swarm

**Status: in development. Four of six planned agents have a first version. Two live runs are recorded in the [test log](docs/test-log.md), including what went wrong. There is no memo yet.**

The goal is a team of AI agents that reads a US public company's SEC filings and drafts a two-page first-screen memo. The memo is meant to help an investor answer two questions: is this business worth more time, and what would we need to find out?

The intended readers are private equity and corporate development teams. The project is also a portfolio piece.

## What works today

Four agents share one record of findings about a US public company:

| Agent | What it does now | Uses AI |
| --- | --- | --- |
| Lead strategist | Adds questions for this company and brief to a standard list | Yes |
| Financial analyst | Collects revenue, gross profit, operating income, operating cash flow, and total debt from SEC data | No |
| Market analyst | Answers its questions from the annual report | Yes |
| Risk analyst | Answers its questions from the annual report | Yes |

A separate step searches the web for market context. LangGraph runs it in parallel with the three analysts. If one part fails, the others finish and the report names the failure.

**Evidence check.** Code tests every AI finding from the filing before it enters the record. The finding must quote a passage from the filing, the quote must appear there, and every number in the claim must appear in the quote. Claims that fail are listed separately with the reason. Web statements need a source attached by the search tool, and their numbers must appear in the cited text. They are shown apart from the filing evidence.

**Cost limit.** A run will not make an AI call that could take it past $1.00. The limit and the model name are set in `swarm/config.py`.

### Known limits

- The AI agents have had two live runs, both on WD-40. Changes made after the second run have been tested only with a stand-in for Claude.
- An unsupported cause passed the evidence check in the first run. The test log explains it.
- The evidence check does not cover numbers written as words. It also cannot tell whether a genuine quote truly supports the claim.
- The analysts read selected passages, then take a second look for points left open. They can still miss something in the filing.
- The financial analyst was run with live SEC data for WD-40, Sabre, and Cirrus Logic on December 28, 2026. Only WD-40's figures were checked by hand.
- Sabre's gross profit is not established. Its operating cash flow covers continuing operations only. Cirrus Logic's total debt rests on its credit line balance alone. The report flags all three.

## Setup

You need Python 3.10 or later.

```bash
git clone https://github.com/ange1amarie/strategic-due-diligence-swarm.git
cd strategic-due-diligence-swarm
pip install -r requirements.txt
```

Run the demo on saved WD-40 data:

```bash
python3 main.py WDFC --offline
```

Without an Anthropic API key, the demo returns the five figures and reports that the AI agents did not run. To run them, set a key first. API use is billed to your account.

```bash
export ANTHROPIC_API_KEY="your key"
```

In Windows PowerShell, use `$env:ANTHROPIC_API_KEY = "your key"`, and type `py` in place of `python3`.

To use current SEC data, tell the SEC who you are and leave out `--offline`:

```bash
export SEC_USER_AGENT="Your Name you@example.com"
python3 main.py WDFC --brief "Is this business too dependent on one product?"
```

Run the tests, which need no key and cost nothing:

```bash
python3 -m unittest
```

Each run saves a report, the findings, and a log in the `runs` folder.

## Roadmap

Everything in this section is planned, except where it says otherwise.

### Build stages

1. **One trusted slice (complete).** The financial analyst collects five figures for one company, each with its source. All five were checked by hand against the WD-40 filing.
2. **The swarm (built, with two live runs).** Lead strategist, market analyst, and risk analyst agents join, and all agents share one record of findings.
3. **Checks and approval.** Code compares figures with their sources, a reviewer agent challenges weak claims, and the run pauses for a person to approve the findings.
4. **Memo and tests.** A memo writer agent drafts the memo from approved findings. The system runs on 20 test cases across three companies, alongside a single-agent version for comparison.
5. **Release.** The repository gains a sample memo, a case study, and a demo video.

### Planned agents

| Agent | Planned job |
| --- | --- |
| Lead strategist (first version built) | Turn the brief into specific questions and assign them |
| Financial analyst (first version built) | Revenue, margins, cash flow, and debt |
| Market analyst (first version built) | Customers, competitors, and demand |
| Risk analyst (first version built) | Customer concentration, litigation, debt terms, and dependence on key people |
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
- Each finding records its source, filing date, and confidence level. This is in place.
- A figure that does not match its source will stop the memo.
- The memo will say so when evidence is missing.
- Test results will be published, including failures.

### Planned tools

- Python
- LangGraph, to coordinate the agents
- Claude, for all AI model calls
- SEC EDGAR, as the main data source
- Claude's web search, for market context only

### Out of scope for version 1

Web scraping, Crunchbase, private company data, valuation models, SWOT analysis, dashboards, and user logins.

## Disclaimer

This project is intended as a software demonstration. Nothing in this repository is investment advice.

## License

MIT. See [LICENSE](LICENSE).
