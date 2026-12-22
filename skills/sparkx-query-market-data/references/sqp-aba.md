# `get_market_search_perf` - SQP and ABA

One store, one search term per row, one week per row. Own-store counts are summed over that
store's ASINs. Market totals are de-duplicated, but **where** depends on the row: within the
store for main-table rows, across all stores that collected the term for supplemented and
`marketOnly` rows - see "Three kinds of row" in the main skill before describing a number as
market-wide.

⚠️ **Only Seller profiles in US, CA, UK, DE, FR, IT, ES and JP have data.** A Vendor profile or
any other marketplace is rejected with an invalid-parameters error - say it is out of coverage,
never that the store has no demand. For ABA rank and top-3 clicked ASINs alone, a Vendor profile, a user without SQP
permission, or a term the store has no SQP row for, use `get_aba_search_term_rank` instead (see
"ABA without SQP" below).

A Seller profile without a valid SP-API authorization (not authorized, or expired) is also not
supported by `get_market_search_perf`: the first note says so, and any rows come from data already
stored for that store. Do not suggest changing the search term or widening the dates. For SQP, tell
the user to authorize SP-API or pick another store; for ABA rank alone, use
`get_aba_search_term_rank`, which needs no SP-API authorization.

## Choosing the grain

| `factEntity` | Row | Use for |
|---|---|---|
| `marketSearchQuery` | store x search term | demand, share, "should we bid on this" |
| `marketAsinQuery` | own ASIN x search term | which of our products wins or loses a term |

`marketOnly: true` reads only the cross-store market table: market columns plus ABA, **no
own-store columns, no shares, no gaps**. It is how you price a candidate term the store never
ran - the honest phrasing is "this store has no data on this term", not "this term performs
badly for us".

**It only evaluates terms you name.** It requires `factEntity: marketSearchQuery` and explicit
`searchQueries` in `exact` mode (at most 1000), and **rejects** `asins`,
`searchQueryMatchType: contains`, `metricGroups` `score` or `delta`, and any filter on own-brand
metrics, shares or gaps. A term or week missing from the market table is simply absent - the
table drops terms whose values conflict across stores - and is never filled in from the store's
own SQP data.

So there is no "show me terms I should be running" query. Candidates have to come from
somewhere else: the user, the store's own search-term report, `suggestedKeyword`, or a
`contains` root search over terms the store already has.

`aggregate: false` (default) returns one row per week. `aggregate: true` sums the weeks and
recomputes rates from the summed counts - **aggregated rows carry no ABA columns**. Weekly rows
alone are what ABA needs, on either grain. See the grain table under "ABA columns" below.

⚠️ **On an aggregated row, check `weekCount` against `marketWeekCount` before quoting a share.**
`weekCount` is how many weeks this store had own-ASIN SQP data; `marketWeekCount` is how many
weeks the market columns cover, and the market side can include weeks where the store had no
data at all. When the two differ, the share is **not** own-column over market-column for the
same period, and reading it as one understates the share. The response says so in its notes
when it happens - relay that rather than presenting the ratio as a clean share.

`asinCount` is an SQP column on `marketSearchQuery` weekly rows (`aggregate: false`) only: how
many of **this store's own** ASINs have an SQP row for that term in that week (within the ASINs
the user may see and any `asins` filter). ⚠️ **It is not a competitor count** and says nothing
about how many listings the market has on the term. Supplemented market rows carry `0` - the
store had no SQP row there. Aggregated rows, `marketAsinQuery` rows, `marketOnly` rows and
`get_aba_search_term_rank` do not return it.

## Selecting terms

| Parameter | Rule |
|---|---|
| `searchQueries` + `searchQueryMatchType: exact` (default) | Case-insensitive exact match on whole terms, at most 1000. Omit for all terms (then paging decides, see "Paging") |
| `searchQueryMatchType: contains` | Case-insensitive substring, so the root `shoe` matches `shoes` and `running shoe` |
| `maxTermsPerRoot` | Only with `contains`: terms per root, ranked by search volume high to low. Default 100, max 300 |
| `asins` | At most 500 own ASINs; omit for all |
| `orderBy` | Sort rules. Exact duplicates are de-duplicated before the rule count is checked, so repeating the same rule is no longer rejected |

Use `contains` when the user says "terms with X in them" or names a root; use `exact` when
they hand you a list. Three limits on `contains`:

- **At most 3 roots per call**, and roots below a minimum length are skipped (Japanese roots
  have no minimum).
- **It searches this store's own SQP data only** - terms the store has no row for are *not*
  filled in from the market table. It finds variants of what you already run, not new demand.
- The response carries `termMatches` (how many terms matched, how many were queried). **State
  both in the answer** - "the root matched 940 terms, the top 100 by volume were queried" is
  the honest form.

