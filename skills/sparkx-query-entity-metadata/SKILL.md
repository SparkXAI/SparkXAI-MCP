---
name: sparkx-query-entity-metadata
description: >-
  Query advertising entity metadata: name, status, configuration, settings (no metrics; the only
  dated part is campaign budget usage).
  For finding entity lists, getting config details, discovering ad structure relationships,
  and for how much budget a campaign has left right now.
  Sponsored Ads (SP / SB / SD) only - for Amazon DSP use sparkx-query-dsp.
  Keywords: campaign list, campaign name, status query, AI group settings, ASIN info,
  ad group config, portfolio list, keyword list, product line, entity search,
  which ads, enabled/paused status, budget settings, bidding strategy, automation rules,
  managed group schedule, flight, seasonal plan, rule mode config, RBA rule conditions,
  budget usage, budget usage rate, remaining budget, how much budget is left, out of budget,
  over budget, budget status, budget capped, in-budget time, when did it run out of budget,
  预算使用率, 当前预算使用率, 剩余预算, 预算还剩多少, 超预算, 预算状态, 预算内时长,
  最近超预算时间, 预算跑满, 昨日日终预算使用率, 昨日日终剩余预算
metadata:
  version: 1.5.2
---

# Query Entity Metadata Skill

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

This skill maps to MCP tool: **`get_entity_metadata`**. Required scope: `amazon_sa_ads_configuration:read`.

Profile scope is resolved from the authenticated bearer token. `profileIds` is **required** — always call `get_user_authorized_context` first to obtain authorized profile IDs, then pass one or more into `profileIds`. **Every requested ID must be authorized: one unauthorized value fails the entire call** with `invalid_params` / `Requested profileIds contain unauthorized values` — nothing is silently dropped (see Platform-Wide Rules below). If the user didn't specify a store, pass **all** authorized `profileIds`. Never pass `tenantId` or `userId`; the server derives them from the token.

**`entity='aiGroup_schedule'` is stricter: it requires exactly one `profileId`.** See the dedicated section below.

**`userContext` (required)**: Each call must include a non-empty string. Preserve the user's original query as much as possible, plus the agent's reason for calling this tool. Summarize if too long, max 100 characters.

## Platform-Wide Rules

**Before using this tool, read the index [`references/platform-notes.md`](references/platform-notes.md)** and open the topic file you need — together they cover auth flow, permission scopes, error handling, pagination tables, the Ratio Metric Display Rule (including `targetAcos`), currency rules, the tool-selection decision tree, and implicit inference rules shared across all 3 read tools. That file ships inside this same skill folder, so it travels with this skill regardless of how it's packaged/installed. This SKILL.md only covers what's specific to `get_entity_metadata`.

## When to Use

Use this tool when the user needs any of the following:
- Query entity metadata (name, status, config, etc)
- Find entity lists (e.g. all enabled campaigns, AI group list, portfolios with a budget set)
- Get entity configuration info (budget settings, bidding strategy, AI group targets, current keyword bid)
- Discover ad structure relationships (which AdGroups under a Campaign, ASIN ownership, which automation rules are enabled on a campaign)
- Search entities by condition (name fuzzy match, status filter, bid/budget threshold filter)
- Count entities (e.g. how many campaigns, how many portfolios have a budget)
- **Answer budget-consumption questions about campaigns** - "how much budget is left right
  now", "which campaigns are out of budget", "when did this campaign last run out", "how much
  of last week was it capped". Current usage and yesterday's closing usage are already on every
  campaign row; capped-time and in/out-of-budget answers need `budgetUsageDateStart` / `budgetUsageDateEnd`; see
  "`entity: campaign` - budget usage" below. **`get_ads_perf` cannot answer them** - subtracting
  its `Spend` from a configured budget is wrong twice over: today's `Spend` is still
  accumulating, and `dailyBudget` is not the figure Amazon computes the usage rate against

**✅ To count matching rows, read `meta.total` - do not page.** `total` is the exact number of rows matching your filters, independent of `pageSize`. `data.rowCount` is only the current page's length and is never a total.

`total` is **omitted** when the downstream cannot supply one (notably `asin`, and `aiGroup` when its total is missing). In that case page to the end and sum `data.rowCount`, or narrow until one page fits. Entities that suppress pagination include `automationRule`, `aiGroup_schedule`, the five suggestion entities, `sdCategory`, and `categoryBrand`. The first seven and `categoryBrand` return every requested row. `sdCategory` instead caps output at 500 and reports `meta.truncated` / `meta.total`; narrow it rather than treating the cap as complete.

**Note**: This tool does NOT return performance metrics. For spend, clicks, ACOS etc, use `get_ads_perf`. It is also date-free **with one exception**: campaign **budget usage** takes `budgetUsageDateStart` / `budgetUsageDateEnd`. Budget consumption is not a performance metric and does not live in `get_ads_perf` - "how much budget is left today" is answered **here**, from Amazon's own figure, not by subtracting a delayed `Spend` from a configured budget.

