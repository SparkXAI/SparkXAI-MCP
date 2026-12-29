---
name: sparkx-query-ads-performance
description: >-
  Query advertising performance metrics: spend, clicks, sales, ACOS, ROAS, etc.
  For analyzing ad performance, comparing time periods, ranking by entity, trend analysis.
  Sponsored Ads (SP / SB / SD) only - for Amazon DSP use sparkx-query-dsp.
  Keywords: ad data, performance, spend analysis, ACOS, sales, conversion rate,
  campaign performance, adGroup comparison, keyword analysis, ASIN ads, search term report,
  daily/weekly/monthly trends, top N ranking, week-over-week, year-over-year,
  Amazon Business placements, campaign audience reports, hourly data, by hour, intraday, AMS, Amazon Marketing Stream, keyword placement,
  vendor, seller, distributorView, sellingProgram, shipped revenue, ordered revenue, TACOS
metadata:
  version: 1.5.1
---

# Query Ads Performance Skill

<!-- shared:tool-availability -->
## If the SparkX AI MCP tools are not in your tool list

The tools come from the connected SparkX AI MCP connector (server key `sparkx-ai-mcp`; a host may show them with a prefix, such as `mcp__sparkx-ai-mcp__get_user_authorized_context`).

1. Check **the tool this task needs**, not another tool standing in for it. Each tool sits behind its own scope, so a token can see some tools and not others: a task that only needs one tool is not blocked by a different tool being absent.
2. If that tool is not in your tool list, search the host's tool index for it **once**. A prefixed name counts as found. Still missing, or a call reports the tool as not found / not available: do not retry with other spellings or prefixes, and do not repeat the search.
3. Then look for `get_user_authorized_context` the same way. It needs no scope, so every connected token sees it:
   - **It is there**: the connector works. Call it and read `capabilities`, the tools this connection can see. If the tool you need is not listed, the token lacks that tool's scope or the feature is switched off: name the missing tool and continue with what you have. If it is listed, your tool list is out of date: ask the user to reload the connector or start a new session. Do not ask the user to reconnect in either case.
   - **It is missing too**: the connector is not connected. **Stop**, and ask the user to disconnect and reconnect the SparkX AI MCP connector in their connector settings, then start a new session.
4. Do not work around a missing tool: do not read `mcp.json`, plugin folders or host MCP configuration (files or environment variables), do not write your own HTTP or MCP client, and do not set `Authorization` / Bearer / `MCP-Context` headers yourself. The connector injects the credentials. Do not answer from memory, from earlier sessions or with estimates.
<!-- /shared:tool-availability -->

## MCP Tool

Use `get_ads_perf` for grouped performance queries and `get_ads_report` for Amazon Business placement and campaign audience lists. Required scope: `amazon_sa_performance_data:read`.

Call `get_user_authorized_context` first and pass the authorized store IDs in `profileIds`. If the user didn't specify a store, pass **all** authorized `profileIds`. One unauthorized ID fails the entire request. `get_ads_report` returns `profile_out_of_range`. `get_ads_perf` returns `invalid_params` with `Requested profileIds contain unauthorized values`. The bearer token supplies `tenantId` and `userId`.

**`userContext` (required)**: Must pass a non-empty string on every call. Preserve the user's original query as much as possible, plus the agent's reason for calling this tool. Summarize if too long, max 100 characters.

## Platform-Wide Rules