**There is no negative matching** - "terms *without* X" cannot be queried, so filter
client-side and say you did.

Row volume is terms x weeks (x ASINs for `marketAsinQuery`). Estimate before calling: a
90-day window spans 13 to 14 weeks (aligned to whole weeks), so 500 terms is already about
6,500 to 7,000 rows if every term has data every week, which is about seven pages at the default
`limit` of 1,000 (fewer rows when weeks are missing, more with ASIN rows). Go by `hasNextPage`, not
by this estimate. Narrow the terms or the window rather than paging through everything.

## Paging

Both tools return **at most 1,000 rows per call**. `limit` (1 to 1,000, default 1,000) is the page
size and `offset` (default 0) is where the page starts in the full, ordered result.

| Field | Meaning |
|---|---|
| `data.totalRows` | Rows in the full result. If the query itself hit the 100,000-row cap (`meta.truncated` and a truncation note), it is the capped count, not the real total |
| `data.limit` / `data.offset` | The page that was returned |
| `data.hasNextPage` | More rows exist after this page |
| `data.nextOffset` | The `offset` of the next page; null on the last page |

⚠️ **A page with `hasNextPage: true` is not the answer.** `meta.truncated` is true on it too, and
a note starting with `INCOMPLETE RESULT` is near the top of the notes (on `get_market_search_perf`
an SP-API authorization note can come before it) - but rely on `data.hasNextPage`, not on where
the note is. Before quoting a total, a ranking, a trend or a "top" term, either read every page -
repeat the **same** call with only `offset` set to `nextOffset`, until `hasNextPage` is false - or
narrow the terms and the dates so the result fits one page. Never describe the first page as
"all the terms".

`meta.truncated` has two sources on `get_market_search_perf`: more pages exist, and the query
itself hit its 100,000-row cap. They can both be true. When the `INCOMPLETE RESULT` note says the
query hit its row cap, even the last page is not the full result (and `totalRows` is only the
capped count): narrow the terms or the dates.

- **Order decides what page 1 holds.** On `get_market_search_perf` the default order is
  `startDate` ascending for weekly rows, so page 1 is the earliest weeks, not the most important
  terms; aggregated rows default to `myBrandImpressionCount` descending (`marketOnly` aggregated
  rows: `searchVolume` descending). When the user wants the biggest or best terms, pass `orderBy`
  (for example `myBrandImpressionCount` descending) and say the list is a top-N. Every order has
  fixed tie-breakers, so paging never repeats or skips a row while the data does not change.
- Every page re-runs the query. `get_market_search_perf` looks ABA up only for the rows on the
  page; `get_aba_search_term_rank` still reads the ABA tables for all requested terms and weeks
  and only then cuts the page, so a smaller `limit` returns fewer rows but does not make the
  lookup cheaper - narrow the dates or split the terms for that.
- If a paged `get_market_search_perf` call fails with a "retry the same request" error (the
  market-level rows could not be loaded), repeat it with the same `offset`; do not skip ahead.
- `missingWeekEnds`, `termsWithoutData` and `termMatches` describe the whole request, and are the
  same on every page. The ABA-match note and the low-sample note are based only on the rows on
  that page, while the market-supplement counts are taken before paging.
- `get_aba_search_term_rank` has no `orderBy`: rows come in the requested term order, then week
  ascending, and page the same way. At most 500 terms x 14 weeks = 7,000 rows, which is seven
  pages at the default `limit` of 1,000.
- `get_peer_benchmark` pages differently (`page` / `pageSize`, `meta.hasNextPage`); see its own
  reference. Do not mix the parameters up.

## Rates, and the three click-through rates

`metricGroups` loads optional blocks only when asked: `shipping` (same / one / two-day
shipping counts), `medianPrice` (median click / cart / purchase price) and `score` (SQP score).

Three different click-through rates exist and **none of them compare**:

| Rate | Numerator / denominator |
|---|---|
| Market | all products on that term, organic plus ads |
| Own ASIN (SQP) | our products only, organic plus ads |
| Ad (from `get_ads_perf`) | our ads only |

A gap between them is not automatically a problem. Say which one you are quoting.

**Never use Amazon's own `total_click_rate` / `total_cart_add_rate` / `total_purchase_rate`.**
Their denominator is search volume, not impressions or clicks - roughly 20x off from the
click-divided-by-impression definition, and `total_click_rate` can legitimately exceed 100%
because it counts clicks per search, not a share. The tool exposes the correct derived rates;
use those.

## Sample thresholds

A rate computed on too little traffic gets a `*LowSample` flag rather than being hidden:

