<!-- Generated from docs/skill/shared-references/read-tools/platform-notes/tool-selection.md; edit the source, not this copy. -->
# SparkX AI MCP read tools - choosing the tool and inferring parameters

Part of the shared platform notes. Index: [../platform-notes.md](../platform-notes.md).

## Tool Selection Decision Tree

### First: which advertising product

These three tools read **Sponsored Ads only** (SP / SB / SD). Settle the product before the tool:

- **Sponsored Ads** - use the tree below.
- **Amazon DSP** - advertisers, orders, line items, DSP AI managed groups - is not in this tree.
  Use the DSP tools (`get_dsp_perf`, `get_dsp_entity_metadata`, `get_dsp_operation_log`) and the
  `sparkx-query-dsp` skill.
- **Both** - query each product separately and report them side by side, each labelled.

Across the two products:

- **Never answer a DSP question from these tools**, or a Sponsored Ads question from the DSP tools.
- **Never pass an id across.** `profileId` belongs to Sponsored Ads and `advertiserId` to DSP; an
  AI managed group id from one product never goes into the other product's tools. Both are sent as
  decimal strings (IDs above 2^53 are rounded by some clients when sent as JSON numbers).
- **Never fold DSP into a Sponsored Ads figure.** No combined spend, sales, ACOS, ROAS or share:
  the two attribute sales differently and may report in different currencies.
- **When the scope may include DSP and you answered from these tools alone**, say the figures are
  Sponsored Ads only. If the DSP tools are not in your tool list, say DSP was not queried.

### Then: which Sponsored Ads tool

```
User intent:
├── Has a time range + wants metric data (spend/sales/ACOS/clicks/...)
│   ├── by hour / "which hours convert" / intraday pattern
│   │   └── → get_ads_perf (timeGranularity=hourly, campaign only, ≤7 days)
│   ├── keyword × placement breakdown
│   │   └── → get_ads_perf (factEntity=keywordPlacement, hourly by nature, ≤7 days)
│   └── → get_ads_perf (daily, default)
├── Budget CONSUMPTION, not spend
│   ├── "how much budget is used / left today", "where did it close yesterday"
│   │   └── → get_entity_metadata (entity=campaign), NO dates: read the flat row fields
│   │       remainingBudget, currentBudgetUsagePercentage, usageUpdatedTime
│   │       (yesterday's close: eodRemainingBudget, eodBudgetUsagePercentage).
│   │       With select, name these fields.
│   ├── "is it out of budget / since when / how long was it capped"
│   │   └── → get_entity_metadata (entity=campaign + budgetUsageDateStart/End; select
│   │       must include budgetUsage) and read budgetUsage.budgetStatus,
│   │       lastOutOfBudgetTime and the in/out-of-budget time
│   └── ⚠ NOT get_ads_perf. Today's Spend is still accumulating, and dailyBudget is not
│         the figure Amazon divides by, so "dailyBudget - Spend" is not a remaining
│         balance. Amazon's own figure only exists here. The query-entity-metadata
│         skill's references/budget-usage.md has the full rules.
├── Asking about config/list/status (no metrics, no date range)
│   ├── "what campaigns exist" → get_entity_metadata (entity=campaign)
│   ├── "AI managed group config" → get_entity_metadata (entity=aiGroup)
│   ├── "the managed group's schedule / flights / seasonal plan"
│   │   └── → get_entity_metadata (entity=aiGroup_schedule; one profileId, filters.aiGroupId only)
│   ├── "this group runs on a rule — show me the rule's actual conditions/actions"
│   │   └── → get_entity_metadata (entity=aiGroup) and read aiAutomation.{ruleType}
│   │       (rule-mode config is readable; it is NOT writable through MCP)
│   ├── "product info / ASIN" → get_entity_metadata (entity=asin)
│   ├── "portfolio list" → get_entity_metadata (entity=portfolio)
│   └── "which automation rules are enabled on this campaign" → get_entity_metadata (entity=automationRule)
├── "Who did what" / "what did AI change" / "change history"
│   └── → get_operation_log  (mind the createdDate timezone rules)
└── Needs both metrics AND config
    └── get_ads_perf first for the data → get_entity_metadata to enrich with names/config
```

