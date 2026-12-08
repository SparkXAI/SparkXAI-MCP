# Reference Implementation

Every rule in [`scoring.md`](scoring.md) and [`recommendation-rules.md`](recommendation-rules.md) is
mechanical. Apply it as code whenever you can; never adjust a grade by judgement. Same input, same
output — a grade that came out of reasoning is a defect, not flexibility.

This file is that code. **It is normative in the same sense the prose is: where the two disagree,
one of them is a bug and it must be resolved, not worked around at runtime.**

## How to use it

One entry point. Everything else is called from it:

```python
result = audit(rows, crit, period_end="2025-10-31")
```

| Argument | What it is |
|---|---|
| `rows` | One dict per campaign, per [`data-sources.md`](data-sources.md)'s input contract, with the group-level fields copied onto every row of the group |
| `crit` | The criteria file as a plain dict (see [`criteria-schema.md`](criteria-schema.md)) |
| `period_end` | **The last day of the analysis window.** Omit it and B3's date fallback cannot run, so campaigns with a missing `ai_on_days` are excluded while a usable date sits unread in the same row — 54 of them across two live runs |

It returns `graded`, `groups`, `summary`, `disclosures` and `criteria`, and it **raises
`ValueError`** when the input contract or the account binding fails. Refusing to grade is the
correct outcome there, not a warning at the bottom of a report nobody reads that far.

Check your output before reporting anything:

```python
run_cases(crit)   # 13 executable cases; raises on any mismatch
```

## Two things to get right

**`ai_on_days` is measured from `period_end`, never from the period start.** It asks how long the
AI has been running in total as of the end of the measured window. Measuring from `period_start`
looks reasonable and is wrong: a campaign switched on two days before the window began has AI
running the *entire* window, yet `period_start - first_on` is 2 and it would be excluded. Measured
live, that dropped 14 campaigns carrying $14,257 across 30 profiles.

Its known weakness is the opposite one — a campaign switched on *inside* the window can clear
`min_ai_on_days` while part of the window was not AI-managed. The exclusion checks AI duration, not
AI coverage of the window. Until a coverage rule exists, disclose any graded campaign whose
first-on date falls inside the window.

**The account binding is enforced, not advised.** A criteria file carrying
`applies_to.profile_ids` grades only those profiles; anything else raises. Built-in templates carry
no binding and run anywhere. This is the check that stops one customer's standard from being
applied to another customer's account.

## What is still checked by hand

Criteria file loading, `extends` merging and criteria structural validation are not here — they are
stated as rules in [`criteria-schema.md`](criteria-schema.md) and must be walked deliberately.

## The code

The code is in [`reference-implementation.py`](reference-implementation.py), about 82 KB.
**Run or import it; do not read it end to end.** Load it with the standard library only:

```python
import runpy
ns = runpy.run_path("references/reference-implementation.py")
audit, run_cases = ns["audit"], ns["run_cases"]
result = audit(rows, crit, period_end="2025-10-31")
run_cases(crit)   # 13 executable cases; raises on any mismatch
```

When you need one rule's exact behaviour, read that one function (for example
`parse_campaign_date` or `resolve_ai_on_days`), not the whole file.
