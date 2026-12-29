# `get_dsp_perf` - performance over a date range

Required: `entity`, `advertiserId`, `dateStart`, `dateEnd` (inclusive `YYYY-MM-DD`), a non-empty
`metrics`, and `userContext`. One advertiser per call.

```json
{"entity": "order", "advertiserId": "585824015429908093", "dateStart": "2026-11-01", "dateEnd": "2026-11-30",
 "metrics": ["spend", "totalRoas"], "userContext": "Client asked which November orders overspent"}
```

**Each row is the total for the whole range.** There is no daily or weekly grain and no
`timeGranularity`: a month-by-month trend is one call per month, each with that month's real start
and end date. A single total for the year is one call.

Each period's start date must be inside the **last 24 months** (UTC), and the end date not before
the start.

## The ten report entities

| entity | Row grain | Dimension filter keys | Sorting |
|---|---|---|---|
| `advertiser` | the advertiser | - | none, no paging |
| `aiGroup` | AI managed group | `aiGroupIds` | this period's metrics, or `aiGroupId` |
| `order` | DSP campaign | `campaignIds` (**Amazon** id) | metrics, or `campaignId` |
| `lineItem` | ad group | `adGroupIds` (**Amazon** id) | metrics, or `adGroupId` |
| `creative` | creative | `creativeIds` | metrics, or `creativeId` |
| `audienceSegment` | audience x country | `audienceIds`, `countryCode`, `dbCampaignIds`, `dbAdGroupIds`, `targetingMethod` | **none**; can subdivide |
| `product` | ASIN or parent ASIN | `reportGranularity`, `keyword`, `exactMatch`, `dbCampaignIds`, `dbAdGroupIds`, `asinConversionTypes`, `brandNames`, `productCategories`, `productSubCategories`, `productGroups` | limited; can subdivide |
| `supplySource` | supply source | `aiGroupIds`, `dbCampaignIds`, `dbAdGroupIds`, `adGroupIds` (**Amazon** id), `goals`, `searchText`, `inventoryTypes` | can subdivide, or split by `creative` |
| `placement` | placement | `supplySources`, `likeKeyword`, `inKeyword`, `dbCampaignIds`, `dbAdGroupIds` | can subdivide |
| `deal` | deal | `dealIds` | can subdivide |

`creativeAssociation` is **not** a report entity. Note which key each row takes: an object's **own**
performance uses its Amazon id, while the four cross-object reports (audience, product, supply
source, placement) filter by the **local** `dbCampaignIds` / `dbAdGroupIds` - see the ID trap in
SKILL.md. `supplySource` also takes the **Amazon** `adGroupIds` (at most 200).

`supplySource`, `placement` and `deal` rows are also split **by currency** under `currency=local`
(the default); `currency=usd` merges them into one USD row. Two rows for the same object are
not duplicates - check `currencyCode` before de-duplicating.

**`audienceSegment` rows**: `audienceId` is the audience catalog ID, or the raw report segment ID when
the catalog has no match. Every row also carries `audienceName`, the audience name for display; it is
`null` when no name is known. Read the name from the row, never look it up by `audienceId`, and do
not filter by it (`filters.audienceIds` takes IDs only). A raw segment ID is not in the catalog, so
looking it up with `get_dsp_entity_metadata` (`audienceSegment`, `filters.audienceIds`) returns no
rows, and `filters.audienceIds` on `get_dsp_perf` matches catalog IDs only. Zero rows is not an
error: do not retry or look the IDs up in bulk; report `audienceName`, and the ID when the name is
`null`. Audience rows can overlap, so their metrics are not additive: never add them into a total,
and read totals from `advertiser`, `aiGroup` or `order`.

**A share you compute yourself takes both parts from the same entity and scope**: pull every page
of that entity for the scope, then divide by their total. A page or a Top N subtotal is never the
denominator, and totals from different entities need not match. A share metric the tool returns
keeps its own denominator - see "Share denominators" in [`metrics.md`](metrics.md).

## Comparison periods, breakdown, filters

- A comparison period is `prevDateStart` + `prevDateEnd`, **given as a pair**. Every requested
  metric then also returns its `prev` value (`spend` -> `prevSpend`). **No change or gap is
  computed** - do that yourself. `supplySource`, `placement` and `deal` do **not** support a
  comparison period: run two calls instead.