**Common combined-call patterns**:
- "Which campaigns ran out of budget most often last week, and what are they spending?" → `get_entity_metadata` (entity=campaign with the budget-usage window; rank client-side on `outOfBudgetMinutes` — the percentage divides by the whole window and dilutes campaigns with less history) → `get_ads_perf` for those campaigns' metrics
- "What's the bidding strategy of the highest-spend campaign?" → `get_ads_perf` (find the top campaign) → `get_entity_metadata` (look up its config)
- "How did the AI managed group perform last week?" → `get_ads_perf` with `select` including `aiGroup.aiGroupName_`
- "What bids did AI change yesterday?" → `get_operation_log` with `changeBy=ai`, `actionType=Bid Increased/Bid Decreased`
- "Why did my ACOS go up?" (root-cause investigation, all 3 tools) → `get_ads_perf` twice to quantify the change and identify the affected campaign(s) → `get_operation_log` on that campaign over the same window to find candidate changes → `get_entity_metadata` for current config context. Report findings as correlation, not proven causation — see the dedicated ACOS root-cause example.

## Implicit Inference Rules

These are semantic mappings the agent should apply automatically when translating natural language into tool params.

### Metric name mapping (get_ads_perf)

| User says | Maps to metric | Note |
|---|---|---|
| Orders / conversions | `Conversions` | **Not** `Orders` — there is no metric literally named `Orders` |
| Spend / ad cost | `Spend` | — |
| Sales / revenue | `Sales` | — |
| Total sales | `TotalSalesAmount` | `asin` entity only |
| TACOS | `TACOS` | `asin` entity only |
| New-to-brand | `NTBOrders` + `NTBSales` | Pick based on what's asked |

### Status/filter inference (get_ads_perf, dimension fields use `entity.field_`; get_entity_metadata, plain camelCase — see each tool's own SKILL.md for the exact field format)

| User says | Inferred filter (ads_perf form) |
|---|---|
| AI-managed / AI ads | `{"aiGroup.aiStatus_": 1}` |
| Ads without AI enabled | `{"OR": [{"aiGroup.aiStatus_": 0}, {"aiGroup.aiStatus_": 2}]}` — **`OR` works on `get_ads_perf` only**; `get_entity_metadata` has no logical nodes, use `{"aiStatus": [0, 2]}` there |
| Active / running ads | `{"campaign.campaignState_": "enabled"}` |
| Paused keywords | `{"target.targetState_": "paused"}` |
| "By portfolio" analysis | group by `portfolio.portfolioId_`; campaigns with no portfolio form their own "no portfolio" bucket and stay in the totals. Add `{"portfolio.portfolioId_": {">": 0}}` only when the user asks to see portfolio campaigns alone |
| "By product line" analysis | add `{"productLine.productLineParentId_": {">": 0}}` |
| SP ads | `{"campaign.campaignType_": "sponsoredProducts"}` |
| SB ads | `{"campaign.campaignType_": "sponsoredBrands"}` |
| SD ads | `{"campaign.campaignType_": "sponsoredDisplay"}` |

### Time inference

**`get_ads_perf`'s most recent data is incomplete** (see "Data freshness" in [dates-and-timezones.md](dates-and-timezones.md)) — default `dateEnd` to **yesterday** whenever the user doesn't give an explicit end date, since the current store-local day is still accumulating. Note that yesterday is a safe boundary for **traffic and spend only**; `Sales` / `Conversions` for the last 7-14 days are still being attributed and will keep rising.

