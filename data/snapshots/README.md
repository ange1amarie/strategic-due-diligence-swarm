# Saved SEC data

`CIK0000105132.json` holds WD-40 Company's SEC records for six data fields. The records were copied from the SEC's `companyconcept` pages on December 28, 2026, and arranged in the layout of the SEC's `companyfacts` file. No values were changed.

The SEC also holds an older `Revenues` field for WD-40. It is left out because its last figure is for fiscal 2021.

`CIK0000105132-10K.json` holds the text of WD-40's 10-K filed October 26, 2026, split into numbered passages by `swarm/filing_text.py`.

These files let the demo and the tests run without contacting the SEC.