- **Which rows a comparison returns depends on the report:**
  - delivery levels and `audienceSegment`: every row with data in **either** period; the period
    without data has `null` values. A metric condition tests this period only, so with one, rows
    that have data only in the comparison period drop out.
  - `product`: **this period's rows only** - an ASIN with data only in the comparison period is not
    returned, and `total` counts this period's rows.

  For "which ASINs drove the drop", or any change that must include what disappeared, query each
  period on its own and join them on the same grain, keeping rows from both sides. A row missing
  from one period is "no data", not 0.
- `breakdown: "subdivide"` adds the campaign / ad group split, and only the five entities marked
  "can subdivide" accept it. The default is a summary.
- `supplySource` also takes `breakdown: "creative"`: one row per campaign x ad group x creative x
  supply source - and x currency under `currency=local`, the default; `currency=usd` gives one row
  without the currency split. Rows are keyed by the Amazon `creativeId`, with no names and no
  `aiRecScore`, and only rows with a creative come back. Each row adds two fields:
  - `creativeImpressions` - the creative's impressions on **every** supply source of that ad group
    in the dates, summed across currencies. `searchText`, `inventoryTypes`, metric conditions and
    paging do not narrow it. It **repeats on every row** of that ad group and creative: take it
    once per ad group x creative, never sum it across rows.
  - `supplySourceShareWithinCreative` - this row's impressions as a percentage of
    `creativeImpressions` (8.6 means 8.6%).

  Both are row fields, not metric keys: never put them in `metrics`, `filters` or `orderBy`.
- Metric conditions go in `filters`, for example a spend floor of 100 written as a `>=` condition;
  several keys are ANDed. Dimension keys take a value or a list. On `product`, a condition on a
  share or ratio uses the same 0-1 decimal as the rows: 25% is `0.25`, not `25`.
- On `product`, a row merges promoted and brand halo records unless `asinConversionTypes` holds a
  **single** value: omitted, or with both values, a row may combine the two and its
  `conversionType` is then unreliable. To tell them apart, read the metric columns - promoted
  columns and the `*BrandHalo` columns never mix - or run one call with `["Promoted"]` and one
  with `["Brand halo"]`.
- **At most one `orderBy`** (`field` plus `direction` `ASC` / `DESC`). Product share metrics,
  `totalPurchasesClicks`, `totalDetailPageViewClicks` and the inventory share metrics can be
  returned and filtered but **not** sorted on. `aiRecScore` sorts only on a subdivided
  `supplySource`, and never goes in `metrics` or a metric condition.

## Paging and ranking across advertisers

`page` from 1; `pageSize` is one of 10, 25, 50, 100, 200. **Paging applies per advertiser.** To
rank across advertisers, take at least the top N from each with a legal page size and merge them
yourself - do not invent a page size equal to N, and do not add a second sort field. If the ranking
needs a figure that only exists after summing rows, fetch the detail first: taking the top N of raw
rows drops data. Merge and rank amounts in one currency - the `Usd` keys on the delivery levels,
`currency=usd` on the inventory reports - never local amounts from different advertisers.
`audienceSegment` and `product` have no USD form: keep their amounts per advertiser.

**A later page changes only `page`.** Keep `pageSize`, `filters`, `orderBy` and every other
parameter exactly as the first call had them.

`meta.status` is `success` or `empty`; `meta.hasNextPage` and `meta.total` drive paging on the
entities that page.

**Read `meta.hint` before answering.** Every entity returns one, and it says how that entity's rows
are built - what one row is, what is added into it, and when a row is left out. Two of its rules
change what an answer may say:

- **No report data, no row - not a zero row.** `advertiser`, `order`, `lineItem`, `creative` and
  `aiGroup` leave out anything without report data in the dates queried. Something missing from the
  result had no report data returned for those dates: never report any of its metrics - spend,
  sales, ROAS or any other - as 0.
- **`aiGroup` counts today's members over their whole history.** A campaign's full history counts
  toward the group it is bound to now, so a window from before it joined still includes it - say so
  in any before/after comparison of a group. A campaign bound to two groups counts in both, so a sum
  across groups can count it twice.