**Before using this tool, read the index [`references/platform-notes.md`](references/platform-notes.md)** and open the topic file you need — together they cover auth flow, permission scopes, error handling, pagination/date-limit tables, the Ratio Metric Display Rule (ACOS/CTR/CVR/TACOS), currency rules, the tool-selection decision tree, and implicit inference rules shared across all 3 read tools. That file ships inside this same skill folder, so it travels with this skill regardless of how it's packaged/installed. This SKILL.md only covers what's specific to `get_ads_perf` and [`get_ads_report`](#report-lists-with-get_ads_report).

## When to Use

Use this tool when the user needs any of the following:
- Query ad performance data (spend, clicks, conversions, ACOS, etc)
- Filter and aggregate data by time range (daily, weekly, monthly trends)
- Group and rank by entity dimension (Campaign, AdGroup, Keyword, ASIN)
- Get top N rankings or performance leaderboards
- Compare time periods (week-over-week, month-over-month, before/after AI management)
- Analyze ad ROI and cost efficiency

See the Tool Selection Decision Tree above if the user's ask might belong to `get_entity_metadata` or `get_operation_log` instead.

## Core Concepts

### Fact Entity (factEntity)

The query subject determining aggregation granularity:
- `campaign`: campaign level (the only entity that supports `timeGranularity: hourly`)
- `adGroup`: ad group level
- `target`: keyword/targeting level (requires `queryType`: `keyword` / `product` / `auto`)
- `searchTerm`: search term level. `queryType`, when specified, only accepts `keyword` / `product` — **`auto` is rejected outright**. **Omitting `queryType` entirely is valid** and returns the SP/SB search-term set (manual keyword/product terms mixed with Auto-matched terms) — this is currently the only way to retrieve Auto-targeting search terms; filter by `matchType_` to isolate them (see field-reference.md and the search-term example)
  For SD matched targets, explicitly select `sponsoredDisplay` in a `campaign.campaignType_` equality or `in` filter and omit `queryType` or use `product`. Selecting a campaign ID alone uses the default SP/SB report.
- `placement`: ad placement level
- `productAd`: product ad level — **this is the entity for per-product advertising performance.** Its rows are already one per advertised product, so "spend/ACOS by ASIN or SKU" is a `productAd` query. Do **not** answer that by taking another entity and adding `productAd.asin_` as a dimension; see Dimension Entities below. Rows cover both SP and SD; for SP only, filter `p.campaignType_` to `sponsoredProducts`
- `asin`: ASIN business data level (adds business metrics like TotalSalesAmount, TACOS)
- `keywordPlacement`: keyword × placement joint level, sourced from Amazon Marketing Stream (AMS) — **hourly by nature, SP only, max 7-day span**. See Hourly / AMS Data below

Passing an unsupported value fails with `invalid_params`; the enum above is the complete list.

### Dimension Entities

Auxiliary tables for joining and aggregating — referenced via `select`/`filters`, not declared separately:
- `campaign`, `adGroup`, `target`, `asin`, `parentAsin`, `aiGroup`, `portfolio`, `productLine`, `profile`, `automationRule`
- The system JOINs automatically based on the fields in `select`/`filters` — you never declare a join. **But it does not verify that the join is one-to-one, and it does not warn you when it isn't.**
- **Adding a dimension from *below* your `factEntity` multiplies the numbers.** One ad group holds many products, so `factEntity: "adGroup"` with `productAd.asin_` repeats the ad group's entire spend, sales and order count on **every** ASIN. Nothing errors; the rows look plausible and the totals are several times the truth. Dimensions that sit *above* your `factEntity` are usually one-to-one (`campaign` on an ad-group query), but that is a property of each individual join, not something the system guarantees or checks. **Where you cannot confirm the cardinality, reconcile the total** — see `references/platform-notes/empty-and-inflated-results.md` → "Diagnosing inflated or non-reconciling numbers".
- **What to do instead depends on what was asked.** A product dimension is not interchangeable with the subject of the query:
  - *Advertising performance per product* ("spend / ACOS by ASIN") → `factEntity: "productAd"`, whose rows are one per advertised product already.
  - *Targets or search terms **within** a product scope* ("which keywords ran for this ASIN") → **keep the original `factEntity`** and narrow it by ad group. This takes **three** steps, because the two tools use different id spaces: (1) `get_entity_metadata(entity='productAd')` filtered to the ASIN/SKU gives the **internal** `adGroupId`; (2) `get_entity_metadata(entity='adGroup')` filtered by those internal ids gives `amazonAdGroupId`; (3) filter the performance query on `p.adGroupId_` with those distinct **Amazon** ids (`p.` is the fact table itself, so this filters it directly instead of joining ad-group metadata to do it). ⚠️ **Skipping step 2 returns zero rows with no error** - `p.adGroupId_` (and the dimension form `adGroup.adGroupId_`) both hold Amazon's id, so an internal id is a valid filter that matches nothing. The `UNSUPPORTED_PERFORMANCE_JOIN` message describes only steps 1 and 3; follow it literally and you get an empty result that looks like "this product had no search terms". Finally, report the result for what it is: **search terms in the ad groups that contain this product**, not traffic attributed to that ASIN - an ad group usually holds several products.
  - *A genuine target × product or search-term × product cross-split* → **not available.** Spend is not attributed per product at that level. Say so plainly; never pass either of the options above off as this one.
- Many of these combinations are rejected outright with `UNSUPPORTED_PERFORMANCE_JOIN`, and the error names the two-step alternative. **When you hit it, never make the call succeed by dropping a filter** — that answers a different question. Keep every profile, date and scope constraint.

## DSL Parameter Format

```json
{
  "userContext": "User's original query + agent's reason for calling",
  "factEntity": "entity_type",
  "dateStart": "YYYY-MM-DD",
  "dateEnd": "YYYY-MM-DD",
  "metrics": ["metric_list"],
  "profileIds": ["1234567890123456"],
  "select": ["dimension_field_list"],
  "groupBy": ["same as select, only needed if select contains a custom aggregate expression"],
  "filters": {},
  "orderBy": [{"field": "field_name", "direction": "DESC"}],
  "page": 1,
  "pageSize": 100,
  "queryType": "keyword",
  "timeGranularity": "daily",
  "language": "en"
}
```

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| profileIds | array[string] | **Yes** | — | Profile IDs from `get_user_authorized_context` -> `profiles[].profileId`, **as decimal strings** (`"4404871489220462"`); IDs above 2^53 are rounded by some clients when sent as JSON numbers. JSON numbers are rejected. **All must be authorized** — one unauthorized value fails the whole call |
| factEntity | string | **Yes** | — | Fact entity type. Enum: `campaign` / `adGroup` / `target` / `searchTerm` / `placement` / `productAd` / `asin` / `keywordPlacement` |
| dateStart | string | **Yes** | — | Start date `YYYY-MM-DD`. Max span vs `dateEnd` is 90 inclusive calendar days (see `references/platform-notes/dates-and-timezones.md` for the precise off-by-one-safe definition) — **7 days for hourly/AMS queries**; cannot be more than 15 months before today |
| dateEnd | string | **Yes** | — | End date `YYYY-MM-DD`. Default to yesterday if user gives no end date (the current store-local day is still accumulating). Note that yesterday is final for traffic/spend only - conversions keep accruing for 7-14 days, see Conversion metrics in the field reference |
| metrics | array[string] | **Yes** | — | Metric fields (non-empty). Must be valid for the chosen `factEntity` — see Metrics × Entity Support Matrix below |
| userContext | string | **Yes** | — | User's original query + reason, max 100 chars |
| select | array[string] | No | [] | Dimension fields, format `entity.field_`; omit for global aggregate (no grouping). **The response returns the plain name** (`asin.asin_` in, `asin` out) — request and response are not symmetric, see below. |
| groupBy | array[string] | No | same as select | GROUP BY fields. Only needed explicitly when `select` contains a custom aggregate expression — otherwise auto-filled from raw dimension fields in `select` |
| filters | object | No | {} | Filter conditions — supports simple value / operator / AND-OR nesting |
| orderBy | array[object] | No | [] | `[{"field": "Spend", "direction": "DESC"}]` (direction ASC or DESC, default DESC) |
| page | int | No | 1 | Page number (1-based). **`page` ≤ 0 is an error**, not a fallback to 1 |
| pageSize | int | No | 100 | Rows per page, **max 500**. **Out of range (≤0 or >500) is an error**, not clamped — floor any computed value at 1 |
| queryType | string | No | — | Meaningful only for `factEntity: target` (semantically required there: `keyword`/`product`/`auto`) and `factEntity: searchTerm` (optional — `keyword`/`product` filter to that source, `auto` errors, **omitting it returns the SP/SB search terms, manual + Auto mixed; SD matched targets come only with an explicit `sponsoredDisplay` filter on `campaign.campaignType_`**). **On any other `factEntity` it is now REJECTED**, not ignored: `Parameter 'queryType' is only supported for factEntity in [target, searchTerm]; omit it for factEntity=<x>`. It used to pass silently, so a call that worked before can start failing — drop the parameter rather than changing `factEntity` to match it. |
| timeGranularity | string | No | daily | `daily` / `hourly`. **`hourly` is only valid with `factEntity: campaign`**; any other value or entity combination is an error. See Hourly / AMS Data below |
| language | string | No | **en** | Enum translation language: `zh` / `en` / `ja`. An unrecognized value silently falls back to `en`, so set it explicitly to match the user's language |

## Field Naming Rules

- **Dimension fields** (in select/filters): must have entity prefix and `_` suffix
  - Example: `campaign.campaignName_`, `aiGroup.aiStatus_`, `asin.asin_`
- **Metric fields** (in metrics/filters): no `_` suffix, case-sensitive, capitalized as documented
  - Example: `Spend` ✓ — not `spend` or `SPEND`
- **date field**: no `_` suffix, no entity prefix
  - Example: `date` — note this field is returned in **`YYYYMMDD`** format (e.g. `"20240601"`), different from the `dateStart`/`dateEnd` request params' `YYYY-MM-DD` format. See Date Format above.
- **SearchTerm fields** (no entity prefix, but keep `_` suffix): unlike every other entity, searchTerm dimension fields drop the `entity.` prefix
  - Example: `query_`, `matchType_`, `targetId_`, `adGroupId_`, `campaignId_`
- **KeywordPlacement fields** — **write bare names in the request; the response uses the same bare names.** This entity is the second exception to the convention:
  - In `select` / `filters` / `orderBy`, write the bare name: `keywordId`, `keywordText`, `matchType`, `placement`, `campaignId`, `adGroupId`. These six are explicitly mapped and are the form to use.
  - In the returned rows, the keys are bare too, as on every entity (the server strips the table prefix and the trailing `_` from every response key): `keywordId`, `keywordText`, `matchType`, `campaignId`, `adGroupId`, `placement`, plus `hour` (0-23), `date`, `profileId`. So you request `keywordText` and read `keywordText`.
  - **Don't add a prefix or a `_` suffix in the request.** A `keywordPlacement.<field>` reference is translated literally, so it only works if it happens to match the underlying column exactly — `keywordPlacement.keywordText_` resolves, but `keywordPlacement.placement_` fails (that column is `placement`, with no underscore). The bare form has no such trap. Also don't carry these bare names into any other `factEntity`.
  - **`campaignType` filters are a no-op here** — the data source is SP-only, so a `campaignType` filter is dropped rather than pushed down: filtering for `sponsoredProducts` changes nothing, and filtering for `sponsoredBrands`/`sponsoredDisplay` gives you an empty result that means "wrong entity", not "no data". Don't use this entity to compare ad types.
- **`p.` prefix — the current fact table's own columns.** `p.` is an alias for whatever `factEntity` you set, so it reaches **only the columns that fact table actually has** — it is not a way to address any field. Use it in `filters` to narrow the fact table directly without pulling in another entity's metadata, and in custom aggregate expressions.
  - Example: `{"p.adGroupId_": ["466887929194893"]}`, `sum(p.impression) as total_impressions`
  - **`p.adGroupId_` exists on `adGroup`, `target`, `searchTerm`, `productAd` and `keywordPlacement` only.** `campaign`, `placement` and `asin` carry no ad-group column, and `campaignAudience` has its own contract entirely. For any other column, check that entity's table in `references/field-reference.md` first.
  - A `p.` column the fact table doesn't have **fails loudly** (`invalid_params`) and the error lists the valid `p.` fields for that entity — so it is safe to try, but read the list rather than guessing again.
  - The `entity.field_` form reaches the same column where both exist (`adGroup.adGroupId_`), but it asks the planner to resolve the entity, which may add a metadata join. `p.` is the direct form.
- Dimension fields are evaluated in `WHERE`; metric fields are evaluated in `HAVING`

**⚠️ This convention is specific to `get_ads_perf`.** `get_entity_metadata` uses plain camelCase with no prefix/suffix (`campaignState`, not `campaign.campaignState_`) — do not mix the two conventions.

## Time Aggregation (in `select`)

Do not just write `week`/`month` as bare field names — use the exact ClickHouse expression and alias it:

| Granularity | Expression |
|---|---|
| Daily | `date` |
| Weekly (Monday start) | `toMonday(parseDateTime32BestEffort(date)) as week` |
| Monthly | `toStartOfMonth(parseDateTime32BestEffort(date)) as month` |
| Quarterly | `toQuarter(parseDateTime32BestEffort(date)) as quarter` |
| Yearly | `toYear(parseDateTime32BestEffort(date)) as year` |

**This does not raise the 90-day cap.** If the user's window exceeds 90 days, first split into multiple calls each with `dateStart`/`dateEnd` spanning ≤90 days — aggregation only reduces the row count *within* each of those calls.

## Report lists with `get_ads_report`

Move existing campaign audience queries from the standalone AMC audience performance tool or from `get_ads_perf` to `get_ads_report` with `factEntity: "campaignAudience"`. Use `factEntity: "businessPlacement"` for the Amazon Business placement list. Ordinary grouped placement metrics remain on `get_ads_perf` with `factEntity: "placement"`.

Pass `factEntity`, authorized `profileIds`, `dateStart`, `dateEnd`, and `userContext`. Optional parameters are `metrics`, `select`, `filters`, `orderBy`, `search`, `page`, and `pageSize`. One sort is allowed and defaults to Spend DESC. Read `data.rows` and `data.rowCount` for this page, and `meta.page`, `meta.pageSize`, `meta.total`, `meta.hasNextPage` for pagination. Pages start at 1. Page size defaults to 50 and caps at 200.

Report amount metrics such as `Spend` use USD for thresholds and sorting. Their displayed values use the store currency for one profile and USD for multiple profiles. `filters.budget` applies to the campaign's configured daily budget in each store's local currency. A threshold of 100 across US and JP stores means USD 100 for US campaigns and JPY 100 for JP campaigns.

### Amazon Business placement

Use `factEntity: "businessPlacement"` for one row per visible SP campaign, including zero bid adjustments and campaigns without activity in the period. Request `placement`, `bidAdjustment`, `campaignId`, `campaignName`, `biddingStrategy` and metrics such as `Spend` with `select`. Missing performance remains null. The default selection includes 12 metrics. Search matches campaign names. For example, `filters: {"siteRestrictions":{"in":["AMAZON_BUSINESS"]},"TotalPurchasesSameSKU":{">=":0}}` selects Amazon Business-only campaigns with the specified order threshold. Omit the site filter to query both targeting scopes.

### Campaign audience

Use `factEntity: "campaignAudience"`. Search matches the reported audience name.

One row = **one audience segment from the report table, carrying that campaign's metrics,
plus the campaign's current audience configuration**. Those are two different sources stitched
together, and the section "`audienceName` and `audienceId` on one row come from different
tables" below says what that costs you.

It answers **"how did this audience segment perform under this campaign, and how does that
compare with the previous period"**. It does not answer:

- **"Is this audience worth the uplift?"** The metrics belong to a report segment; the uplift
  on the same row is the campaign's *current* `audienceBidPercentage`. Nothing ties the two
  together - the segment need not be the audience bound now, and the uplift need not have
  been in force during the reported period. You can reach that conclusion only after
  confirming from `entity: campaign` that the binding and the uplift are what you think, and
  that they did not change inside the window.
- **"Which audience is this campaign bound to?"** Read `entity: campaign`.
- **"Which campaigns run audience targeting at all?"** Same - `audienceId != ""` there.

The report covers custom AMC audiences and Amazon-built behavioural audiences.

`audienceSegmentType` is **filterable here but not returned**, and the filter is weaker than
it looks: downstream it becomes `segment_name LIKE 'AMC%'` (or `NOT LIKE`). **The two types
are told apart by a naming convention, not by a type column** - the report table has none. An
AMC audience whose name does not start with "AMC" is filtered as Amazon-built, and an
Amazon-built one that happens to start with "AMC" is filtered as AMC. So:

- **Do not use this filter to determine an audience's type.** It answers "is it named like an
  AMC audience", which is not the same question, and gets it wrong for the misnamed ones.
- Omitting the filter is the honest default: **no condition is applied and both types come
  back.** Passing both values does the same thing. Passing `notin` with both values forces an
  empty result.

### What decides whether a campaign appears here

Not `campaign.audienceId`. The query inner-joins the report table on `campaign_id` and groups
by `campaign_id` + `segment_name`, so **a campaign appears only if the report table holds
audience rows for it**, and its `audienceId` never enters the filter. The two can disagree in
both directions:

- A campaign with an audience bound can be **completely absent**. On one test profile, 273
  campaigns carried an `audienceId` and the entity returned `total: 0`, because the report
  table had no rows for them. That is missing report data, not a broken binding and not "no
  activity in the window".
- **Never report "this campaign has no audience" from an empty result here.** Read
  `entity: campaign` and test `audienceId != ""` for that question.

### `audienceName` and `audienceId` on one row come from different tables

`audienceName` is the report table's `segment_name`; `audienceId` and
`audienceBidPercentage` are the campaign's current values. A campaign whose report rows carry
several `segment_name`s splits into several rows - **and every one of them repeats the same
campaign-level `audienceId`**. So the name and the ID on a row are not guaranteed to describe
the same audience. Quote the name for a per-row answer, and take the ID from
`entity: campaign` when the ID is what matters.

The following rules apply to the campaign audience list in `get_ads_report`.

**1. Metric names are SINGULAR.** `Impression`, `Click`, `TotalSales`, `TotalPurchases`,
`TotalUnitOrdered`, `PurchasesRate` — **not** the plural `Impressions` / `Clicks` used
everywhere else. An unknown name is rejected with the supported list, so this fails loudly
rather than returning nothing.

The 27 metrics: `Impression`, `Click`, `CTR`, `Spend`, `CPC`, `TotalPurchases`, `TotalSales`,
`TotalUnitOrdered`, `PurchasesRate`, `ACOS`, `ROAS`, `CPA`, `TotalSalesSameSKU`,
`TotalSalesOtherSKU`, `TotalPurchasesSameSKU`, `TotalPurchasesOtherSKU`,
`TotalUnitOrderedSameSKU`, `TotalUnitOrderedOtherSKU`, `ClickCPC`, `TotalCostCPC`,
`TotalConversionsCPC`, `NspImpression`, `NspClick`, `NspTotalConversions`, `NspTotalSales`,
`NspTotalUnitOrdered`, `TotalCostVCPM`.

**2. Period-over-period comparison is free — and unavoidable.** Every metric also returns as
`prev<Metric>` (the preceding period of equal length) and `gap<Metric>` (percent change).
**Do not query twice to build a comparison.** The cost is width: omitting `metrics` returns
all 27 in all three forms, **80+ fields per row**. Pass `metrics` unless you genuinely need
everything — and see point 4 for dropping the comparison columns as well.

**3. Omit `groupBy`, `queryType` and `timeGranularity`.** The report rejects all three because its row granularity is fixed. Narrow rows with `filters` and use at most one `orderBy` rule.

**4. `select` works, but it means something else here.** Everywhere else it names grouping
dimensions in `entity.field_` form. Here the granularity is fixed, so it is an **output field
whitelist of bare names** — `campaignName`, `audienceName`, `Spend`, `prevSpend`. It cuts
columns, never rows.

That makes it the only escape from point 2: `metrics` always drags a metric's `prev` / `gap`
along, `select` expands nothing. `select: ["campaignName", "Spend", "ACOS"]` returns exactly
three columns instead of 80+. Reach for it whenever the user asks how something is performing
without asking how it changed.

Names are case-sensitive. Nothing is kept automatically — list `campaignId` / `audienceId`
yourself when you need to identify the row. Unknown names are **ignored, not rejected**, and
reported in `meta.hint`; a suspiciously narrow row means reading that hint. `rowCount`,
`meta.total` and `hasNextPage` are unaffected.

**5. Paging is tighter**: `pageSize` defaults to **50** and caps at **200**, not 100/500 —
those 80+ fields per row are why. Over the cap is an error, not a silent clamp. `meta.total`
tells you whether paging is worth it. The cap is set for the worst case and **does not widen
when you pass `select`**.

In `get_ads_report`, `search` matches reported audience names for `campaignAudience` and campaign names for `businessPlacement`. For SQL performance queries, use the `get_ads_perf` text filters below.

### What it is not

- **Not a way to list campaigns, and not a way to read binding state.** A campaign appears
  here when the audience report table has rows for it, which neither implies nor requires that
  an audience is bound right now. For binding state, read `entity: campaign` and test
  `audienceId != ""`.
- **Not `get_ads_perf`'s `target` dimension.** That one sees audience targeting that exists as
  a *target record* — mostly Sponsored Display — which is a different mechanism from the
  campaign-level `audienceId` / `audienceBidPercentage` this entity reports on.
- **Not the place to find an audience for a new campaign.** That is
  `get_entity_metadata(entity='amcAudience')`, queried **once per audience segment type** -
  its `audienceSegmentType` filter takes a single value, so one call returns one pool, never
  the full set. This entity, by contrast,
  returns audience segments that appear in the report table, which is not the same as the
  audience a campaign is bound to now. For the audience currently bound to a campaign and its
  configuration, read `get_entity_metadata(entity='campaign')` — the config is merged into
  those rows automatically.

For Sponsored Brands rows, use the reported `TotalSalesSameSKU`, `TotalPurchasesSameSKU` and `TotalUnitOrderedSameSKU` values for each period. A reported `0` counts as zero. A `null` means the value is missing, including same-SKU sales when a single-store report lacks the local amount. Identify any missing coverage when giving a total.

For a single non-USD store, `TotalCostCPC`, `NspTotalSales` and `TotalCostVCPM` can lack a local amount in either period. The affected amount and its `gap` are `null` when the periods cannot be compared. Read `meta.hint` for the reason.

## Hourly / AMS Data

Hour-level data comes from Amazon Marketing Stream (AMS) and is reachable two ways. Both are capped at a **7-day span** — not 90.

| What you want | How | Ad types | Constraints |
|---|---|---|---|
| Campaign metrics by hour | `factEntity: "campaign"` + `timeGranularity: "hourly"` | SP + SB + SD | span ≤ 7 days |
| Keyword × placement metrics | `factEntity: "keywordPlacement"` | **SP only** | hourly by nature — **do not pass `timeGranularity`**; span ≤ 7 days; restricted metric set |

**Rules that produce hard errors (not warnings, not silent fallbacks):**

- `timeGranularity` accepts only `daily` and `hourly` (case-insensitive; omitted/empty means `daily`). Anything else → `Parameter 'timeGranularity' must be 'daily' or 'hourly', got: X`.
- `hourly` with any `factEntity` other than `campaign` → `Parameter 'timeGranularity=hourly' is only supported for factEntity=campaign. Current factEntity: X`. It is **not** ignored and does **not** fall back to daily. There is no hourly adGroup, target, searchTerm, placement, productAd, or asin data — if the user asks for "hourly keyword performance", the answer is `keywordPlacement` (keyword × placement), not `target` + hourly.
- `daily` on `keywordPlacement` is not supported either — the entity has no daily rollup. Just omit `timeGranularity`.
- Span over 7 days on either path → a date-range error (`keywordPlacement is hourly granularity, date range cannot exceed 7 days (got N days)`). For "hourly pattern over the last month", either aggregate by hour-of-day across several ≤7-day calls (and say you sampled), or step back to daily granularity and tell the user hourly is limited to a 7-day window.

**The server offers hourly when a recent daily campaign query comes back empty.** On
`factEntity: "campaign"` with `timeGranularity` daily or omitted, when **page 1 has zero rows**, the
span is **≤ 7 days** and `dateEnd` is **within the last 7 days**, `meta.actions` carries
`{"rel": "alternate", ...}` — the same call with `timeGranularity: "hourly"` and `page` dropped,
complete and ready to submit. Daily campaign data for recent dates can lag behind hourly, so that
query may already have rows.

**Check it before you send it — it changes the data source but keeps your `metrics`.** The server
only overrides `timeGranularity` and drops `page`; everything else, `metrics` included, is copied
from your original call. So:

- **Drop the metrics hourly does not have.** DPV, video, viewability-share and impression-share
  metrics (e.g. top-of-search IS) are not in the stream table — asking for them fails the whole
  call with `business_error` / `unknown field 'X'`, it is not a null column. Resubmitting the
  action unchanged is exactly how you hit that. Remove them, and tell the user those figures do
  not exist at hour grain rather than silently returning a smaller metric set.
- **`AISpend` / `AISales` are null in hourly data** (see below), so an AI-vs-manual question cannot
  be answered this way at all: say the daily figures are not available yet instead of reporting the
  hourly AI values as zero.
- **Rolling hours back up to a day is not a sum of everything.** Add up the additive metrics only —
  impressions, clicks, spend, sales, conversions, units — and **recompute every ratio from those
  totals** (`ACOS = spend / sales`, `ROAS`, `CTR`, `CVR`, `CPC`, `CPA`). Averaging the hourly ratios
  gives a different, wrong number.
- **Say where the number came from.** An answer built this way is hourly AMS data rolled up, not
  the daily table, and recent hours are still being backfilled — label it, and keep it out of a
  like-for-like comparison with daily rows.

**Check the whole request, not just `metrics`.** `orderBy` and metric-level `filters` are copied
over too, and they can still name a metric you just removed — then the call fails on *that* instead.
Two cases where the right move is not to send it:

- **Every metric the user asked for is unsupported at hour grain.** `metrics` is required and must
  be non-empty, so there is no valid call left. Say the daily figures have not landed yet; do not
  substitute a different metric set and present it as the answer.
- **Dropping the `orderBy` or the filter would change the question.** "Top 10 campaigns by
  top-of-search impression share" is not answerable hourly: strip the sort and you are returning an
  arbitrary set of campaigns. Say the ranking cannot be produced from hourly data rather than
  shipping an unranked result as if it were the answer.

No action means one of those four conditions did not hold — usually a non-`campaign` entity or
dates older than a week — and an empty result there is simply empty.

**Reading hourly results:**

- **Select `hour` explicitly.** `timeGranularity: "hourly"` changes the source table but does not inject an hour grouping into the response. For an intraday curve, include both `date` and `hour` in `select`; omitting `hour` aggregates the hourly source back to the remaining selected dimensions.
- With `hour` selected, rows carry `hour` (0-23) alongside `date`; group by it to build an intraday curve, and remember each row is one hour of one day — averaging hours across days requires you to divide by the number of days, not the number of rows.
- **Hourly rows arrive fast, but they are not final.** First data for an hour shows up roughly **~2 hours** after that hour ends (confirmed 2026-08) — far sooner than the daily table settles for the same day. Conversions keep being backfilled onto earlier hours after the row exists, so treat recent hours as **provisional rather than incomplete**: readable immediately, possibly revised upward later, and a trailing dip may be backfill-in-progress rather than a real decline. Re-pull before treating them as final.
  **What is *not* established: when an hour stops changing.** That window is undocumented. Conversions attach to the click hour for as long as the ad type's attribution window runs (7-14 days), so an hour can still move days later. Don't quote any single settling figure: the honest statement is "first data in about two hours, backfilled afterwards, final window unknown." If a decision depends on the numbers being final, say the window can't be confirmed.
- **AI metrics don't exist at hourly granularity on either path.** On `factEntity: campaign` + `timeGranularity: hourly`, as on `keywordPlacement` below, there are no usable AI figures: all four come back as `null` (older server versions returned `0` for `AISpend` / `AISales`; the table is in [`references/platform-notes/empty-and-inflated-results.md`](references/platform-notes/empty-and-inflated-results.md)). Neither shape is a real zero. Real AI values are daily-only: for an AI-vs-manual split, query daily. The hourly campaign metric set is also a subset of the daily one (no DPV, video or impression share) - see `references/field-reference.md`.
- **Request and response names differ on every entity except `keywordPlacement`** (whose bare request names are already the response keys). `select` takes the qualified form `entity.field_` (`asin.asin_`, `campaign.campaignName_`); the rows come back keyed by the **plain** name (`asin`, `campaignName`). This is normal, not a sign the example is wrong — but it does mean you cannot echo a `select` entry straight back as a response key, and a reader comparing a documented example against a live result will see two different spellings of the same field.
- `keywordPlacement` takes bare field names in the request (no entity prefix, no `_` suffix), and the response rows carry the same bare keys — see Field Naming Rules.

**`keywordPlacement` supports a restricted metric set.** The underlying stream table only carries base SP hourly data, so:

| Metrics | Behaviour |
|---|---|
| `Impressions`, `Clicks`, `Spend`, `Sales`, `Conversions`, `Units`; the Same/Other-SKU variants (`SalesSameSKU`, `ConversionsSameSKU`, `UnitsSameSKU`, `SalesOtherSKU`, `ConversionsOtherSKU`, `UnitsOtherSKU`); derived `CTR`, `CVR`, `CPC`, `CPA`, `ACOS`, `ROAS` | **Available** |
| `AISpend`, `AISales` | Accepted, **no usable value** - never a real zero |
| `AIACOS`, `AIROAS` | Accepted, **no usable value** - never a real zero |
| NTB family, DPV / video / viewability / vCPM / impression-share, ASIN business metrics | **The query fails** — the underlying table has no such column |

Two different failure modes, so handle them differently: the AI values are **unavailable** whatever shape they arrive in (`null` now, `0` from older servers; see `references/platform-notes/empty-and-inflated-results.md`) — never report AI performance from this entity and never use them as a denominator (use `factEntity: campaign` for AI attribution). The last row isn't a "returns empty" case at all: requesting one of those metrics breaks the whole call, so don't include them — ask for them at campaign / adGroup / target level instead.

## Supported Dimension Fields, Metrics × Entity Matrix, and Metrics Reference

**See [`references/field-reference.md`](references/field-reference.md)** for the complete field dictionary: all dimension fields by entity (Campaign, AdGroup, Target, SearchTerm, Placement, ProductAd, ASIN, ParentAsin, ProductLine, Portfolio, AI Group, AutomationRule, Profile), the Metrics × Entity Support Matrix, and the full Metrics Reference (including derived ratio formulas and user-to-field mapping).

## Core Metrics Combo

When user says "core metrics":
```
["Impressions", "Clicks", "Spend", "Sales", "Conversions", "ACOS", "ROAS", "CTR", "CVR", "CPC", "CPA"]
```

For ASIN business analysis, additionally (asin entity only):
```
["TotalSalesAmount", "OrderCount", "TACOS"]
```

## Filter Syntax

```json
{
  "campaign.campaignState_": "enabled",
  "campaign.campaignId_": ["123", "456"],
  "campaign.campaignName_": {"like": "%test%"},
  "Spend": {">": 100},
  "AND": [
    {"campaign.campaignState_": "enabled"},
    {"Spend": {">": 100}}
  ],
  "OR": [
    {"Sales": {">": 1000}},
    {"ACOS": {"<": 20}}
  ]
}
```

Note the `ACOS` threshold above is `20`, not `0.2` — confirmed percentage metrics such as `ACOS`, `TACOS`, and the derived `*Rate` fields listed in Platform Notes are returned pre-scaled ×100 (e.g. `17.61` means 17.61%), so `{"ACOS": {"<": 20}}` means "ACOS under 20%". Writing `0.2` is the common construction mistake: it filters for "under 0.2%". Do not infer the scale of an unlisted field from its name alone.

Supported operators: `>`, `<`, `>=`, `<=`, `=`, `!=`, `in`, `like`, `ilike`, `isNull`, `isNotNull`

**Amazon IDs in filters are decimal strings.** `campaignId_` / `adGroupId_` / `targetId_` / `keywordId_` / `portfolioId_` / `amazonAdId_` (with any prefix: `campaign.campaignId_`, `p.adGroupId_`) take strings under `=`, `!=`, `in` and the shorthand array, e.g. `{"p.adGroupId_": {"in": ["466887929194893"]}}` - Amazon IDs above 2^53 are rounded by some clients when sent as JSON numbers. No negative values, no leading zeros. `>`, `>=`, `<`, `<=` accept a string or a number up to 9007199254740991, so `{"portfolio.portfolioId_": {">": 0}}` is still valid. Any other filter value sent as a JSON number above 9007199254740991 is rejected; send it as a string. Returned rows carry these IDs as strings too (`campaignId`, `adGroupId`, `targetId`, `keywordId`, `portfolioId`, `amazonAdId`). `campaignAudience` rows keep the internal numeric `campaignId`.

For SQL performance filters, sending `notin` fails with `Unsupported filter operator: NOTIN.` (the
operator is echoed upper-cased), followed by the accepted set (`=`, `!=`, `>`, `>=`, `<`, `<=`,
`in`, `like`, `ilike`, `isNull`, `isNotNull`). Operator names are case-insensitive on this tool
(`in` / `IN`, `isNull` / `ISNULL`); that is not true of `get_entity_metadata`, whose operator keys
are case-sensitive.

**Text matching in `get_ads_perf`**

- Use `ilike` for case-insensitive matching of names, keyword text, and search terms. Use `like` when the user explicitly requests case-sensitive matching; capitalization alone does not imply that requirement.
- Pass a single string pattern. Arrays, numbers, booleans, and null are invalid.
- Choose the pattern from the requested match; `%` matches any number of characters and `_` matches one character. Escape them when searching for literal `%` or `_` characters.

| User intent | Operator and pattern |
|---|---|
| Contains `perun`, regardless of case | `{"ilike": "%perun%"}` |
| Starts with `perun`, regardless of case | `{"ilike": "perun%"}` |
| Ends with `perun`, regardless of case | `{"ilike": "%perun"}` |
| Contains exact-case `Perun` | `{"like": "%Perun%"}` |

For the audience and Amazon Business placement lists, use `get_ads_report` with the `search` parameter described above.

Nested example:
```json
{
  "AND": [
    {"campaign.campaignState_": "enabled"},
    {"OR": [
      {"Spend": {">": 100}},
      {"Sales": {">": 1000}}
    ]}
  ]
}
```

Dimension-field filters run in `WHERE`; metric-field filters run in `HAVING`.

**Do not pass null as a filter value** — it returns `invalid_params`. To match rows where a field is genuinely empty use the explicit form `{"field": {"isNull": true}}` or `{"isNotNull": true}` (the boolean says whether the test holds, so `{"isNull": false}` = `{"isNotNull": true}`). See `references/platform-notes/errors.md` → "Null Filter Values Are Rejected".

## Response Structure

```json
{
  "isError": false,
  "toolName": "get_ads_perf",
  "data": {
    "rows": [
      {
        "campaignName": "Brand-SP-Auto",
        "date": "20240601",
        "Impressions": 12500,
        "Clicks": 320,
        "Spend": 156.80,
        "Sales": 890.50,
        "ACOS": 17.61,
        "ROAS": 5.68
      }
    ],
    "rowCount": 1
  },
  "meta": {
    "page": 1,
    "pageSize": 100,
    "hasNextPage": false,
    "effectiveProfileIds": ["4404871489220462"],
    "currency": "USD",
    "hint": "Limit conclusions to this query's scope. Missing fields are not zero, and empty results do not prove that no matching business data exists. Do not present partial or paginated results as complete. Distinguish returned facts from analytical inferences; state limitations or query further when evidence is insufficient."
  },
  "requestId": "a1b2c3d4e5f6"
}
```

**Everything is nested.** `rows` and `rowCount` live under **`data`**; pagination, currency and
hints live under **`meta`**. Only `isError`, `toolName` and `requestId` are top level. Reading
`response.rows` returns nothing - it is `response.data.rows`. `meta` keys are **omitted when
they do not apply** (not set to null). A successful read always has `meta.hint`: any
query-specific warning comes first, followed by the shared interpretation boundary.

| Field | Type | Description |
|---|---|---|
| `isError` | boolean | Top level. Whether the call errored — check this before reading rows |
| `toolName` | string | Top level |
| `requestId` | string | **Top level.** Trace ID for this call. **Quote it when reporting a failure to the user** so the platform team can trace it. May be absent in local/dev environments |
| `data.rows` | array[object] | Result rows — each row has the select dimension fields + metric fields |
| `data.rowCount` | int | Row count on the current page |
| `meta.page` | int | Current page number |
| `meta.pageSize` | int | Rows per page |
| `meta.hasNextPage` | boolean | Whether more pages exist — loop `page` while true |
| `meta.effectiveProfileIds` | array[string] | Profile IDs the query actually ran against — an echo of your request (unauthorized IDs fail the call outright rather than being dropped here). Verify it's the store the user meant |
| `meta.currency` | string | Currency of monetary metrics: the profile's local code for a single profile, `USD` for multiple |
| `meta.hint` | string | Always present on success. Read all sentences: query-specific warnings, if any, precede the shared interpretation boundary |

On error, the response instead follows the shared error envelope described in Platform-Wide Rules above — all errors use a single top-level `errorType` (tool and pipeline alike, e.g. `rate_limited` / auth failures).

<!-- shared:evidence-per-source -->
## When one answer covers more than one source

Some empty results are the server telling you part of a query never ran, so read the status, hint
and limitation fields a response carries before you answer. But when an answer spans two tools -
DSP and Sponsored Ads, or a change log and the performance around it - **the tool you did not call
returns nothing at all**: no hint, no status, no limitation code. You are the only record of it.

- **Report each source on its own.** Four situations must read differently:
  - **Not queried** - say so, or query it. Never fill its cells as if it had answered.
  - **Queried, failed** - an error, a missing permission or scope, a timeout. Name the reason,
    and quote `requestId` when the response has one. It is not "no data" and not zero.
  - **Queried, partial** - a status of `incomplete`, a hint saying part of the query was not
    read, pages left unread (`hasNextPage` still true, or a reported total larger than the rows
    you read), a `truncated` flag, or some requested stores, advertisers or date windows missing
    or failed. Report what came back as partial **even when no rows came back**: an incomplete
    empty result is not an empty result. Never present the subset as the requested scope - the
    earliest, latest, largest or total of the pages you read is only that of those pages.
    This does not mean paging to the end when the question is already answered exactly: a count
    the tool reports as exact, or a top N the server ranked over the whole requested scope, is the
    full answer. A total over detail rows, or the earliest entry in a newest-first log, still needs
    every page.
  - **Queried, complete** - the answer, scoped to what the tool returned. Within it:
    - **A returned zero is a real zero unless the field's documentation says otherwise.** Show
      a measured `0` and a count of 0 the tool reports under its own rules for when a count is
      exact. Some fields return `0` for "not available", "not populated" or a ratio with
      nothing to divide: check the field's notes before reading a `0` as measured, and never
      report such a placeholder as a value.
    - **A row that did not come back is not a zero row.** Never fill its metrics with 0; say no
      row was returned.
    - **No matching record does not prove nothing happened.** "0 matching records" and "none
      recorded" are right; "nothing was changed" is not, unless the source vouches for its history
      being complete - DSP change logs never do.
- **The earliest record returned is not the first ever.** It is the earliest the source returned
  for the window you queried, and older history may be out of reach: Sponsored Ads change logs look
  back at most 15 months, and DSP change logs never vouch for completeness, even after the last
  page. Call it "the earliest change recorded in <window>". Never present it as the first change,
  and never label a before/after built on it as "before/after the first change" - if you compare
  around it, say it is around the earliest recorded change, which may not be the first.
- **Never let two causes share one blank.** A single "N/A" across sources hides which one came back
  empty, which failed and which was never asked.
- **A missing anchor blanks only its own side.** When a value other figures hang on - a first change
  date, a baseline window - cannot be established for one source, leave that source's derived
  figures empty and say why. Never borrow the other side's anchor to fill the window.
<!-- /shared:evidence-per-source -->

## Notes

- Each page returns up to `pageSize` rows (max 500); use `page` for pagination and check `hasNextPage`. **Sort on a unique key whenever you page** ([`references/platform-notes/pagination.md`](references/platform-notes/pagination.md)) - unsorted pages overlap and drop rows without changing the row count. An out-of-range `pageSize`/`page` is an **error**, not clamped — floor computed values at 1
- `profileIds` is **required**. Always call `get_user_authorized_context` first. If the user doesn't name a store, pass all authorized `profileIds`
- **Every requested `profileId` must be authorized** — one bad value fails the whole call (`Requested profileIds contain unauthorized values`); nothing is silently dropped
- Hourly/AMS data (`timeGranularity: hourly` on campaign, or `factEntity: keywordPlacement`) is capped at a **7-day** span, and neither path carries usable AI figures (`null`, or `0` from older servers - see `references/platform-notes/empty-and-inflated-results.md`) — never read AI performance from hourly data
- User says "Orders" -> convert to "Conversions"
- User says "ASIN" -> default to child ASIN, use `asin.asin_`
- Max date span 90 days on the `dateStart`/`dateEnd` request itself, max lookback 15 months — split longer windows into multiple ≤90-day calls first; week/month aggregation only reduces row count within each call, it does not raise the 90-day cap
- `dateStart`/`dateEnd` request params use `YYYY-MM-DD`; the `date` field returned in rows uses `YYYYMMDD` — don't mix them
- Default `dateEnd` to yesterday when unspecified (the current store-local day is still accumulating; conversions for recent days remain provisional)
- Always mind data volume to avoid query timeout
- `groupBy` is auto-filled from raw dimension fields in `select`; only pass it explicitly when `select` contains a custom aggregate expression
- Multi-profile queries auto-normalize monetary metrics to USD, **except** `asin.asinPrice_` which stays local currency
- **`get_entity_metadata` is deliberately different**: its money is configuration (budgets, bids, caps) and stays in each store's own currency, never normalized. So do not compare a budget from there with a `Spend` from here across stores without converting one side
- When `profileIds` has more than one entry, add `profile.profileId_`/`profile.profileName_` to `select` so rows can be attributed to a store
- Only request metrics valid for the chosen `factEntity` — check the support matrix above
- **Confirmed percentage metrics are pre-scaled ×100** — this includes `ACOS`, `CTR`, `CVR`, `AdsCVR`, `TACOS`, `UnitSessionPercentage`, and the explicit derived `*Rate` fields listed in Platform Notes. Don't re-scale; **append `%` when presenting** (`"TACOS": 17.61` is 17.61%); filters use the raw ×100 number with no `%`. Do not generalize this to an unlisted field solely from a `Rate`/`Percentage` suffix. `ROAS`/`CPC`/`CPA` are not percentages
- **A row whose dimension fields are all null is still real spend.** Grouping by campaign, ad group or ASIN can return a row with every dimension field null but metrics filled. Show it as its own "unattributed" line, or say it is there; never drop it, or the total comes out short
- On error, check `errorType` and handle per the guidance above rather than assuming the question is unanswerable

## Reference Docs

- Shared cross-tool behavior (auth, errors, pagination, dates, currency, ratio-metric display rule, decision tree, inference rules): [`references/platform-notes.md`](references/platform-notes.md)
- Field dictionary (dimension fields by entity, metrics support matrix, metrics reference): [`references/field-reference.md`](references/field-reference.md)
- **Ad-type-dependent metrics** (which metrics require `campaignType` filter or specific `factEntity`): [`references/ad-type-dependent-metrics.md`](references/ad-type-dependent-metrics.md) — **must consult before querying**: NTB/Video/DPV/vCPM-attribution metrics (SB+SD only, not SP); AI metrics (campaign entity only); TopOfSearchIS (campaign+target only); ASIN business metrics (asin entity only, no cross-join with ad entities). When a query mixes universal and type-specific metrics, split into separate calls.
- Enum i18n (ZH/EN/JA display labels for all enum values — use this when presenting enum fields to the user or translating between API values and localized display text): [`references/perf-enum-i18n.md`](references/perf-enum-i18n.md)
- Query examples:
  - [Top-N campaign performance](references/example-campaign-performance.md)
  - [Time aggregation (weekly/monthly/quarterly) and splitting windows >90 days](references/example-aggregation-over-time.md)
  - [Hourly / AMS queries (intraday campaign curve, keyword × placement)](references/example-hourly-ams.md)
  - [Keyword target query](references/example-keyword-target-query.md)
  - [Search term query](references/example-search-term.md)
  - [ASIN business metrics query](references/example-asin-query.md)
  - [AI managed group performance](references/example-ai-group-performance.md)
  - [AND/OR nested filters](references/example-nested-filters.md)
  - [Global (store-level) aggregation](references/example-global-aggregation.md)
  - [Multi-profile comparison](references/example-multi-profile-comparison.md)
  - [Period-over-period comparison and Top Movers (WoW/MoM, join by ID, handle new/disappeared entities, zero-denominator deltas)](references/example-period-comparison-top-movers.md)
  - [ACOS root-cause investigation (chaining get_ads_perf → get_operation_log → get_entity_metadata)](references/example-acos-root-cause-investigation.md)
  - [Cross-entity ratio aggregation (never average ACOS/CTR/CVR — sum base metrics then recompute)](references/example-cross-entity-ratio-aggregation.md)
