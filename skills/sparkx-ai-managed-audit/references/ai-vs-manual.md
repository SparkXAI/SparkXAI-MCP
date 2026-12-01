# AI vs Manual — an optional module, per store

## What it answers

"Is the AI actually doing better than we were?" — the question customers ask first and the one the
rest of this skill cannot answer, because every other comparison here is a managed group against its
own past.

This module is **optional**. It needs one extra `get_ads_perf` call and produces nothing when either
side is too small, which on real accounts is often.

## Data

`AISpend` and `AISales` are selectable metrics on `get_ads_perf`; the manual side is the remainder:

```
manual_spend = Spend  - AISpend
manual_sales = Sales  - AISales
```

Query with `select: ["profile.profileId_"]` and no campaign dimension — one row per store.

**Verified on a live account**: both metrics return cleanly per profile, and the non-AI remainder
matched the independently counted unmanaged-campaign spend to within a few dollars.

## The gate is symmetric, and it is not optional

`compare_ai_vs_manual` refuses a verdict unless **both** sides hold at least `compare_min_share`
(default 25%) of the store's spend.

The internal case library gates only the AI side: below 25% AI the comparison is systematically
biased against AI. That half is right and not obvious. But the first live account ran the other way
— **99.2% and 99.6% AI share**, leaving $2,193 and $348 of manual spend. Comparing $348 against
$82,018 is the same mistake pointed in the other direction, and only the symmetric gate catches it.

Expect "cannot compare" to be a common and correct answer on accounts that went all-in on AI.

## Per store, never account-wide

The two sides usually sit on different products at different price points, so an account-level ratio
is a Simpson's-paradox trap: AI can lose on the aggregate while winning in every store.

## Reading the ratio

`ratio = AI ACOS / manual ACOS`

| Ratio | Verdict |
|---|---|
| `< 0.90` | AI 明显更优，可扩大托管 |
| `0.90 – 1.00` | AI 小幅领先 |
| `1.00 – 1.15` | AI 略差，可修复 |
| `> 1.15` | AI 明显更差，优先处理 |

## Why — decompose before prescribing

`ACOS = CPC / (CVR × AOV)`. Compare each factor across the two sides and act on the one that is
negative, not on the ratio:

| Dominant negative factor | Action |
|---|---|
| CPC | Add a bid range, and check the target ACOS — see `recommendation-rules.md` row 8 |
| CVR, with the configuration checks all passing | Move the low-converting ASINs out of management. This is a product problem, not a parameter problem |
| AOV | Split by price band before concluding anything; a mixed-price group makes every other factor unreadable |

## Thresholds are borrowed and unverified

0.25, 0.90, 1.15 come from the internal CSM case library, which derived them from a different data
pipeline. **Nothing here has been back-tested on MCP data** — the first live account could not
exercise the bands at all, because the gate correctly refused to compare. Treat them as a starting
point and re-derive them on an account that has a real manual side.