| Flag driven by | Default | Affects |
|---|---|---|
| `minClicks` | 5 | add-to-cart rate, conversion rate |
| `minImpressions` | 10 | click-through rate |

Both are parameters, so the defaults can be raised for a noisy catalogue. **A flagged rate
must not be used to rank terms, pick terms, or call performance good or bad.** Sort flagged
rows to the end and say their value is unreliable.

An empty `medianPrice` means the price is unavailable - it is not a zero price and not
evidence that nothing sold. Judge sales from the counts.

`score` does not aggregate across weeks; read it per week only.

## ABA columns

### Which pulls carry them

ABA is attached to **weekly rows only** (`aggregate: false`), on both grains. Ask for aggregated
rows and the columns are simply absent - which reads like "this market has no ABA data" and is
not.

| `factEntity` | `aggregate` | ABA columns |
|---|---|---|
| `marketSearchQuery` | `false` | **Yes** (supplemented market rows and `marketOnly` rows too) |
| `marketSearchQuery` | `true` | No - aggregated rows carry none |
| `marketAsinQuery` | `false` | **Yes** |
| `marketAsinQuery` | `true` | No - aggregated rows carry none |

`marketAsinQuery` is the ASIN x term grain, so the same term and week appears on every ASIN row
and its ABA values repeat on each of them. Read ABA once per term and week and never sum it
across ASIN rows.

The response carries `abaStatus` at the data level (`INCLUDED` when ABA was attached). Read it
before reporting coverage instead of inferring coverage from the rows.

`abaStatus: UNAVAILABLE` means the ABA lookup could not finish, so the ABA columns are absent
while every SQP column is complete. The usual cause is looking up ABA for very many terms
running past its 55-second budget, but any lookup error ends in the same status, so the status
alone does not say which. It is **not** "this market has no ABA data": repeat the query with a
shorter date range or fewer terms (a page holds at most 1,000 rows, so paged calls rarely hit
the budget), and if it still comes back `UNAVAILABLE`, say the ABA columns could not be loaded.

### The fields

| Field | What it is |
|---|---|
| `abaRank` | ABA search frequency rank for that term and week. A **rank**, not a volume |
| `abaTop1Asin` / `abaTop2Asin` / `abaTop3Asin` | The three most-clicked ASINs on that term |
| `abaTop1ClickShare` / `abaTop2ClickShare` / `abaTop3ClickShare` | Each one's share of the term's clicks, already 0-100 |
| `abaTop1ConversionShare` / `abaTop2ConversionShare` / `abaTop3ConversionShare` | Each one's share of the term's conversions, already 0-100 |
| `abaTop3TotalClickShare` | The three together - how concentrated the term is |
| `abaTop3TotalConversionShare` | The three together, on conversions |

They answer "how much did the market want this search, which way is it moving, and is it owned
by a few listings".

⚠️ **They are not automatically competitors.** The top three are whatever took the most clicks
on that **search term**, which can include this store's own products, sibling variants of the
same parent, or items from another category that happen to rank for it. Check each ASIN's
identity - against the store's own ASIN list, and against
`get_entity_metadata(entity='competitorProduct')` where that is available - before calling one a
competitor. Reporting an own-brand ASIN as a competitor is the mistake this prevents.

- Shares are **already 0-100**. Do not multiply by 100.
- ABA search frequency rank is a **rank**, not a volume. It cannot be converted into a number
  of searches, and a rank of 1,000 in one marketplace is not comparable with 1,000 in another.
- The rank comes from the term-level table, and **falls back to the top-3 table when the
  term-level table has no row or a null rank** for that term and week. The term-level value
  wins when both exist. So a rank can be present on a row whose other ABA columns are thin -
  do not read its presence as proof the term-level data was complete.
- ABA is an attached column set, not a filter: do not sort or filter the query by ABA values.
- `ABA.dt` aligns with the SQP week **end** date. Aligning on the start date is off by a week.

## ABA without SQP: `get_aba_search_term_rank`

`get_aba_search_term_rank` reads the same ABA tables directly, by exact search term. Use it when
`get_market_search_perf` cannot or should not be the entry point:

- the user has no SQP permission (no `sqp:read` scope or no `MCP_tool_SQP_ABA` menu permission);
- the profile is a **Vendor** profile, or the store has no SP-API / SQP data;
- the terms are not in the store's SQP rows, so `get_market_search_perf` would return nothing for
  them (it only attaches ABA to terms that already have an SQP row);
- the question is only "what is the ABA rank" or "which ASINs get the clicks" for named terms.

