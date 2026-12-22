<!-- Generated from docs/skill/shared-references/read-tools/platform-notes/dates-and-timezones.md; edit the source, not this copy. -->
# SparkX AI MCP read tools - date limits, data freshness and timezones

Part of the shared platform notes. Index: [../platform-notes.md](../platform-notes.md).

## Date Range Limits

**⚠️ Illustrative dates**: any concrete date shown in this skill's own example files (e.g. `2026-06-01`) is for format illustration only — it will eventually fall outside the 15-month lookback window as time passes. Always substitute real dates that satisfy the constraints below at call time; never copy an example's literal date value into a live call without checking it's still within range.

| Tool | Max date span | Earliest lookback | Format |
|---|---|---|---|
| `get_ads_perf` (daily) | 90 days | 15 months | `YYYY-MM-DD` |
| `get_ads_perf` (hourly — `timeGranularity: hourly`, or `factEntity: keywordPlacement`) | **7 days** | 15 months | `YYYY-MM-DD` |
| `get_operation_log` | 90 days | 15 months | `YYYY-MM-DD` |
| `get_entity_metadata` | No date limit (no date params at all) | — | — |

**Hourly (AMS) queries are capped at 7 days, not 90.** This applies to `timeGranularity: hourly` (campaign only, SP+SB+SD) and to `factEntity: keywordPlacement` (SP only, hourly by nature). Exceeding it is an error, not a truncation. `hourly` on any entity other than `campaign` is also an error — it is not ignored and does not fall back to daily. `keywordPlacement` additionally takes bare field names in the request (no entity prefix, no `_` suffix; response keys are bare on every entity) and a restricted metric set. See `sparkx-query-ads-performance` for the full hourly rules.

