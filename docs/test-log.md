# Test log

Real results, including failures.

## Run 1: WD-40 Company, December 28, 2026

First run with a live model (Claude Sonnet 5.6), on the 10-K filed October 26, 2026.

| Measure | Result |
| --- | --- |
| Time | 46 seconds |
| Cost | $0.22 |
| Agents that finished | 4 of 4 |
| Findings from the AI agents | 18 |
| Quotes found in the filing | 18 of 18 |
| Claims rejected by the evidence check | 2 |

The findings were then reviewed against the filing by Claude, the AI assistant used to build this project. No person has independently reviewed them yet.

**What went wrong**

1. *Two true claims were rejected.* Both came from tables stated in thousands, and the check did not understand table units. One was the main product's net sales: $532,651 thousand of $687,993 thousand, or 77 percent. The other gave the size and due dates of two series of notes.
2. *One unsupported claim passed.* The market analyst credited "cost relief" for a steady gross margin. The filing says higher selling prices were offset by higher raw material and component costs. The quote was a results table that gave no cause.
3. *The report said nothing was left open.* A question counted as answered if any part of it was.
4. *A major fact was missed.* Oil-related costs cut fourth-quarter gross margin by 370 basis points from a year earlier.
5. *Some quotes did not show which region they covered.*

**What changed**

- The evidence check reads table units. Both rejected claims are now tests.
- Standard questions are asked in every run. The lead strategist adds to them.
- Each question asks one thing, and partly answered questions are listed as open.
- Passages carry their subheadings, and tables are kept whole.
- Analysts are told to state a cause only if the quote gives it. Code does not enforce this. The planned reviewer agent will check it.

Run 2 tested these changes.

## Run 2: WD-40 Company, December 28, 2026

Same filing and model, after the changes above. This run also added a web search step.

| Measure | Result |
| --- | --- |
| Time | 42 seconds |
| Cost | $0.36 |
| Steps that finished | 5 of 5 |
| Findings from the filing | 27 |
| Quotes found in the filing | 27 of 27 |
| Claims rejected by the evidence check | 0 |
| Open points listed | 15 |

The review was again done by Claude, not by an independent person.

**What improved**

- The report now includes the main product's net sales, the debt due dates, and the fourth-quarter margin hit. Run 1 missed all three.
- No claim from the filing was found to go beyond its quote.
- The market analyst noticed that the filing's own margin table does not add up. It lists +80 and -80 basis points to explain a 20 point rise.

**What went wrong**

1. *Three points were listed as missing but are in the filing.* They are the reason U.S. sales grew, the reasons operating expenses rose, and the $10.2 million of currency forward contracts. The analysts had not been shown those passages.
2. *The web section was poor.* All five statements were cut off at the start, because the program did not rejoin sentences the API had split. Four of the five came from WD-40's own reports or calls, not from outside sources. The fifth came from a page selling a market research report.

**What changed**

- When a question is left open, the analyst searches the unread part of the filing and gets a second look.
- The report separates questions that were not answered from those partly answered. It also says that a point not found may still be in the filing.
- Web sentences are rebuilt whole. SEC pages are blocked as web sources, and the search is told to leave out the company's own statements.

These changes have not yet been tested with a live model.