| | `get_market_search_perf` | `get_aba_search_term_rank` |
|---|---|---|
| Needs | `sqp:read` and `MCP_tool_SQP_ABA` | `amazon_sa_performance_data:read` only |
| Profile | Seller only | Seller or Vendor; it only decides the marketplace |
| Terms | any term with an SQP or market row | any term ABA lists, up to 500 exact terms |
| Rows per call | up to 1,000 per page, see "Paging" | up to 1,000 per page, see "Paging" |
| Returns | SQP columns plus ABA columns on weekly rows | ABA columns only, weekly |
| Does not return | - | search volume, impressions, clicks, purchases, SQP brand shares (the top-3 ASINs' ABA click and conversion shares are returned) |

Parameters: exactly one authorized `profileIds` entry (from `get_user_authorized_context`),
`searchQueries` (1 to 500 distinct terms, case-insensitive exact match), `dateStart`, `dateEnd`
(weeks run Sunday to Saturday, at most 90 days), `userContext`. Same marketplaces as above
(US, CA, UK, DE, FR, IT, ES, JP); any other marketplace is rejected with
`Marketplace 'XX' is unsupported for ABA queries`.

Each row is one term in one week: `searchQuery` (the term as stored in ABA), `startDate`,
`endDate`, and the same 12 ABA columns as above (shares already 0-100; null means no data, not
zero). The response also carries:

- `termsWithoutData` - requested terms with no ABA row in any week. ABA lists only terms with
  high search frequency, so this means "no ABA rank", **not** a low rank and not a data fault.
- `missingWeekEnds` - weeks for which the ABA term-level table has no data in that marketplace and none of the requested terms has a top-3 row either. A gap, not zero.
  If every requested week is missing, `rows` is empty and `termsWithoutData` is empty: say the
  weeks are unavailable, do not say the terms have no rank.
- `meta.hint` - notes to relay, including the aligned dates.

**There is a third kind of gap, and no field names it.** A term can have rows in some weeks and
none in others *while those weeks do have ABA data* - it simply was not listed that week.
`termsWithoutData` does not cover it (the term has rows elsewhere) and `missingWeekEnds` does
not either (the week has data). Only a note says so:

```
Some terms have no row in some of the weeks that have data: in those weeks the term has no ABA rank (it was not listed), which is not a rank of zero. Do not connect the available points as a continuous trend without saying so.
```

So count the rows per term before drawing a trend, and name the weeks a term is absent from
instead of joining the points you have.

**A rank with no top-3 is normal.** `abaTop1Asin` can be null on a row that carries an
`abaRank`, and the note says why: the top-3 columns are empty **because there is no data, not
because the shares are zero**. Report them as unavailable for that term and week.

**The whole call runs on a 55-second budget, and running out of it fails the call** - it does
not return the weeks it already had:

```
ABA query exceeded its time budget of 55 seconds. Please narrow the date range or reduce the number of search terms.
```

The budget covers every query the call makes, so many terms across many weeks is what reaches
it. Split by weeks or by terms and call again; do not read the failure as "no ABA data".

For one term and week the values equal the ABA columns of `get_market_search_perf`. When the user
also needs volume or share for the same terms and has SQP access, call both and combine them in
the answer.

## Coverage limits to state in the answer

- At most **100 search terms per ASIN per week** are collected. Any "all terms" list is the
  top 100 per ASIN.
- Only ASINs with recent ad spend are covered.
- **The tenant has to be onboarded for this data, and that is a fourth condition on top of the
  three above.** A Seller profile, in a covered marketplace, with ad spend, can still return zero
  rows because the tenant it belongs to has no SQP / ABA ingestion. Observed in November 2026:
  tenant 20442 returned data, while five Seller profiles under tenant 29291 across US, DE and UK
  all returned zero rows while meeting every documented condition.

  **An empty result does not by itself prove which cause applies.** The weeks, the terms or the
  ASINs asked for can also legitimately return nothing. So when a store meets Seller + covered
  marketplace + recent ad spend and still comes back empty on every profile tried, stop
  re-querying and report it as **"no data returned; tenant onboarding status to be confirmed"** -
  never as "no demand", and not as "not onboarded" either. Say what would settle it: a profile
  under the same tenant that is known to return rows, a different week or term set on the same
  profile, or the platform team's own ingestion status.
- The own-ASIN roll-up to store level is a sum over the store's ASINs; it is **not** the
  platform's brand-level figure, and an ASIN counts if it appeared in any week of the window.
- SQP purchases are attributed within 24 hours, ad orders within 7 or 14 days. Do not subtract
  one from the other.

## A single campaign

The tools take terms, not campaigns. To answer "why did this campaign change":

1. Get that campaign's search terms from `get_ads_perf`.
2. Pass the main ones here.

**SD campaigns and product-targeting campaigns have no search terms**, so this path does not
exist for them - say that rather than returning an empty result as if it were a finding.