These are two **separate** hard constraints on the `dateStart`/`dateEnd` request parameters, not "auto-truncate":
1. **Max span is 90 days, counting both endpoints (inclusive).** Precisely: `dateEnd - dateStart` (as a plain date subtraction) must be **≤ 89**, not ≤ 90 — since both `dateStart` and `dateEnd` count as covered days, a subtraction of 90 actually spans 91 inclusive calendar days, one more than the limit. Think of it as "≤ 90 inclusive calendar days," and derive the subtraction bound (89) from that, not the other way around. **Weekly/monthly aggregation (`select: [..., "toMonday(...) as week"]`) does NOT let you bypass the span limit either way** — it only reduces the number of *rows* a single already-compliant call returns. If the user wants a window longer than 90 days (e.g. "performance over the last 12 months by month"), you **must first split into multiple calls, each spanning ≤90 inclusive days** (a full year typically needs **5** such calls, not 4 — calendar quarters are 91-92 days and don't reliably fit under the 90-day cap, so don't split by quarter; see sparkx-query-ads-performance's aggregation-over-time example for a worked, verified split), and *then*, within each call, optionally use week/month aggregation in `select` to reduce that call's row count. Splitting is mandatory; aggregation is optional and orthogonal.
2. `dateStart` cannot be more than 15 months before today — going further back returns an error, it does not silently clamp the range for you.

If a user's requested range exceeds 90 days, **proactively split it** into sequential ≤90-day calls rather than sending one oversized request and waiting for it to fail.

**Data freshness — two separate effects, often conflated as "a T+2 delay":**

1. **The current day is partial and still moving.** Today's row exists and grows through the day; measured on a live account, the same query 12 minutes apart returned a higher `Spend`, `Impressions` and `Clicks` for the current store-local day while every earlier day was byte-identical. So default `dateEnd` to **yesterday** when the user gives no end date — because today is incomplete, not because the pipeline is two days behind. **"Today" is the store's local day**, which can be the previous calendar date in your own timezone.
2. **Recent conversion figures keep rising as attribution completes.** A conversion counts against the click date, so the last **7-14 days** (the ad type's attribution window — see the conversion-metrics section in `get_ads_perf`'s field reference) under-report `Sales` / `Conversions` / `Units`, and the more recent the date, the less complete it is. This is how attribution works, **not a data delay**: waiting two days does not make it final, and nothing is "missing" in the meantime.

⚠️ **Derived ratios on recent dates are biased, not just noisy.** `Spend` is current while `Sales` is still accruing, so recent-period **ACOS reads too high and ROAS / CVR too low**. Comparing "the last few days" against an older baseline will manufacture a decline that is not there. Label recent-period conversion figures as provisional, and prefer a baseline whose window has fully matured.

### Date Format: Query Params vs. Data Fields

**These are two different formats — do not use one where the other is expected.**

| Where | Format | Example |
|---|---|---|
| `dateStart`/`dateEnd` request params (`get_ads_perf`, `get_operation_log`) | `YYYY-MM-DD` | `"2026-06-01"` |
| `date` dimension field returned in `get_ads_perf` rows (daily grouping) | `YYYYMMDD` (no dashes) | `"20240601"` |
| `campaignStartDate`/`campaignEndDate` fields in `get_entity_metadata` | **string, format varies** — `"20260101"` *or* `"2026-01-01"`, sometimes `""` | one known campaign: use its returned value as-is. Across campaigns: **do not filter server-side** — page to the end and compare client-side |
| `createdDate` field in `get_operation_log` rows | Full timestamp, **timezone varies by entity + `profileIds` count** — see the next section | `"2026-08-24 07:01:06"` |

Concretely: when you *request* a date range, always use `YYYY-MM-DD`. The `date` dimension **returned by `get_ads_perf`** is `YYYYMMDD` with no separators. But **`campaignStartDate`/`campaignEndDate` on `get_entity_metadata` have no fixed format** — a live sample contained both `"20260101"` and `"2026-01-01"`, plus empty strings, and **the two shapes can coexist in one result set**. So:

- **Reading one known campaign's dates**: use the value as returned, parsing whichever shape it is.
- **Filtering a date range across campaigns**: **do not filter server-side on these fields at all.** A filter can only be written in one shape, so it silently drops every row stored in the other. Narrow with other filters (`campaignState`, `campaignType`, `portfolioId`…), page to the end, then parse both shapes and compare client-side.
- **If you did not page to the end**, say the result is partial rather than presenting it as the full set.

**Never strip the dashes just to build a server-side filter on these fields** — that turns a
non-match into a wrong match. Client-side is the opposite: **do** parse both shapes into real
date values and compare those, rather than comparing the strings.

### ⚠️ `get_operation_log`'s `createdDate` timezone depends on your request shape

**Confirmed by testing (2026-08): the timezone of `createdDate` is not fixed — it varies with the entity type and with how many `profileIds` you passed.**

| Entity in `entities` | profileIds count | `createdDate` timezone | Example |
|---|---|---|---|
| `aiGroup` (SP/SB) | one or many | **UTC** | `2026-08-24 05:58:50` |
| `aiGroup` (SD) | one or many | **downstream DB timezone — undocumented** | `2026-08-24 05:58:50` |
| `campaign` / `adGroup` / `target` / `placement` | **one** | **Store-local time** | `2026-08-24 00:01:06` (LA time) |
| `campaign` / `adGroup` / `target` / `placement` | **many** | **UTC** | `2026-08-24 07:01:06` (UTC) |

Verified against a single pause record on a US (`America/Los_Angeles`, UTC-7) profile: requesting one `profileId` returned `00:01:06`, requesting two returned `07:01:06` — exactly the 7-hour LA daylight-saving offset for the *same event*.

**What this means in practice:**

- **The same log entry can carry two different timestamps** depending on how many stores you queried. Adding a second store to a query silently shifts every ad-entity timestamp in the result by that store's UTC offset.
- **Never compare or merge timestamps across a single-profile result and a multi-profile result.** They're in different clocks. If you already pulled single-store data and then widen to all stores, re-pull rather than stitching.
- **Never present `createdDate` as "the store's time" without knowing which branch you're in.** In a multi-profile call, a `2026-08-24 07:01:06` on a US store is 00:01 local — reporting it as "7am" is wrong by a business day's worth of interpretation near midnight.
- **Mixed `entities` mean mixed clocks in one response.** A query with `entities: ["campaign", "aiGroup"]` returns UTC for **SP/SB** aiGroup rows (and the downstream DB's timezone for **SD** aiGroup rows) alongside (if single-profile) store-local campaign rows, in one time-sorted list. The sort itself is done on the raw string, so a mixed-clock result is not reliably chronological.
- **There are three clocks, not two.** Ad-entity rows are store-local for a single profile and **UTC for multiple profiles**; **SP/SB** managed-group rows are UTC; **SD** managed-group rows follow the **downstream database's** timezone, which is not stated anywhere. So an SP/SB-only managed-group query is safe to call UTC, while a query that can return SD managed-group rows cannot be given a single zone label at all — say which rows you could not place.
- **Choose deliberately:**
  - Want store-local times the user can match against their own console? Query **one profile at a time** and restrict `entities` to ad entities.
  - Want a comparable cross-store timeline? Query **multiple profiles**, which puts **ad-entity rows** in UTC, or convert client-side using each row's `countryCode`, and label the output as UTC. **This does not normalise managed-group rows** — SP/SB aiGroup is UTC either way, and SD aiGroup stays on the downstream DB's clock no matter how many profiles you query.
- **When you show a timestamp, label the zone** ("2026-08-24 07:01 UTC" / "2026-08-24 00:01 store time"). An unlabeled timestamp from this tool is ambiguous by construction.

Note this is a property of the log data itself; the MCP layer passes `createdDate` through unchanged and does no conversion.

### Unconfirmed: which timezone the `dateStart`/`dateEnd` *filter* boundary uses

Separate from the above: the platform spec still doesn't state which timezone `dateStart`/`dateEnd` are interpreted in when resolving a day boundary. Given the `createdDate` behavior just described, don't infer it — a request-level boundary in one zone and a returned value in another are entirely possible.

This matters most for boundary-sensitive windows ("yesterday") on non-UTC stores in multi-country queries: you can be off by up to a full day at the edges.

- When precision matters, say you're not certain which zone the boundary uses and treat results near day boundaries as approximate.
- Prefer an explicit reference point ("results for 2026-07-19") over a bare relative date ("yesterday"), so any boundary ambiguity is visible rather than baked into an unlabeled range.