**Note**: This tool does NOT return historical point-in-time snapshots — it only returns the entity's *current* configuration. There is no `asOfDate`-style parameter. If the user asks "what was the daily budget on 2026-03-26", that specific historical value cannot be retrieved with this tool; only the current value is available. Say so explicitly rather than guessing. **The one exception is campaign budget usage**: `budgetUsageDateStart` / `budgetUsageDateEnd` summarize budget status over a past window — see "`entity: campaign` - budget usage" below. They describe budget state only, not configuration history, so they still cannot answer "what was the budget set to".

**Note**: Product lines appear here only as fields on an ASIN row (`entity: asin`, nested `productLines`, filterable by `productLineParentId` / `productLineChildId`), inside the shops you pass. Route a product line question by what it asks:

- **Which product line an ASIN is in, in a named shop** - stay here: `entity: asin` with that shop in `profileIds`. `query_product_lines` `action=by_asins` refuses `profileIds` for child ASINs, and it sits behind a different scope (`amazon_sa_label:write`).
- **Which product lines hold given ASINs across shops** - `query_product_lines` `action=by_asins`.
- **The product lines themselves** (the two-level tree, the ASINs of a line, ASIN counts, creator and updater), and **creating, editing or deleting** a line or the ASINs on it - the product line tools.

The product line tools are covered in [sparkx-manage-product-lines](../sparkx-manage-product-lines/SKILL.md).

See the Tool Selection Decision Tree above if the user's ask might belong to `get_ads_perf` or `get_operation_log` instead.

## Required Parameter: `entity`

Unlike `get_ads_perf` (which infers tables from `select`), `get_entity_metadata` requires you to **explicitly declare which entity you're querying** via the `entity` parameter. Omitting it is the most common cause of a failed call (`errorType: invalid_params`).

## DSL Parameter Format

```json
{
  "userContext": "User's original query + agent's calling reason",
  "entity": "campaign",
  "profileIds": ["1234567890123456"],
  "filters": {},
  "orderBy": [{"field": "fieldName", "direction": "ASC"}],
  "select": ["campaignId", "campaignName", "campaignState"],
  "page": 1,
  "pageSize": 100
}
```

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| profileIds | array[string] | **Yes** | — | Profile IDs from `get_user_authorized_context` -> `profiles[].profileId`, **as decimal strings** (`"4404871489220462"`); IDs above 2^53 are rounded by some clients when sent as JSON numbers. JSON numbers are rejected. **All must be authorized**. `aiGroup_schedule`, `amcAudience`, `keywordGroup`, `suggestedKeyword`, `suggestedTarget`, `suggestedBid`, `sdCategory`, `categoryBrand`, `brandEntity`, `store`, `sdAudience`, `asset`, `pageAsins`, and `competitorProduct` require exactly one profile |
| entity | string | **Yes** | — | Entity type to query. Enum: `profile` / `campaign` / `adGroup` / `target` / `keyword` / `negativeKeyword` / `negativeTarget` / `productAd` / `portfolio` / `placement` / `aiGroup` / `aiGroup_schedule` / `asin` / `automationRule` / `amcAudience` / `keywordGroup` / `suggestedKeyword` / `suggestedTarget` / `suggestedBid` / `sdCategory` / `categoryBrand` / `competitorProduct` / `brandEntity` / `store` / `sdAudience` / `asset` / `pageAsins`. The last thirteen have specialized contracts below — the final five in [`references/sb-sd-creation-entities.md`](references/sb-sd-creation-entities.md); `competitorProduct` (the daily competitor report of one own parent ASIN) is summarized in [`references/field-reference.md`](references/field-reference.md), and how to use it is in `sparkx-asin-deep-dive` → Step 0b. Note: productLine info is nested inside `asin` entity results, not a separate `entity` value |
| userContext | string | **Yes** | — | User's original query + reason, max 100 chars |
| filters | object | No | {} | Filter conditions. Field names are **camelCase**, no `entity.` prefix, no `_` suffix (e.g. `campaignState`, not `campaign.campaignState_`) |
| orderBy | array[object] | No | [] | `[{"field": "fieldName", "direction": "DESC"}]`. Non-empty sorting is rejected for `aiGroup_schedule`, `automationRule`, `keywordGroup`, `suggestedKeyword`, `suggestedTarget`, `suggestedBid`, and `amcAudience`. `asin` accepts one rule with a supported field and `ASC`/`DESC`; see [field reference](references/field-reference.md) for inventory eligibility limits. Never infer global Top N from a single sorted page. |
| select | array[string] | No | all fields | Return **only** these top-level fields (no nested paths), in the given order — **plus `currency`, which is always kept when the row has one**. Unknown fields are ignored (reported via `meta.hint`). Does not affect pagination. See "Trimming fields with `select`" below |
| page | int | No | 1 | Page number (1-based). **`page` ≤ 0 is an error**, not a fallback to 1. Ignored for `automationRule`, `aiGroup_schedule`, the five suggestion entities, `sdCategory`, `categoryBrand`, `brandEntity`, `store`, `sdAudience`, `pageAsins`, and `competitorProduct`. `asset` pages normally |
| pageSize | int | No | 100 | Rows per page, max 500. **Out of range (≤0 or >500) is an error**, not clamped — floor any computed value at 1 |

