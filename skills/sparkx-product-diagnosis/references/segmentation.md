# Step 3 · Rank and Segment

The ranking table, the two independent axes (portfolio tier and lifecycle stage) and the flagged set that Steps 5 and 6 consume.

**Ranking table**: sort by the requested/default metric (`Spend` unless the user asked for `Sales`/`ACOS` ranking specifically), showing `Spend`/`TotalSalesAmount`/`ACOS`/`TACOS` per ASIN. **An ASIN-grain `TACOS` counts SP and SD spend only** - SB has no ASIN to attribute to, so the numerator is short a whole ad type while the denominator still counts every sale. It understates by construction, by roughly the brand's SB share, and is not comparable with a store-level TACOS. Say which grain a TACOS is (`sparkx-query-ads-performance` field reference). **Zero-denominator handling — `ACOS` and `TACOS` have different denominators, don't conflate them**: an ASIN with `Sales = 0` (ad-attributed sales) has undefined `ACOS`; an ASIN with `TotalSalesAmount = 0` (total business sales) has undefined `TACOS` — these can differ (e.g. an ASIN can have `Sales = 0` this period while still showing organic `TotalSalesAmount`, or vice versa). Check each independently and report "no ad sales this period" / "no total sales this period" as appropriate, never a fabricated ratio for either. If `TotalSalesAmount` is zero across every row, report that no total sales were returned for the window; do not infer a Seller/Vendor field mismatch or switch metric families solely from that result.

