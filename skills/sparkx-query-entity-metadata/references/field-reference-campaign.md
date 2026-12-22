<!-- Split out of field-reference.md, which keeps the entity list and an index of these files. -->
# Field Reference — `get_entity_metadata` - `campaign` fields

Index and the cross-entity rules (currency, money types, which field to answer with): [field-reference.md](field-reference.md).

## campaign

**`processStatus`, `offAmazonBudgetControlStrategy` and `trafficType` are selectable readback fields only.** Per the underlying ads API, for the campaign
entity the filterable set otherwise follows the return fields (so `aiGroupId`,
`portfolioId` and `campaignStartDate`/`campaignEndDate` can all be used in `filters`, not
just the core fields below; the `campaignAi*Date` fields are placeholders and not worth
filtering on). The two tables are split for
readability only.

**Core fields:**

| Field | Type | Enum |
|---|---|---|
| campaignId | number | Internal auto-increment campaign ID; use this value for managed-group write-tool `campaignIds` and for every write route |
| profileId | string | Store profile ID. Required alongside the internal ID on every write |
| amazonCampaignId | string | Amazon campaign ID; use this value to link performance/log data, not as a managed-group write ID |
| campaignName | string | — |
| campaignType | string | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |
| campaignState | string | `enabled` / `paused` / `archived` |
| processStatus | string/null | Enriched delivery status. Selectable but **not filterable or sortable**; empty is unknown, not enabled/delivering |
| biddingStrategy | string | `legacyForSales` / `autoForSales` / `manual` / `ruleBased` |
| offAmazonBudgetControlStrategy | string/null | SP Off-Amazon strategy. Use `select: ["campaignId", "profileId", "offAmazonBudgetControlStrategy"]` to verify `MAXIMIZE_REACH` or `MINIMIZE_SPEND` after a write. An empty or missing value gives no evidence of either option. |
| trafficType | string/null | Managed-group traffic type: `branded` / `unbranded` / `competitor`; `""` = not set (old data can show `auto`); `null` on SD rows. Returned only when `select` contains it, or when `filters` has `aiGroupId` and `select` is omitted or empty. **Not filterable (`filters.trafficType` is a parameter error) or sortable.** Requested but missing from a row = the lookup failed (`meta.hint` says so): retry, never read it as "not set". Written with `save_sp_sb_ai_managed_group` `request.campaignTrafficTypes` (`sparkx-edit-ai-group`) |
| targetingType | string | `auto` / `manual` |
| costType | string | `cpc` / `vcpm` |
| isAiCreate | int | `1` / `0` |
| budgetType | string | `daily` / `lifetime`. **Sortable but NOT filterable** — it is the one campaign field where the two lists differ, so `orderBy` accepts it and `filters` rejects it. ⚠️ **SP rows store it blank** and the response falls back to `daily`; sorting uses the **stored** value, so those rows group together under the blank instead of sorting as `daily` — a sort by `budgetType` does not match the values you see |
| dailyBudget | number | Local-currency amount, e.g. `100.00` (normalized from the downstream decimal string; an unparseable value stays a string) |
| currentBudget | number | Same normalization as `dailyBudget`. **Not the same field the write path adjusts** — budget writes and their previews are based on `dailyBudget`. **`0` is not a budget of zero**: it means no AI-adjusted value is recorded for the day. Never report "this campaign's budget is 0" from this field — read `dailyBudget` |

**Campaign ID contract:** `campaignId` and `amazonCampaignId` are different identifiers.
Managed-group create/edit tools accept the internal integer `campaignId`. When starting
from an Amazon campaign ID returned by `get_ads_perf` or `get_operation_log`, filter this
entity by `amazonCampaignId`, then use the matched row's internal `campaignId`. Never
coerce a long Amazon ID into the write field or infer one identifier from the other.

**Which one to report back.** The internal `campaignId` is this platform's own primary key -
never present it to a user as "the campaign ID". Answer with `campaignName`; when an id is
actually asked for, give `amazonCampaignId`. The same split applies to every other entity
(`amazonAdGroupId`, `amazonKeywordId`, `amazonTargetId`, `amazonAdId`, `amazonPortfolioId`).
Full convention, including the three exceptions, in
[`platform-notes/naming-in-answers.md`](platform-notes/naming-in-answers.md) -> "Naming things in your answer".