## Trimming fields with `select`

When you only need a few fields, pass `select` to return just those — it noticeably shrinks the response and saves tokens. Rules:

- Field names use this tool's **plain camelCase** (e.g. `campaignState`) — **not** `get_ads_perf`'s `entity.field_` format.
- **Top-level fields only** — nested paths are not supported.
- Output order follows `select`; fields absent from a row are simply omitted; unknown field names are ignored and surfaced in `meta.hint` (with the first row's available fields).
- `select` **does not affect pagination** (`page`/`pageSize`/`hasNextPage` behave the same).
- ✅ **`currency` is the one field `select` never drops.** On a multi-profile read the server re-adds each row's `currency` after applying your projection, so you cannot accidentally strip the only thing that makes the amounts interpretable.
- ⚠️ **`profileId` is NOT preserved that way — list it yourself.** On any multi-profile query with `select`, always include `profileId`; without it two stores on the same currency produce rows you cannot tell apart, and you lose the only handle for attributing a row back to a store.
- ⚠️ **A `select` of ids alone produces rows you cannot phrase an answer from.** Answers are
  given by name, not by id (see `references/platform-notes/naming-in-answers.md` -> "Naming things in your
  answer"), so whenever the rows will be shown to a user, include that entity's label field -
  `campaignName`, `adGroupName`, `portfolioName`, `aiGroupName`, `asinTitle`, `keywordText`,
  `targetText` - plus the entity's `amazon*Id` if an id was asked for. There is no second
  chance: a field left out of `select` is simply absent from the response.
- ⚠️ **The `{field}Text` companion fields are NOT auto-included under `select`.** `select` is a strict projection: only the fields you list come back. If you still need the human-readable enum label (or will translate enums), you **must list both** the field and its `Text` companion, e.g. `["campaignState", "campaignStateText"]`. Selecting only `campaignState` returns the raw value `"paused"` — you won't get `"Paused"`.

## ⚠️ Field Naming Differs From `get_ads_perf`

This is the single most important thing to get right. `get_ads_perf` dimension fields use `entity.field_` (prefix + underscore suffix). **`get_entity_metadata` fields do NOT** — they are plain camelCase field names with no prefix and no suffix:

| Tool | Example |
|---|---|
| `get_ads_perf` (select/filters) | `campaign.campaignState_` |
| `get_entity_metadata` (filters/orderBy) | `campaignState` |

Do not copy the `get_ads_perf` field format into this tool — it will fail.

## `entity` Enum Values, Fields by Entity

**See [`references/field-reference.md`](references/field-reference.md)** for the complete field dictionary: entity enum values and backing providers, and all per-entity field tables, including `sdCategory` and `categoryBrand`, with filterable fields, enums, and usage examples.

**See [`references/sb-sd-creation-entities.md`](references/sb-sd-creation-entities.md)** for the five entities that exist to feed Sponsored Brands and Sponsored Display creation: `brandEntity`, `store`, `pageAsins`, `asset`, `sdAudience`. They return Amazon-side ids you cannot construct, two of them only work in sequence, and `sdAudience` cannot be paged despite the hint that says otherwise.

## `entity: aiGroup_schedule` — managed-group schedules (special contract)

Reads the schedule ("flights", seasonal plans) of **one** AI managed group. Its calling contract is different from every other entity — the generic rules in this file do not apply as-is.

```json
{
  "userContext": "Show the schedule for managed group 29123",
  "entity": "aiGroup_schedule",
  "profileIds": ["2618208845223116"],
  "filters": {"aiGroupId": 29123}
}
```

| Rule | Detail |
|---|---|
| `profileIds` | **Exactly one**, and authorized. Zero/many → `aiGroup_schedule query requires exactly one authorized profileId` |
| `filters` | **Must contain `aiGroupId` and nothing else.** Missing → `aiGroup_schedule query requires filters.aiGroupId`; extra keys → `aiGroup_schedule query only supports filters.aiGroupId` |
| `aiGroupId` value | A single positive integer. `29123`, `[29123]`, and `{"in": [29123]}` are all accepted; multiple IDs are not |
| Pagination | **Ignored.** Returns every schedule for that group in one call. The response omits `page`, `pageSize`, `hasNextPage` |
| `orderBy` | **Rejected** if non-empty → `aiGroup_schedule does not support orderBy; omit this parameter.` Omit it or pass `[]` |

Consequences for how you use it:
- **Don't try to page it**, and don't apply the "count by looping pages" rule from the counting section above — `rowCount` here *is* the total number of schedules for the group.
- **One group per call.** To cover several groups, call once per `aiGroupId`, serially.
- Get `aiGroupId` from `entity: aiGroup` first (or from the user). It's the internal ID, same as `aiGroup.aiGroupId`.
- To find schedules across stores, loop stores one at a time — you cannot pass multiple `profileIds`.

Schedules define time-boxed overrides of the group's settings: a fixed date window (`timeType=1`) or a weekly repeat (`timeType=2`). Weekly schedules inherit `optimizeType`/`acos`/`aiPersonality` from the parent group rather than carrying their own — so when reporting a weekly schedule, read those three from the group, not the schedule row. Writing schedules is a separate tool (`save_sp_sb_ai_group_schedule`, SP/SB only) and is out of scope for this read skill.

## `entity: aiGroup` — you get the *currently effective* config, not the raw record

**`entity: aiGroup` returns the *currently effective* config, not what was configured.** Read [`references/ai-group-effective-config.md`](references/ai-group-effective-config.md) before reporting any managed-group setting. These three cost you a wrong answer with no error, so they stay here:

- **A missing field means "not in effect right now"** - not "not configured", and never "a write failed".
- **`aiAutomation.{ruleType}.status` is a mode discriminator, not an enable switch.** A rule can be on and still be absent from `aiAutomation`.
- **Never read an empty `aiAutomation` on its own** as "no automation".

## `entity: campaign` - audience configuration arrives on its own

**Campaign rows carry their bound audience, and its configuration is merged in for you.** Read [`references/campaign-audience.md`](references/campaign-audience.md) before answering anything about audiences. The guards that fail silently:

- **`audienceId != ""` is the only test for "is an audience bound".** The key is always present, and **`audienceBidPercentage: 0` is ambiguous** - bound-with-no-uplift and unbound both read `0`. Never derive the unbound set by subtraction.
- **`audienceSegmentType` is on the row but can come back empty** - treat empty as unknown, never as a pool.
- **A row with an audience but no configuration is "unknown", not "broken"** - do not report it as unbound or invalid.
- **An SD campaign's blank `audienceId` does not mean SD has no audiences** - SD targets them one level down, as a `T00030` target. Read its targets, not this field.
- **Auto-update is `autoUpdate` (`0`/`1`), not the presence of `updateFrequence`**, and the enriched enums are **raw values, not display text**.

## `entity: campaign` - budget usage

**Two layers on campaign rows.** Every row carries eight flat, read-only fields with no parameters needed: current `currentBudgetUsagePercentage`, `remainingBudget`, `budget`, `usageUpdatedTime`, and yesterday-closing `eodBudgetUsagePercentage`, `eodRemainingBudget`, `eodBudget`, `eodUsageUpdatedTime`. The nested `budgetUsage` object (capped state, last capped time, in/out-of-budget minutes) arrives only when you pass the two date parameters. Read [`references/budget-usage.md`](references/budget-usage.md) before answering "how much budget is left" or "which campaigns are capped". These guards stay here because each one produces a confident wrong answer rather than an error:

- **The flat fields are null for archived campaigns and when no data exists - never 0% and never "in budget".** `meta.hint` counts the archived rows that were nulled; report null rows as unavailable.
- **Flat `budget` is not `dailyBudget`.** It is the budget Amazon recorded with the usage update (the same figure as `budgetUsage.budgetSnapshot`). Never compute a percentage, spend or remainder by mixing it with `dailyBudget` / `currentBudget`.
- **`eod*` is yesterday's closing state, not today's.** A daily budget resets to 0% at the store's local midnight, so never present `eodBudgetUsagePercentage` as the current usage.
- **None of the eight flat fields can be filtered or sorted** - filter or rank on the returned rows instead.
- **A `select` that names none of the eight cancels them too.** They arrive with no parameters, but only while you let the row come back whole: on `entity: campaign`, passing a non-empty `select` that mentions none of the eight skips the budget-usage lookup entirely, so none of them is in the response. Trimming fields with `select` and then reading a budget figure is the way to get an empty answer out of a store that has one - name the fields you want, or omit `select`.
- **`budgetUsage: null` is never 0% and never "in budget"** - archived campaign, no Amazon Marketing Stream data, or a failed lookup. `meta.hint` counts each; report those rows as unavailable.
- **A `select` that omits `budgetUsage` silently cancels the lookup** - the dates are still validated, but nothing is fetched and `meta.hint` says nothing. If you pass `select` at all, `"budgetUsage"` must be in it.
- **Never rank or threshold on `outOfBudgetPercentage`.** Its denominator is the whole selected window, so a campaign with little history is diluted and sinks below an older one that was capped less. Rank on `outOfBudgetMinutes`.
- **Never combine `budgetUsage` with `dailyBudget` / `currentBudget`.** The percentage is against `budgetSnapshot`, which on a managed campaign can differ from `dailyBudget` by two orders of magnitude.
- **`currentBudgetUsagePercentage: 0` alongside spend today is normal.** It is the latest value, not a window aggregate - but it only moves per ~5% of budget consumed, so **quote `usageUpdatedTime` with it** instead of calling it live or stale.
- **`lastOutOfBudgetTime: null` means "no record in the last 30 days", not "never"**, and a non-null value is the **start** of the last capped period, not proof it is capped now.

## Filtering by label - a different code path, with its own limits

`filters.campaignLabel` (only `entity: campaign`) and `filters.keywordLabel` (only
`entity: keyword`) select rows by label. Using either on another entity is refused outright:
`campaignLabel filtering requires entity=campaign` / `keywordLabel filtering requires entity=keyword`.

**They take label IDs, never names.** Resolve a name with `query_labels` first (its own tool,
under the `amazon_sa_label:write` scope - there is no read-only label scope, so a user who can
read labels can also write them). A non-string id is refused with
`<field> requires label ID strings.`

| | `campaignLabel` | `keywordLabel` |
|---|---|---|
| one ID, or an array | matches **any** of them | matches **any** of them |
| `{"and": [IDs]}` | **refused** - campaign takes a string or an array only | matches **all** of them |
| combines with | `campaignType`, `campaignState`, `portfolioId`, `campaignName` | `campaignType`, `keywordState`, `matchType`, `keywordText` |
| `pageSize` | **at most 200**, not the usual 500 | **at most 200** |
| ordering | `campaignId` (default) or `campaignName` | `keywordId` (default) or `keywordText` |

- **The 200 cap is an error, not a clamp**: `Page size for campaignLabel filtering must be at
  most 200.` A paging loop written against the usual 500 fails on its first call.
- **The ordering whitelist is an error too**, and it is narrower than it looks: the ID keys in
  the usual paging advice work, but `profileId` does not, so the two-key
  `profileId` + `campaignId` sort this skill recommends elsewhere **cannot be used here**. One
  key, from the two allowed. Omitting `orderBy` defaults to the ID key.
- **Any other filter is refused** with the allowed list in the message - the two whitelists
  above are the whole set, not examples.
- A label the user cannot reach fails the call as an authorization error, not as zero rows.
- **The label path skips the edit-metadata lookup, and the response does not admit it.** On a
  label-filtered `entity: campaign` query the server does not run the enrichment that fills
  `processStatus` and `offAmazonBudgetControlStrategy`, yet it still lists both as supported
  `select` fields. A blank there is "not fetched", **never** "off" or "not configured". When you
  need either value, take the campaign IDs the label filter returned and re-read them with an
  ordinary `get_entity_metadata` call. `keywordLabel` is unaffected - the keyword entity has no
  edit-metadata fields to begin with.

## Category and brand ids for product targeting

`sdCategory` returns the marketplace category tree flattened into rows. It requires exactly
one profile and at least one narrowing filter: non-blank `keyword`, `parentCategoryId`, or
`level`. `targetableOnly` alone is not enough. Filters are single-valued; pagination and
sorting are ignored. Category ids are strings. More than 500 matches sets
`meta.truncated=true` and `meta.total`; narrow again and never guess unseen ids.

`categoryBrand` requires exactly one profile and a single `filters.categoryId` from
`sdCategory`; optional `keyword` narrows brand names. It returns string `brandId`,
`brandName`, and a copyable `targetExpression`. The chain is:
`sdCategory -> categoryBrand -> create_sp_ad_group/create_sp_sb_campaign`.

These entities use the td-api category service. `service_unavailable` with
`service: td-api` means its platform credential was rejected: do not retry and never invent
category or brand ids.

## Suggestion entities - a different contract from everything above

**The suggestion entities (`amcAudience`, `keywordGroup`, `suggestedKeyword`, `suggestedTarget`, `suggestedBid`) follow a different contract from every entity above.** Read [`references/suggestion-entities.md`](references/suggestion-entities.md) before calling one - it carries the mandatory filter per entity, and getting that wrong is an error you will see. What you will **not** see is:

- **They are recommendations, not account state.** `suggestedKeyword` does not tell you which keywords a campaign actually runs; use the `keyword` / `target` entities for that.
- **A missing `suggestedBid` means no suggestion was obtained** - not a bid of zero.
- **An empty auto-mode result is not proof the products cannot be advertised.**
- **Request and response field names differ** on these entities; do not assume what you sent is what comes back.

## Filtering by an id: the field decides the id space, and a mismatch fails silently

Both id spaces are filterable. The field and the value must agree, and the only reliable signal
is **the field name the value came out of** - not its digit length, and not which tool returned
it. A mismatch is a valid filter that matches nothing: zero rows, no error. Per-entity id fields
and the traps are in [`references/ids-and-money.md`](references/ids-and-money.md) - read it before
filtering on any id.

## AdsList filter and sort rules (enforced - you get an error, not a silent fallback)

These apply to the AdsList entities only - `profile`, `campaign`, `adGroup`, `target`, `keyword`,
`negativeKeyword`, `negativeTarget`, `productAd`, `portfolio`, `placement`. The other entities
have their own validations; check the entity's own section. A rule broken here comes back as an
error, not as a silent fallback. **Read
[`references/filter-and-sort-rules.md`](references/filter-and-sort-rules.md) before you build
`filters` or `orderBy` for these entities.**

## Money is per store

AdsList configuration amounts (campaign daily budget, ad group default bid, target / keyword bid,
portfolio budget, profile budget cap) stay in each profile's **local currency and are never
FX-converted**. Prefer each row's own `currency`; `meta.currency` is only a fallback, and a `USD`
there may mean the lookup failed. Never sum amounts across stores or label a multi-store total as
USD. Which entities carry which currency field: [`references/ids-and-money.md`](references/ids-and-money.md).

## Filter Syntax

Field names are **camelCase, no prefix/suffix** (different from `get_ads_perf`!).

```json
{
  "campaignState": "enabled",
  "campaignId": [123, 456],
  "campaignName": {"like": "%test%"}
}
```

**Amazon IDs in filters are decimal strings.** `amazonCampaignId`, `amazonAdGroupId`, `amazonTargetId`, `amazonKeywordId`, `amazonAdId`, `amazonPortfolioId`, a `campaign`'s `portfolioId` (the Amazon portfolio ID), an `automationRule`'s `amazonCampaignId` and an `aiGroup`'s `portfolioId` take strings, e.g. `{"amazonCampaignId": {"in": ["298539385213868"]}}` - Amazon IDs above 2^53 are rounded by some clients when sent as JSON numbers. No negative values, no leading zeros. Any other filter value sent as a JSON number above 9007199254740991 is rejected; send it as a string. Internal IDs (`campaignId`, `adGroupId`, a `portfolio` row's own `portfolioId`, ...) stay numbers. In responses, a `campaign` row's `portfolioId` and an `automationRule` row's `amazonCampaignId` are strings.

**There are no `AND` / `OR` nodes on this tool.** `filters` is a flat field map: every key is
treated as a field name, so an `AND` or `OR` key is sent downstream as a field and rejected
(`filters field not in whitelist`). Consequences:

- **Multiple fields are implicitly ANDed** - just list them, as above.
- **`OR` across different fields cannot be expressed.** Run one query per branch and merge the
  rows yourself. **Do not de-duplicate on the internal id alone** - it is not unique across
  stores, ad types or the physical tables behind some entities. De-duplicate using **that
  entity's documented identity fields**. For entities that have an internal id, use at least
  `profileId` + that internal id, adding `campaignType` and the entity's own discriminator
  (`matchType`, `businessType`) where the entity returns them. Exceptions:
  - `profile` - identity is `profileId` (no internal id of its own)
  - `asin` - `profileId` + `asin` + `sku` (no internal id; one ASIN can have several SKUs)
  - `placement` - `profileId` + `campaignId` + `placement`
  - `automationRule` - `amazonCampaignId` (it returns no `profileId`)
- `OR` over *one* field's values is just `in`: `{"campaignState": ["enabled", "paused"]}`.
- (`get_ads_perf` *does* support `AND` / `OR` nodes. Do not carry its filter shape over here.)

**Supported operators**:

| Operator | Meaning | Backend op | Usage |
|---|---|---|---|
| `=` (bare value) | Equals | eq | `{"campaignState": "enabled"}` |
| `!=` | Not equals | ne | `{"campaignState": {"!=": "archived"}}` |
| `like` | Fuzzy match | like (case-insensitive) | `{"campaignName": {"like": "%test%"}}` |
| `in` | In list | in | `{"campaignState": {"in": ["enabled", "paused"]}}` |
| `notin` | Not in list | notin | `{"campaignState": {"notin": ["archived"]}}` |
| `>=` + `<=` | Closed range | between | `{"dailyBudget": {">=": 10, "<=": 100}}` — the **only** legal two-operator combination, and the only way to use either bound: **a lone `>=` or `<=` is rejected** |
| `>`, `<` | **Rejected** | — | Strict comparison is not supported; use `>=` / `<=` and drop boundary rows yourself. See "Filter, sort and paging rules" |

**Note on `like`**: any `%` you include is stripped and replaced with an automatic leading+trailing `%` — the match is always "contains" regardless of where you place `%`.

**`ilike` is not supported by this tool.** The filter operators accepted here are `in`, `notin`, `like`, `!=` / `ne`, `>=` and `<=`; anything else is rejected as `Unsupported filter operator for field '<field>': [...]`, which echoes what you sent and, for an unknown operator, then lists the supported forms (a bare value for equality, an array or `{"in": [...]}`, `{"notin": [...]}`, `{"like": "..."}`, `{"!=": v}` / `{"ne": v}`, or `{">=": a, "<=": b}` together); operator keys are case-sensitive. A **lone `>=` or `<=`** gets the same message prefix but **no list of supported forms** and no hint about the missing pair: always send both bounds together. Do not carry `ilike` over from `get_ads_perf` - the two tools handle text matching differently; here `like` already matches case-insensitively (see the table above), so there is nothing for `ilike` to add.

## Enum "Text" Companion Fields

For enum-valued fields, the response **automatically appends a human-readable `{field}Text` companion field** — but **only when you do NOT use `select`**. If you pass `select`, this auto-append does not happen; you must list each `xxxText` field explicitly (see "Trimming fields with `select`" above). Example (no `select`):
```json
{
  "campaignState": "enabled",
  "campaignStateText": "Enabled",
  "campaignType": "sponsoredProducts",
  "campaignTypeText": "Sponsored Products",
  "biddingStrategy": "autoForSales",
  "biddingStrategyText": "SP Dynamic bids - up and down"
}
```

Fields that get this treatment: all `*State` fields (campaignState/adGroupState/targetState/portfolioState/productAdState/keywordState/negativeKeywordState/negativeTargetState), all `*ServingStatus` fields, `campaignType`, `biddingStrategy`, `targetingType`/`targetMatchType`/`matchType`, `placement`, `costType`/`budgetType`/`portfolioBudgetType`, `aiStatus`/`aiTargetType`/`aiPersonality`, `asinInventoryStatus`/`asinSpEligibilityStatus`/`asinIsDelete`, generic `xxxStatus` (0/1) flags, `countryCode`, `isAiCreate`/`sdBidOptimization`/`profileUseBudgetCap`, `negativeTargetType`.

**Never require a `Text` companion to exist.** `businessType` and `tableType` are *not*
translated — there is no `businessTypeText`. And the set of `Text` columns for a page is
decided from the **first row only**: if row 0 happens to omit a key, no row in that page
gets its `Text` column. Render the values you actually received.

Customer-display exception: for managed-group `aiPersonality`, keep the raw numeric level `1`-`5`
as the displayed value. Do not substitute its `Text` companion; see the managed-group display guide.

**Exception**: `automationRule.enabledRuleNames` is already a human-readable string array — there is no separate `Text` field for it.

## Response Structure

```json
{
  "isError": false,
  "toolName": "get_entity_metadata",
  "data": {
    "rows": [
      {
        "campaignId": 826117,
        "amazonCampaignId": "298539385213868",
        "campaignName": "Brand-SP-Auto-US",
        "campaignType": "sponsoredProducts",
        "campaignState": "enabled",
        "biddingStrategy": "autoForSales",
        "targetingType": "auto",
        "dailyBudget": 50.00,
        "currentBudget": 0.00,
        "profileId": "4404871489220462",
        "portfolioId": "12345",
        "aiGroupId": 501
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
entity-specific warning comes first, followed by the shared interpretation boundary.

| Field | Type | Description |
|---|---|---|
| `isError` | boolean | Top level. Whether the call errored — check this before reading rows |
| `toolName` | string | Top level |
| `requestId` | string | **Top level.** Trace ID — quote it when reporting a failure to the user. May be absent locally |
| `data.rows` | array[object] | Result rows — fields depend on `entity` |
| `data.rowCount` | int | Row count **on the current page**, never a total |
| `meta.page` / `meta.pageSize` | int | Pagination state, echoing your request (they echo it even on a zero-row response). **Absent** for `aiGroup_schedule`, `automationRule` and the five suggestion entities (`amcAudience` / `keywordGroup` / `suggestedKeyword` / `suggestedTarget` / `suggestedBid`), which are non-paginated |
| `meta.total` | int | **Exact** number of matching rows - use this to count, never page for it. **Omitted** when the downstream supplies none (`asin`; `aiGroup` when unknown) and on non-paginated entities |
| `meta.hasNextPage` | boolean | Whether more pages exist. **Absent** for the non-paginated entities |
| `meta.effectiveProfileIds` | array[string] | Profile IDs the query ran against — an echo of your request (unauthorized IDs fail the call outright), minus duplicates |
| `meta.currency` | string | **Single**-profile query only — that store's resolved currency code. **Omitted on a multi-profile query** (and whenever a row's currency is unresolved); use each row's own `currency`. See "Money is per store" |
| `meta.hint` | string | Always present on success. Read every sentence. Entity-specific notices may include currency, unstable order, unresolved fields, truncation or unknown select fields; the shared interpretation boundary is appended last |

On error, the response instead follows the shared error envelope described in Platform-Wide Rules above (all errors use a single top-level `errorType`, tool and pipeline alike). A missing `entity` param surfaces as `errorType: invalid_params`.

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

- `entity` is **required** — this is the #1 cause of failed calls. Do not call this tool without it. Enum includes `aiGroup_schedule` (managed-group schedules)
- Each page returns up to `pageSize` rows (max 500); use `page` to page and `meta.hasNextPage` to continue. **To count rows use `meta.total` when present; when it is absent, page to the end and sum `rowCount`** — see "Filter, sort and paging rules". Exceptions: `automationRule`, `aiGroup_schedule` and the five suggestion entities (`amcAudience` / `keywordGroup` / `suggestedKeyword` / `suggestedTarget` / `suggestedBid`) ignore pagination entirely. An out-of-range `pageSize`/`page` is an **error**, not clamped
- `profileIds` is **required**. Always call `get_user_authorized_context` first. If the user doesn't name a store, pass all authorized `profileIds`
- **Every requested `profileId` must be authorized** — one bad value fails the whole call. `aiGroup_schedule` additionally requires exactly one
- `aiGroup` results are a **projection of the currently effective config** (trimmed by ad type, then reduced to what's actually in effect) — an absent field means "not in effect", not "unset" and not "write failed". See the dedicated section above
- Rule-mode (RBA) rule configuration **is readable** under `aiGroup`'s `aiAutomation.{ruleType}`; you **cannot author or edit** rule conditions / actions through any MCP tool, but applying a platform template (`save_sp_sb_ai_managed_group` with `templateId`) carries the template's own Rule-mode rules into the group - rules 4 / 5 in Rule mode are rejected
- No `dateStart`/`dateEnd` or `metrics` needed — and no historical/point-in-time snapshot capability either (no date params of any kind on this tool)
- `groupBy` is not applicable here — this tool returns entity rows, not aggregates
- User says "ASIN" -> default to child ASIN, use entity `asin`, field `asin`
- `profile` **can** be queried standalone as its own entity
- `automationRule` **requires** `amazonCampaignId` in filters, and does not support sort/pagination
- `automationRule` is an enabled-type lookup, not a template/configuration query. There is no current metadata entity for listing the account's standalone automation templates or reading their full configuration
- Product inventory rules are associated at SKU/product level and are not exposed by the campaign-scoped `automationRule` entity or managed-group `aiAutomation`; do not report them as absent based on either query
- `campaignStartDate`/`campaignEndDate` are **strings with no guaranteed format** — a live sample held both `"20260101"` and `"2026-01-01"`, `""` occurs, and **both shapes can appear in one result set**. So **do not filter a date range on them across campaigns** (a filter matches one shape and silently drops the other) — narrow with other filters, page to the end, parse client-side. Before reusing either value as `dateStart`/`dateEnd` on the other two tools, parse it and emit `YYYY-MM-DD` - one of the two shapes already is that, the compact one needs converting, and you cannot tell which you have without looking
- For campaign rows, `campaignId` is the internal integer ID used by managed-group write tools; `amazonCampaignId` is the Amazon ID used to link performance/log data. Never substitute one for the other
- `asin` was the first entity to carry a per-row `currency`; multi-profile reads now follow that same pattern across entities — always prefer a row's own `currency` over any envelope-level value
- When querying across multiple `profileIds`, verify whether the entity's rows carry a `profileId` field (e.g. `asin` does); if not, query per-profile or cross-reference before merging
- `targetAcos` (aiGroup entity) is confirmed ×100/percentage, same as performance `ACOS` — don't re-scale, but append `%` when presenting it
- Only use field names listed in this doc's per-entity tables; never invent field names
- Field naming here (camelCase, no prefix/suffix) is **different** from `get_ads_perf` (`entity.field_`) — do not mix the two conventions
- **Do not pass null as a filter value** — it returns `invalid_params`. This tool has no `isNull`/`isNotNull` operator; to drop a constraint, simply omit the field.
- On error, check `errorType` and handle per the guidance above

## Reference Docs

- Shared cross-tool behavior (auth, errors, pagination, currency, ratio-metric display rule, decision tree, inference rules): [`references/platform-notes.md`](references/platform-notes.md)
- Field dictionary (entity enum values, per-entity field tables, filterable fields, enums): [`references/field-reference.md`](references/field-reference.md)
- Per-entity deep dives — the entry point above keeps only the guards that fail silently; the full contract for each is here:
  - [`entity: aiGroup` effective config](references/ai-group-effective-config.md)
  - [`entity: campaign` audience configuration](references/campaign-audience.md)
  - [`entity: campaign` budget usage](references/budget-usage.md)
  - [Suggestion entities](references/suggestion-entities.md)
  - [SB / SD creation entities (`brandEntity` / `store` / `pageAsins` / `asset` / `sdAudience`)](references/sb-sd-creation-entities.md)
- Enum i18n (ZH/EN/JA display labels for all enum values — use this when presenting enum fields to the user or translating between API values and localized display text): [`references/metadata-enum-i18n.md`](references/metadata-enum-i18n.md)
- Automation-rule reading guide (query-surface boundary, mode detection, rule semantics, conditions/actions/schedules): [`references/automation-rule-reading.md`](references/automation-rule-reading.md)
- Managed-group customer display (localized UI labels, product sections, rule names, output shape): [`references/managed-group-display.md`](references/managed-group-display.md)
- Query examples:
  - [Basic entity list query](references/example-meta-only.md)
  - [Filtered campaign list](references/example-campaign-filter.md)
  - [AI group metadata query](references/example-ai-group-metadata.md)
  - [AI group schedule query (`aiGroup_schedule`)](references/example-ai-group-schedule.md)
  - [ASIN metadata (with parent ASIN + product line)](references/example-asin-metadata.md)
  - [Enabled automation-rule type lookup](references/example-automation-rule.md)