| User says (get_ads_perf) | Inferred range |
|---|---|
| Last week | `dateStart` = last Monday, `dateEnd` = last Sunday |
| This month | `dateStart` = 1st of this month, `dateEnd` = yesterday |
| Last 30 days | `dateStart` = 30 days ago, `dateEnd` = yesterday |
| Quarter-to-date (QTD) | `dateStart` = 1st day of the current calendar quarter (Jan/Apr/Jul/Oct 1st), `dateEnd` = yesterday |
| Year-to-date (YTD) | `dateStart` = January 1st of the current year, `dateEnd` = yesterday |
| "Since this campaign launched" / "since we started" | **Not a fixed offset — look it up, then convert it.** Query `get_entity_metadata` (`entity: "campaign"`) for that campaign's `campaignStartDate`, parse it (it may come back as `"20260101"` **or** `"2026-01-01"`, and `""` means no start date is recorded), and **reformat it to `YYYY-MM-DD` before passing it as `dateStart`** — `get_ads_perf` rejects the compact form. **Constrained by the 15-month lookback**: if the launch date is more than 15 months ago, you cannot query the full lifecycle in one range — say so explicitly ("I can only go back 15 months; this campaign launched earlier than that, so this covers the most recent 15 months, not the full history") rather than silently truncating and presenting it as the complete picture |

**⚠️ Check for a reversed range before sending it — this month/QTD/YTD can produce `dateEnd < dateStart` on the first day of the period.** These rules all use "yesterday" as `dateEnd` (because the current store-local day is still accumulating) but "1st of the period" as `dateStart`. If today is the 1st of the month/quarter/year, `dateStart` = today's date but `dateEnd` = yesterday — which is *before* `dateStart`, an invalid, reversed range. Concretely: querying "this month" on July 1st gives `dateStart=2026-07-01`, `dateEnd=2026-06-30` (reversed). The same happens for QTD on Jan/Apr/Jul/Oct 1st, and for YTD on January 1st. **Always compute `dateEnd` and compare it to `dateStart` before issuing the call.** If `dateEnd < dateStart`, do not send the request — the period genuinely has no completed days to report yet (e.g. "this month" on July 1st has zero elapsed complete days). Tell the user that directly ("this month just started, so there's no completed-day data yet") rather than sending a reversed range and letting it error, or worse, silently swapping the two dates and reporting the wrong period.

**⚠️ QTD/YTD/"since launch" frequently exceed the 90-day single-call cap — check the actual span before issuing one call.** A full quarter is 91-92 days on its own (already over the limit), so QTD past the first ~2 months of a quarter, any YTD beyond Q1, and "since launch" beyond ~3 months **all require the same split-then-merge procedure** as the aggregation-over-time example: split into contiguous ≤90-day windows first, then merge results by re-grouping on whatever time key you aggregated on and recomputing derived ratio metrics (`ACOS`/`CTR`/`CVR`/etc) from the summed base metrics — never average pre-computed ratios across windows. Don't assume "QTD" or "YTD" is safe to send as a single `dateStart`/`dateEnd` pair just because the phrasing sounds like one range — compute the actual day count first.
| Period-over-period / week-over-week (unspecified) | take an equal-length prior period, issue two `get_ads_perf` calls |
| Month-over-month (full calendar months, e.g. "July vs June") | compare the two full calendar months **as-is — do not force equal length** (months are 28-31 days); note the day-count difference to the user, and add each month's daily average if the user cares about rate rather than raw totals |
| Month-to-date-over-month-to-date (e.g. "this month so far vs last month so far") | align to the **same number of elapsed days** in each month (equal length is correct here, unlike full-calendar-month above) |

See the dedicated Period-over-Period and Top Movers example for the full procedure in all cases (join by ID, matching granularity/filters, full pagination before comparing, handling new/disappeared entities, zero-denominator deltas).

**`get_operation_log` has no documented processing delay** — operation logs record changes as they happen, not as a batch-aggregated report. Do **not** apply the same "default to yesterday" rule here.

| User says (get_operation_log) | Inferred range |
|---|---|
| Today's changes / what changed today | `dateStart` = `dateEnd` = **today** (not yesterday) |
| Last week | `dateStart` = last Monday, `dateEnd` = last Sunday |
| This month | `dateStart` = 1st of this month, `dateEnd` = **today** |
| Last 7 days | `dateStart` = 6 days ago, `dateEnd` = **today** |