**⚠️ "How much budget is left today?" - read `remainingBudget`, not `dailyBudget`/`currentBudget`.** Those two are configuration values, not a live spend ledger, and subtracting `get_ads_perf`'s today's-`Spend` does not help either, since that figure is still accumulating through the day (see PLATFORM_NOTES.md → Data freshness). Answer from the flat `remainingBudget` that every campaign row already carries (Amazon's own figure, refreshed each time another 5% of the budget is spent; the same value as `budgetUsage.remainingBudget`, so no dates are needed) and quote `usageUpdatedTime` with it. When it is null, tell the user it can't be answered reliably rather than presenting a subtraction as if it were precise.

**Flat budget usage fields - on every campaign row, no dates needed** (read-only: neither filterable nor sortable; all eight are null on archived rows; full rules in [`budget-usage.md`](budget-usage.md)):

| Field | Type | Scope | Notes |
|---|---|---|---|
| currentBudgetUsagePercentage | number / null | current | Same value as `budgetUsage.currentBudgetUsagePercentage`. **Can exceed 100** |
| remainingBudget | number / null | current | Same value as `budgetUsage.remainingBudget`; for a `lifetime` budget it is what is left for the whole life, read `budgetType` |
| budget | number / null | current | Budget Amazon recorded with the latest usage update (= `budgetUsage.budgetSnapshot`). **Not `dailyBudget`** - never combine them |
| usageUpdatedTime | string / null | current | `YYYY-MM-DD HH:mm`, store timezone (the flat fields do not name it) |
| eodBudgetUsagePercentage | number / null | yesterday close | Usage at the last record up to 23:59:59 of the previous day, store timezone. **Not today's usage** |
| eodRemainingBudget | number / null | yesterday close | `max(eodBudget × (1 - eod usage%), 0)`, row currency |
| eodBudget | number / null | yesterday close | Budget recorded with that closing record - historical, not today's budget |
| eodUsageUpdatedTime | string / null | yesterday close | Time of the record the closing values came from |

**Budget usage - only when `budgetUsageDateStart`/`budgetUsageDateEnd` are passed** (one nested `budgetUsage` object per row; neither filterable nor sortable; full rules in [`budget-usage.md`](budget-usage.md)):

| Field | Type | Scope | Notes |
|---|---|---|---|
| currentBudgetUsagePercentage | number | current | Budget used so far, `25.15` = 25.15%. **Can exceed 100** - report Amazon's value as is |
| remainingBudget | number | current | `budgetSnapshot × (1 - usage%)`, never below 0, row currency. Derives from the snapshot, **not** from `dailyBudget`, so it can be larger or smaller than the campaign's budget - seen live as a `$1.00` budget against `$97.95` remaining. Never combine it with `dailyBudget` / `currentBudget` |
| budgetSnapshot | number | current | Budget Amazon recorded with the latest usage update, after budget rules - **not** the configured `dailyBudget`, and on an AI-managed campaign not close to it either (measured: `dailyBudget` `400.00` vs a `$3.11` snapshot). It also moves within a day as budget rules act, so two records of the same day can have different denominators |
| budgetStatus | string | current | `inBudget` / `outOfBudget` (out = usage ≥ 100%). Budget state only - a **paused** campaign still reports `inBudget` |
| usageUpdatedTime | string | current | `YYYY-MM-DD HH:mm` in `timezone`. For a daily budget with no update yet today it is that day's 00:00 with usage 0% |
| lastOutOfBudgetTime | string / null | current | **Start** of the most recent out-of-budget period, `YYYY-MM-DD HH:mm` in `timezone`. `null` = no such record **in the last 30 days** (the retention window), not “never”; unaffected by the window you queried |
| timezone | string | - | The profile's IANA timezone that all times above use |
| inBudgetMinutes | number / null | window | Minutes in budget within the window. **Reconstructed, not measured** — rebuilt from the records Amazon sent plus fill-in rules (00:00 and 23:59 are synthesised when missing), so quote it as approximate; ~1 minute of per-day discrepancy is expected |
| outOfBudgetMinutes | number / null | window | Minutes out of budget within the window. Same reconstruction caveat |
| inBudgetPercentage | number / null | window | In-budget minutes ÷ **the whole selected window, its end capped at now** (not ÷ the time that has data). Days with no record count in the denominator, so **the pair does not sum to 100** and the shortfall is the no-data share. A campaign with little history is therefore diluted — **do not rank campaigns on this**, use the minutes |
| outOfBudgetPercentage | number / null | window | Same denominator. **This is the field “which campaigns are capped most” tempts you to sort by, and sorting on it is wrong** whenever the campaigns differ in how much of the window they have data for. null on all four = no known period in the window, not 0 |

**More campaign fields (also filterable):**

| Field | Type | Enum |
|---|---|---|
| campaignStartDate | **string — see date note below** | `"20260101"` *or* `"2026-01-01"`; may be `""` |
| campaignEndDate | **string — see date note below** | same; `""` when there is no end date |
| portfolioId | string | **This is the AMAZON portfolio ID, not the internal one** — see "Joining campaigns to portfolios" in [field-reference-other-entities.md](field-reference-other-entities.md) |
| aiGroupId | number | — |
| syncStatus | number | Result of pushing the campaign to Amazon: `0` still being pushed / `1` created on Amazon / `2` sync failed. Read `syncDesc` to distinguish an explicit rejection from a timeout or other error that leaves the Amazon result unconfirmed. Filterable (`in`, `notin`, `!=`, `ne`) and sortable. A successful create call only means the campaign was saved locally |
| syncDesc | string | Failure detail when `syncStatus` is `2`. It can contain an explicit Amazon rejection such as `number of non archived campaigns exceeds the limit per advertiser`, or a request error that leaves the Amazon result unconfirmed. `SUCCESS` once synced |
| campaignAiFirstOnDate | string | Placeholder - always `""` for now; not sortable (orderBy is rejected) |
| campaignAiLastOnDate | string | Placeholder - always `""` for now; not sortable (orderBy is rejected) |
| campaignAiLastOffDate | string | Placeholder - always `""` for now; not sortable (orderBy is rejected) |

**Audience fields — returned, filterable and sortable:**

| Field | Type | Notes |
|---|---|---|
| audienceId | string | The audience bound to this campaign - either pool, custom AMC or Amazon-built. **`""` means no audience is bound** - the key is always present, never omitted. SP / SB only; on SD it is permanently `""` because the campaign-level audience binding is SP/SB-only - SD targets audiences at the target level (tactic `T00030`) instead, which this field does not reflect |
| audienceBidPercentage | number | Bid uplift for that audience, `10` = +10%. **`0` does not mean "unbound"** - it is a legitimate value meaning "bound, no uplift". Unbound rows also carry `0`, so this field cannot tell the two apart |
| audienceSegmentType | string | Audience pool: `SPONSORED_ADS_AMC` (custom AMC audience) or `BEHAVIOR_DYNAMIC` (Amazon-built audience). **May be empty** - treat empty or any other value as unknown and keep the pool-confirmation flow in SKILL.md |

Both can be filtered and sorted on, and **the empty string is a real filter value, not "no
condition"**: `{"audienceId": ""}` selects the campaigns with no audience bound. The
empty-string meaning is stated in the interface contract; that the field is **filterable** is
confirmed against the implementation and not yet written there - so reading the contract alone
would lead you to think it is sort-only.

⚠️ **`{"audienceId": ""}` alone is wrong** - it sweeps in every Sponsored Display campaign,
whose `audienceId` is permanently `""` because the campaign-level audience binding is SP/SB-only
(SD targets audiences at the target level instead). Always pair it with a `campaignType` filter.

The **enriched** audience fields - `audienceName`, `audienceType`, `proximityLevel`,
`updateFrequence`, `autoUpdate`, `audienceCount` - are neither filterable nor sortable: MCP
adds them after the list call, so the downstream has never seen them.

**Is this campaign using an audience?** Test `audienceId != ""`. This covers both pools; `audienceSegmentType` may say which one, but it can be empty (see SKILL.md). Do not test for the key's
presence (it is always there) and do not test `audienceBidPercentage` (0 is ambiguous). When a
row does have an audience, the server also merges that audience's configuration into the same
row - see [`campaign-audience.md`](campaign-audience.md).


**⚠️ Date fields: the JSON *type* is certain, the *format* is not.** **campaign** dates come back as **strings** and a live sample contained **both** `"20260101"` and `"2026-01-01"` - the format is not settled, and an empty string also occurs. **portfolio** dates come back as **numbers** in `YYYYMMDD` (`0` when unset). So the type is predictable per entity and the campaign format is not. **Never normalise by stripping the dashes**, and never assume one campaign row's format applies to the next. If you need to filter on a date field **for one known campaign**, read that campaign's row first and build the filter value in **the same JSON type and shape the response actually gave you** - and pin the filter to that campaign's id so it cannot be reused across a mixed set. **Across campaigns there is no safe server-side date filter on these fields**: page to the end and compare client-side. If you cannot read first, say the filter may not match rather than presenting an empty result as "none found". (`campaignAiFirstOnDate` / `campaignAiLastOnDate` / `campaignAiLastOffDate` are placeholder fields with no settled type at all - do not filter on them.) This is different from the `dateStart`/`dateEnd` request parameters on the other two tools, which use `YYYY-MM-DD`. This tool has no `dateStart`/`dateEnd` params of its own — these are just two ordinary campaign config fields that happen to hold dates — in whatever shape the downstream stored them, and **the shapes can be mixed within one result set**. Because a filter can only be written in one shape, **do not filter a date range on these fields across campaigns**: narrow with other filters, page to the end, then parse both shapes client-side.

**Filter examples** (each is a standalone example of a `filters` value — not one combined call):
```json
{"campaignState": {"in": ["enabled", "paused"]}}
```
```json
{"campaignType": {"in": ["sponsoredProducts"]}}
```
```json
{"dailyBudget": {">=": 10, "<=": 100}}
```
```json
{"campaignName": {"like": "%brand%"}}
```
```json
{"amazonCampaignId": {"in": ["298539385213868"]}}
```
```json
{"amazonCampaignId": {"in": ["298539385213868"]}, "campaignStartDate": {">=": "20260101", "<=": "20260131"}}
```
⚠️ **Note the campaign id in that example - it is not decoration.** Filtering these date
fields is only safe for a campaign whose stored shape you have already seen. Across campaigns
the shapes can be mixed, and a filter written one way silently drops every row stored the
other, so there is no correct cross-campaign form of this filter - page to the end and compare
client-side instead. See the date note below.
```json
{"biddingStrategy": "autoForSales"}
```