**Two independent classifications — don't collapse them into one label.** Every product gets a
**portfolio tier** (how much it matters to *this account's* spend right now) **and** a **lifecycle
stage** (where the product itself is in its life). The axes are orthogonal, and the pair carries
information neither one does alone: a star product can be declining, and surfacing that is the
most valuable thing this step does.

> **Why this is two axes and not one.** An earlier version of this skill merged both into a single
> five-way "lifecycle tier", which produced statements no operator would accept — that a product's
> *lifecycle* depends on its spend rank inside one account, that the same ASIN has a different
> lifecycle in a large account than in a small one, that a product cannot be both a top earner and
> in decline, and that "mature" doesn't exist at all. Report both axes, always.

> **These are default rules, not a certified classification.** State the cutoffs you actually used
> in the output, and use the customer's own definitions whenever they give them — every threshold
> below is a parameter, not a fact about Amazon.

### Axis A — Portfolio tier

Account-relative and window-relative **by design**: the same ASIN is a star in a small account and
long-tail in a large one, and the tier moves when the analysis window moves. That is correct for
this axis — it answers "where is my money going", not "how old is this product".

Rank entities by this period's `Spend` (descending). "Top X% of spend" means the **smallest prefix
of that ranking whose cumulative share reaches X%, including the row that crosses X%** — so if the
first product alone is 60% of spend, it is the whole top 50%. First match wins.

| Tier | Default rule |
|---|---|
| 无广告投放 No ad spend | this row's `Spend` is `0` or `null` |
| 明星 Star | in the top 50% of spend (see above) **and** ACOS <= target ACOS |
| 腰部 Core | in the top 80% of spend |
| 长尾 Long-tail | the rest |

**An ASIN with no ad spend is not long-tail advertising, it is unadvertised.** The `asin` entity
returns organic rows too, and they come back with `Spend: null` — in one real run 8 of 20 rows
were like this. Dropping them into the bottom tier reads as "we spend a little here and it isn't
working", which is the opposite of what the row says. Give them **无广告投放 No ad spend** and keep them in the
table: an unadvertised ASIN with real `TotalSalesAmount` is a candidate to *start* advertising, which
is a finding the other tiers cannot express.

**When the analysis set's total `Spend` is `0`** (or every row is `0`/`null`), the cumulative-share
prefix is undefined — `0/0`. Do not fall back to an arbitrary split. Give **every** row
**无广告投放 No ad spend**, say no ad spend was recorded for the window, and rank the table by `TotalSalesAmount`
instead so the output is still useful. Axis B is unaffected and should still be reported: it does
not depend on spend.

**Star needs a target ACOS the customer actually gave you.** "Shared Rules" falls back to the
store's own ACOS for the period when none is supplied, and that is circular here: roughly half the
catalog sits below its own average by construction, so Star stops meaning "performing well". A
real run awarded Star to an ASIN at **59.9% ACOS** purely because the store averaged 63.2%. **With no
customer target, award no Star** — classify the top 80% as 腰部 Core, and say in the output that Star was
not assigned because no target ACOS was given, and what to supply to get it.

### Axis B — Lifecycle stage

Product-intrinsic: driven by the **weekly `TotalSalesAmount` series** from Step 2f — that
one series is what the slope and drawdown gates below are computed on — plus SP advertising
age and current stock cover. `Sessions` enters only the activity count in the Insufficient-data
row, never the gates. None of it is —
**not** by ad-attributed orders, and **not** by spend rank. Using ad orders here would be a
category error: ad orders move when *you* change bids and budgets, so a trend built on them
measures your campaign management, not the product's life.

Unlike Axis A, this axis does **not** move when the reporting period moves.

Apply in this order, first match wins.

| Stage | Default rule |
|---|---|
| 新品 New | earliest `asinOpenDate` within the last **90 days** (Step 2c) **and** no sales in the weeks before it |
| 数据不足 Insufficient data | fewer than **6** of the 12 weeks show any activity (`TotalSalesAmount > 0` or `Sessions > 0`) |
| 衰退 Declining | **either** gate pair below hits: the **drift** pair (slope <= **-0.10** **and** drawdown >= **0.25**) **or** the **cliff** test (drawdown >= **0.50**) |
| 成长 Growth | normalized slope >= **+0.10** |
| 成熟 Mature | everything else — enough history, neither clearly rising nor clearly falling |

**`Sessions` carries no information on Vendor**, so the activity test above is effectively
`TotalSalesAmount > 0` there — which is the right answer, not a degraded one. Amazon does
not report sessions to vendors: the released version answers `0`, `pre` answers `null`, and
both mean not provided (`sparkx-query-ads-performance` `references/platform-notes.md`). Never read
that `0` as "no traffic", never put it in a total, and never let it reach the output as a
finding or a session-based rate.

**Before any of the above, check stock cover.** Step 2d's **d1** pull supplies it for the **whole analysis set**, not only for flagged rows, and **at the grain being classified** — `asinDayAvailability30` under `granularity=asin`/`variant`, `parentAsinDayAvailability30` under `granularity=parentAsin`. When stock cover is **<= 7 days** (or `0`) and the series fell in its last weeks, the collapse is a **stockout, not a lifecycle event**: keep the stage the pre-collapse weeks support, and attach an independent **`stockout`** flag with the days figure. Do not relabel the product Declining for running out of stock - restocking reverses it, and a target-ACOS cut would be the wrong response. A missing availability field means *unknown*, not zero (Vendor profiles and profiles without SP-API authorization omit the whole group) - say the check could not be run.

**Then cross the stock figure with this period's spend.** Stock cover alone says the product is
about to run out; it does not say whether money is still going into it. Those are different
findings and both are computable here - `Spend` is already in hand from Step 2a, the days figure
from d1 - so neither needs another call:

| Finding | Test | Why it is its own finding |
|---|---|---|
| **缺货但广告仍启用** | **sellable units are zero** - `asinFbaQuantity` / `asinFbmQuantity` at `0` with no `Active` SKU - **and** every level that gates delivery is still `enabled`: campaign, **ad group** and product ad | Any click bought here cannot convert, and the configuration will buy one as soon as it serves. The cheapest thing in the whole report to act on - and the claim is about **exposure**, not about money already lost |
| **库存告急仍在加码** | stock cover `<= 7` days **and** `Spend` rose versus the preceding equal-length period | Spend is being pushed into an entrance that cannot hold. The higher the tier, the more it matters - **明星 Star x 库存告急 x 花费上涨** belongs at the top of the list |

**Two questions hide in this finding, and only one of them is answerable. Keep them apart.**

- **"Is it empty now, and still configured to spend?"** — answerable, and the actionable one.
  Emptiness comes from `asinFbaQuantity` / `asinFbmQuantity` at `0` with no `Active` SKU (collapse
  SKU rows: `Active` if **any** SKU is Active), **not** from `asinDayAvailability30`, which is a
  rounded projection at the window's sales pace and reads `0` for a handful of units selling fast.
  "Configured to spend" needs **every** gate checked — campaign, **ad group** and product ad — and
  an enabled campaign over a paused ad group delivers nothing. That pair justifies pausing on its
  own: an enabled ad on an empty shelf will buy a click the moment it serves.
- **"Is it spending right now?"** — **a different claim, and the period total does not support it.**
  `Spend` over the window is history; it is equally consistent with delivery that stopped a
  fortnight ago. Only same-period evidence lets you write "still spending" — **and it has to be at
  this ASIN's own grain**. For SP that is `factEntity: productAd` with `timeGranularity: daily`;
  a shared campaign's daily spend may belong entirely to its other products. For SB and SD there
  is no product grain at all, so the most that can be said is that **the carrying campaign** spent,
  labelled as the campaign's figure. Name the days either way.
  Without it, write **"out of stock, ads still enabled — verify current delivery"** and leave it
  there. The recommendation does not change; the sentence does.
- **"Was the spend already wasted?"** — **not answerable here, and do not claim it.** Nothing
  returns the date stock reached zero: `get_entity_metadata` gives today's snapshot and no history.
  So a period `Spend` total cannot be attributed to the out-of-stock days — thirty days of spend
  reads identically whether the product emptied on day 2 or day 28. Daily spend narrows it but
  still cannot supply the missing date.

Report the first and label the second. Daily spend on the carrying campaigns is **supporting
evidence, never a precondition**: when spend is still landing on the most recent days and the
shelf is empty today, say so; when it tailed off, say that instead. Give the date the stock
snapshot was taken, because the analysis window is already behind it.

Report the days figure, the sellable units, the spend, and the spend change together, so the
reader can see the shape of it. A product with low stock and **falling** spend is already being
handled - say so and move on, rather than listing it as a problem.

**Computing the two gates**, on the weekly `TotalSalesAmount` series from Step 2f:

1. **MA3 smoothing** — trailing 3-week mean, keeping only complete windows, so a 12-week series
   yields 10 smoothed points. A week that returns no row is a **zero-activity week, not a missing
   one** — carry it as `0` rather than closing the gap, which would silently compress the
   timeline. The one exception is weeks before the ASIN's `asinOpenDate`: drop those entirely.
2. **Normalized slope** = ordinary-least-squares slope of the smoothed series against week index,
   divided by `max(|mean of the smoothed series|, a small epsilon)`. The normalization is what
   makes one -0.10 cutoff meaningful for a 200/week ASIN and a 200,000/week one alike; an
   un-normalized slope would classify almost entirely by product size.
3. **Peak drawdown** = `max(0, (peak - latest) / peak)`, where `peak` is the highest smoothed point
   and `latest` the final one. Report `0` when `peak <= 0`; never divide by a zero peak.
4. **Two ways in, and they catch different shapes.**
   - **Drift** (slope <= `decliningSlopeMax` **and** drawdown >= `decliningDrawdownMin`): a
     steady slide. Requiring both is deliberate — a product oscillating around a flat mean can
     produce a mildly negative slope without ever having fallen away from its own healthy
     level, and flagging that as decline is how a rule like this loses an operator's trust.
   - **Cliff** (drawdown >= `cliffDrawdownMin`, default **0.50**, on its own): a collapse in the last
     weeks. **The drift pair cannot see this.** A least-squares slope measures the whole line's
     tilt, so an end-of-series collapse is diluted by the flat weeks before it: a real case came
     back with a drawdown of **0.70** and a slope of only **-0.079**, and another with a drawdown
     of **1.00** (latest week at zero) and a *positive* slope. Both would read Mature on the drift
     pair alone, and a sudden collapse is the one an operator most needs to see.
   Say which path fired — "drift" and "cliff" are different problems with different fixes, and a
   cliff is far more often a stockout, a suppressed listing or a Buy Box loss than a life stage.

**⚠️ Twelve weeks is one quarter, so a seasonal product reads as declining right after its peak.**
This is the biggest failure mode of this axis and you must handle it, not report through it. Run
the **year-over-year check** from Step 2f: pull the same 12 calendar weeks one year earlier and
**run the identical stage computation on that window, with the same thresholds**. "Seasonal" means
that window also comes out **衰退 Declining** — by the same path, drift or cliff. Anything looser is not
reproducible: two agents given "a comparable fall" will disagree, and the lifecycle label would
stop being a property of the product. When it does come out Declining a year ago too, report the
stage as **成熟 Mature (seasonal downswing)** and show both windows' slope and drawdown as the evidence. When the history isn't there
(the ASIN is younger than ~15 months, or the lookback doesn't reach), say so and mark the stage
**unconfirmed against seasonality** — don't present it as settled.

**⚠️ A promotion week inflates the peak, and therefore the drawdown.** Prime Day, a large coupon
or a Deal week can become the series `peak`, after which every ordinary week looks like a 30-40%
drawdown and the second gate opens for free. `get_ads_perf` has no "this was a promotion" flag, so
check the window for a promotion per "Shared Rules" before reporting any 衰退 Declining stage whose
drawdown rests on one exceptional week — and name that week in the evidence.

**What this axis deliberately does not do.** A fuller lifecycle model would also exclude
out-of-stock weeks from both the trend and the peak, separate growth from mature by a weekly sales
target rather than by slope, and weight in review rating and return rate. None of those are
available here: `get_entity_metadata` returns only the **current** inventory status with no
history, and this product has no weekly-sales-target or review-rating field at all. So this axis is
the subset the available data actually supports, and saying which parts are missing is part of the
output. If the customer keeps weekly sales targets of their own, tell them that supplying those
converts the growth/mature split from a slope test into a target-attainment test — and use theirs
when they give them.


### The flagged set — one definition, used everywhere

`scope=underperformingOnly`, Step 2d's follow-up pull, Step 5's diagnostic cards and Step 6's
**Optimize** verdict all operate on the **same** set. Define it once, here, and cite it from each:

> An entity is **flagged** when any of these holds:
> 1. its lifecycle stage is **衰退 Declining** (by either path), or it carries the **`stockout`** flag; **or**
> 2. it has **zero orders** this period with `Spend >= T` (`T` per "Shared Rules"); **or**
> 3. `Spend >= T` **and** `ACOS` > the target ACOS, where the target is one the **customer supplied**
>    (with no customer target this clause does not apply - see Axis A - and the flagged set is
>    clauses 1 and 2 only); **or**
> 4. it has a **recent deterioration signal** from the reporting-period comparison below.

Everything else is not flagged. **无广告投放 No ad spend** rows can be flagged by clause 1 or
clause 4: with no spend there is nothing to waste, so clauses 2 and 3 cannot fire. Say which
clause fired for each entity - "declining", "recent business-sales deterioration", "recent
ad-conversion deterioration", "spent without converting" and "converting too expensively"
lead to different actions.

### Recent deterioration — independent of lifecycle stage

Lifecycle is a 12-week product-stage label. It must not suppress a sharp change between the
reporting period and its immediately preceding equal-length period. After joining Step 2a and
2b by ASIN (or by parent after the required child aggregation), compute two independent flags:

- **Recent business-sales deterioration**: prior `OrderCount >= recentSalesBaselineOrders`
  (default `5`) **and** prior `TotalSalesAmount >= recentSalesBaselineAmount` (default: one
  `T`, per "Shared Rules" — so it scales with the store's price level and currency), and
  current `TotalSalesAmount <= prior × (1 - recentSalesDeclineMin)`, default
  `recentSalesDeclineMin = 0.20`.
  **Echo the resolved number, not the symbol.** `recentSalesBaselineAmount` defaults to a
  value computed at run time, so report the store-currency amount you actually used (e.g.
  `42.5`) together with `recentSalesBaselineAmountSource` = `derivedFromT` or `customer`.
  Printing `T` or `null` leaves the reader unable to reproduce the classification.
  **The two baselines are the point**: without them `$1.00 → $0.70` is a 30% decline and would
  pull a trivial product into the diagnostic set. Below either baseline, report the row as
  **too small to judge**, not as deterioration, and say which baseline it missed.
- **Recent ad-conversion deterioration**: prior `Conversions >= recentAdOrderBaselineMin`
  (default `3`) and current `Conversions <= prior × (1 - recentAdOrderDeclineMin)`, default
  `recentAdOrderDeclineMin = 0.30`.

Use raw period totals, not ACOS or smoothed lifecycle points. A zero/missing prior denominator is
**not comparable**, not a 100% decline. Either flag adds clause 4 to `flaggedBy` and generates a
diagnostic card even when the lifecycle stage remains **成熟 Mature**. Present both facts together,
for example: "Lifecycle: Mature; recent status: business sales down 22% and ad conversions down
35% versus the preceding equal-length period." Do not relabel the lifecycle stage.

Apply the existing promotion discipline before interpreting the signal. If the prior/current
comparison crosses a confirmed promotion, retain the measured flag but label it
`possiblyPostPromotion` and do not present the decline as an organic trend.

### Reporting both axes together

Present the pair, never a single label. The combinations that are findings in their own right:

| Combination | Why it matters |
|---|---|
| 明星 Star x 衰退 Declining | a main earner is falling — the highest-priority finding here, and exactly the case a single-label scheme hides |
| 明星 Star / 腰部 Core x 成长 Growth | working; a candidate for more budget (take the reallocation angle to `sparkx-ads-structure-analysis`) |
| 长尾 Long-tail x 成长 Growth | small but rising — a winner before it is obvious |
| 长尾 Long-tail x 衰退 Declining | the ordinary cut candidate |
| any x 新品 New | low volume is expected — don't read it as weakness, and don't cut on this period's numbers alone |
| any x 数据不足 Insufficient data | report the ranking, then say the stage could not be determined, and why |

**No fixed money cutoffs**: Axis A uses spend shares and the target ACOS, Axis B uses a normalized
slope and a ratio; zero-order checks use `T` (see "Shared Rules"). The rules hold in any currency.
