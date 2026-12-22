<!-- Split out of field-reference.md, which keeps the entity list and an index of these files. -->
# Field Reference — `get_entity_metadata` - all other entities

Index and the cross-entity rules (currency, money types, which field to answer with): [field-reference.md](field-reference.md).

## profile

**Return fields**: `profileId`, `profileName`, `countryCode` (enum: `US`/`CA`/`MX`/`UK`/`DE`/`FR`/`IT`/`ES`/`JP`/`NL`/`AU`/`SG`/`BR`/`SE`/`AE`/`PL`/`IN`/`TR`/`SA`/`BE`/`EG`/`ZA`), `profileDailyBudgetCap`, `profileUseBudgetCap`

**Filterable**: `profileName` (`like` only) — e.g. `{"profileName": {"like": "%star%"}}`

## adGroup

| Field | Type | Enum |
|---|---|---|
| adGroupId | number | — (internal ID) |
| amazonAdGroupId | string | Amazon ad group ID — the bridge from `get_ads_perf` / `get_operation_log` back to the internal `adGroupId` |
| profileId | string | — |
| campaignType | string | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` — required on writes |
| campaignId | number | **Internal** parent-campaign id. ⚠️ This entity returns **no `amazonCampaignId`** — to report the parent campaign (by name, or by its Amazon id) read the `campaign` entity keyed on this value. Never pass this number off as the Amazon campaign id |
| adGroupName | string | — |
| adGroupState | string | `enabled` / `paused` / `archived` |
| processStatus | string/null | This ad group's enriched delivery status, not its parent's. Selectable but **not filterable or sortable**; empty is unknown |
| defaultBid | number | Local-currency amount, e.g. `0.50` (normalized from the downstream decimal string; an unparseable value stays a string) |
| sdBidOptimization | string | `clicks` / `conversions` / `reach` (SD only) |

## target

| Field | Type | Enum |
|---|---|---|
| targetId | number | — (internal ID) |
| amazonTargetId | string | Amazon target ID — the bridge from `get_ads_perf` / `get_operation_log` back to the internal `targetId` |
| profileId | string | — |
| campaignType | string | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |
| adGroupId | number | — |
| campaignId | number | — |
| targetText | string | — |
| targetMatchType | string | Product: `asinSameAs` / `asinExpandedFrom` / `asinCategorySameAs`. Automatic: `queryHighRelMatches` / `queryBroadRelMatches` / `asinSubstituteRelated` / `asinAccessoryRelated`. Audience / SD expressions: `similarProduct` / `exactProduct` / `relatedProduct` / `audienceSameAs`. **Keyword match types (`exact`/`phrase`/`broad`) are NOT values of this entity** - see the note below |
| targetState | string | `enabled` / `paused` / `archived` |
| **targetBid** | string | Current bid, **decimal string** e.g. `"1.20"` — the field to filter on for bid ranges. `>` / `<` are rejected; use `>=` / `<=` |

**Keywords and negatives are separate entities - do not look for them here.** None of `targetMatchType`'s enum values represent a keyword or a negative-targeting variant. Use `entity: "keyword"`, `entity: "negativeKeyword"` or `entity: "negativeTarget"` instead (documented below). Querying `target` with `targetMatchType in ["exact","phrase","broad"]` returns **zero rows** - keywords are not in this entity.

`get_operation_log` still only tells you *when* a negative was added or removed; the three entities below are the queryable current snapshot.

**Careful with `similarProduct` and its siblings.** `EnumTranslator` gives them display labels like *"Auto-Similar Product" / "自动-相似商品"*, but the data layer classifies `similarProduct` / `exactProduct` / `relatedProduct` / `audienceSameAs` as **audience** expressions (Sponsored Display), not automatic targeting. **A display label containing "Auto-" does not mean the write tool's `targetType=auto`** - `targetType=auto` accepts Sponsored Products only, so these values go to `targetType=product`. Only `queryHighRelMatches`, `queryBroadRelMatches`, `asinAccessoryRelated` and `asinSubstituteRelated` map to `auto`.

## productAd

| Field | Type | Enum |
|---|---|---|
| **productAdId** | number | — (internal id — this is the one write tools need) |
| amazonAdId | string | — (Amazon-side id, 15-19 digits — not usable for writes) |
| profileId | string | — |
| campaignType | string | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |
| adGroupId | number | — |
| campaignId | number | — |
| asin | string | — |
| sku | string | — |
| productAdState | string | `enabled` / `paused` / `archived` |

## keyword

| Field | Type | Enum |
|---|---|---|
| **keywordId** | number | — (internal id) |
| profileId | string | — |
| campaignType | string | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |
| amazonKeywordId | string | — (Amazon-side id) |
| adGroupId | number | — |
| campaignId | number | — |
| keywordText | string | — (see the `group` note below) |
| matchType | string | `exact` / `phrase` / `broad` / `group` / `theme` |
| keywordState | string | `enabled` / `paused` / `archived` |
| keywordBid | number | Configured bid — a **number** here, unlike most money fields |
| **keywordCurrentBid** | number | The AI-adjusted current bid (a **number**, unlike most money fields). **`0` is not a bid** — it means no AI override is recorded, and on some stores every keyword reads `0`. **Never use it as the basis for a bid change without checking for `0` first**; fall back to `keywordBid` |

- When `matchType = "group"`, `keywordText` is **not plain text**: it is a JSON string of the
  form `[{"type":"keywordGroupSameAs","value":"..."}]`. Don't show it raw to a customer and
  don't substring-match it as a keyword.
- When `matchType = "theme"` (SB only), `keywordText` is an enum-like value such as
  `KEYWORDS_RELATED_TO_YOUR_LANDING_PAGES`.

## negativeKeyword

| Field | Type | Enum |
|---|---|---|
| **negativeKeywordId** | number | — (internal id) |
| profileId | string | — |
| campaignType | string | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |
| **businessType** | string | `campaign` / `adgroup` — note the lowercase `g`, unlike the `adGroup` entity name |
| tableType | string | `campaign_negative_keyword` / `negative_keyword` — the raw source column `businessType` is derived from |
| amazonKeywordId | string | — |
| adGroupId | number | — (meaningless on campaign-level rows) |
| campaignId | number | — |
| keywordText | string | — |
| matchType | string | `negativeExact` / `negativePhrase` |
| negativeKeywordState | string | `enabled` / `paused` / `archived`. ⚠️ **A value you read is not necessarily one you can write back**: on `sponsoredBrands` rows `paused` can be read but **cannot be set** - that write is rejected for the whole batch. See `edit-ads` |

Campaign-level and ad-group-level negatives live in two different tables, so `businessType`
is part of the row's identity, not decoration.

## negativeTarget

| Field | Type | Enum |
|---|---|---|
| **negativeTargetId** | number | — (internal id) |
| profileId | string | — |
| campaignType | string | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |
| amazonTargetId | string | — |
| adGroupId | number | — |
| campaignId | number | — |
| negativeTargetText | string | — (the ASIN, or the brand id) |
| negativeTargetType | string | `asinSameAs` / `asinExpandedFrom` / `asinBrandSameAs` |
| negativeTargetState | string | `enabled` / `paused` / `archived` |

There is no `matchType` and no `businessType` on this entity. `negativeTargetState` (this
entity's status) is unrelated to `negativeTargetStatus`, which is a managed-group on/off
setting.

## Filtering and id types on these three entities

- **Every returned field is filterable** on `keyword`, `negativeKeyword` and `negativeTarget`.
- Internal ids (`keywordId`, `adGroupId`, `campaignId`, ...) come back as **numbers**;
  `profileId` and the Amazon-side ids (`amazonKeywordId`, `amazonTargetId`) are **strings**.
  Write tools want the internal ids as numbers and `profileId` as a string.
- When reading rows for a write, filter on **that entity's own state field** -
  `keywordState`, `negativeKeywordState`, `negativeTargetState` (there is no generic `state`,
  and an unknown filter field is a hard error) - e.g.
  `{"keywordState": {"in": ["enabled", "paused"]}}`. This surfaces archived rows up front;
  the write side refuses the whole batch for an archived object, and refuses it again if it
  cannot verify the state.

## Joining campaigns to portfolios

`portfolioId` means **different things on different entities**, and joining them naively
matches an unrelated row or nothing at all, with no error:

- `campaign.portfolioId` = the **Amazon** portfolio ID
- `portfolio.portfolioId` = the **internal** ID; its Amazon ID is `portfolio.amazonPortfolioId`

**Correct join:** `campaign.portfolioId` -> `portfolio.amazonPortfolioId`, **and constrain both
queries to the same `profileId`** (Amazon IDs are only unique within a store).

**Both sides are strings.** `campaign.portfolioId` and `portfolio.amazonPortfolioId` both come
back as decimal strings (the server stringifies a `campaign` row's `portfolioId` because it holds
an Amazon ID), so compare them as strings - no conversion needed. Do not convert either side to a
number: Amazon IDs above 2^53 are rounded by some clients. (Only `portfolio.portfolioId`, the
internal ID, is a number - and it is not a join key for `campaign.portfolioId`.)

## Field-name traps across these entities

- The match column is `matchType` on `keyword` / `negativeKeyword`, but **`targetMatchType`**
  on `target`. `negativeTarget` uses `negativeTargetType`. A wrong name fails the downstream
  field whitelist, so it errors rather than silently returning nothing — but it does fail.
- Each of these entities has its own state column name (`keywordState`,
  `negativeKeywordState`, `negativeTargetState`) — there is no generic `state`.

## Performance data lives under a different entity

These three entities are **metadata only**. `get_ads_perf` does not accept `keyword`,
`negativeKeyword` or `negativeTarget` as a `factEntity`:

- **Keyword performance** -> `get_ads_perf(factEntity="target", queryType="keyword")`. In the
  performance tool keywords sit under `target`; in *this* tool they do not (`target` returns
  zero rows for `exact`/`phrase`/`broad`). The two tools split the same objects differently -
  do not carry one tool's entity layout into the other.
- **Keyword x placement, hourly** -> `factEntity="keywordPlacement"` (AMS, SP only, max 7-day
  span).
- **Negative keywords and negative targets have no performance data at all**, and that is
  inherent rather than a gap: a negative blocks traffic, it never serves. What you *can* do is
  list the current negatives here and compare them against wasteful search terms from
  `get_ads_perf(factEntity="searchTerm")`.

## If these ids are headed for a write

An internal id **does not uniquely identify a row on its own.** Several of these entities are
stored across multiple physical tables with independent id spaces, and the write path also
needs the store and the ad type for routing and authorization. So carry the whole set:

| Entity | Fields a write needs alongside the id |
|---|---|
| `campaign` | internal `campaignId` + `profileId` + `campaignType` |
| `adGroup` | internal `adGroupId` + `profileId` + `campaignType` |
| `keyword` | `keywordId` + `profileId` + `campaignType` + **`matchType`** |
| `negativeKeyword` | `negativeKeywordId` + `profileId` + `campaignType` + **`businessType`** |
| `negativeTarget` | `negativeTargetId` + `profileId` + `campaignType` |
| `target`, `productAd` | internal id + `profileId` + `campaignType` |

The bold fields select the physical table; the rest route the call and scope authorization.

So when you read rows that a write will act on, **return the discriminator fields together
with the id, and pass them through verbatim** — don't normalise the case and don't infer
them. See the `sparkx-edit-ads` skill.

## portfolio

| Field | Type | Enum |
|---|---|---|
| portfolioId | number | — **internal** portfolio ID |
| amazonPortfolioId | string | Amazon portfolio ID — this is what `campaign.portfolioId` holds |
| portfolioName | string | — |
| portfolioState | string | `enabled` / `paused` / `archived` |
| portfolioServingStatus | string | `IN_BUDGET` / `OUT_OF_BUDGET` / `PORTFOLIO_ENDED` |
| portfolioStartDate | **see the date note in [field-reference-campaign.md](field-reference-campaign.md)** | Ymd |
| portfolioEndDate | **see the date note in [field-reference-campaign.md](field-reference-campaign.md)** | Ymd |
| **portfolioBudget** | string | Budget amount as a decimal string, e.g. `"20.00"`. **`{">": 0}` is rejected** — strict comparison is not supported. To find "has a budget set", filter `{">=": 0}` and drop the rows equal to 0 yourself |
| portfolioBudgetType | string | `dateRange` / `monthlyRecurring` |

## placement

One row per campaign × placement combination.

| Field | Type | Enum |
|---|---|---|
| campaignId | number | — internal campaign ID |
| amazonCampaignId | string | Amazon campaign ID |
| profileId | string | returned, but **not filterable** |
| campaignType | string | returned, but **not filterable** |
| placement | string | SP: `topOfSearch` / `productPage` / `restOfSearch` / `siteAmazonBusiness`. SB: `topOfSearch` / `home` / `detailPage` / `other` — **four each**, and `topOfSearch` means a different placement on the two |
| placementText | string | Localized label — **only the SP values are translated**; SB rows echo the raw value (`home`, `detailPage`, `other`). Use `metadata-enum-i18n.md` for SB |
| multiplier | string | Bid-adjustment **percentage** as a decimal string: `"50.00"` = +50%, `"0.00"` = no adjustment — **not a money amount**. Range 0–900; a stored value outside it (historically `-99`) comes back `null` - report that adjustment as unavailable, never as 0% |
| writeField | string | The `batch_update_ads` field for this placement (`topAdjustment`, `homeAdjustment`, …) — use it rather than mapping the label yourself. Comes back **empty** on SB `topOfSearch`; fall back to the placement-field table in `sparkx-edit-ads`'s `references/write-campaign.md` |

To edit an SP `siteAmazonBusiness` row, use `batch_update_ads(entity="campaign",
action="updateBusinessPlacementBid")`. Copy the row's internal `campaignId` into `data[].id`
and use `siteAmazonBusinessAdjustment` for the target integer percentage. Other placement
rows use `campaign + updatePlacementBid`.

**This and the placement performance entity agree on SB now.** Both return SB's four
placements with their own values (the performance entity used to return three and put the
Home value on its top-of-search row). This entity is still the one to use before a write,
because it carries `writeField`.

## aiGroup_schedule (managed-group schedules)

Schedules ("flights") of **one** managed group. Special calling contract — see SKILL.md (`entity: aiGroup_schedule`, still in the entry point) and [`example-ai-group-schedule.md`](example-ai-group-schedule.md).

**Request contract** (all enforced, all fail-closed):

| Requirement | Error when violated |
|---|---|
| Exactly one authorized `profileId` | `aiGroup_schedule query requires exactly one authorized profileId` |
| `filters` contains `aiGroupId` | `aiGroup_schedule query requires filters.aiGroupId` |
| `filters` contains **nothing else** | `aiGroup_schedule query only supports filters.aiGroupId` |
| `aiGroupId` is a single positive integer (`29123`, `[29123]`, or `{"in": [29123]}`) | invalid-filter error |

Non-empty `orderBy` is rejected. Pagination is ignored; all schedules for the group come back in one response, and the top-level `page`/`pageSize`/`hasNextPage` fields are omitted.

**Return fields** (per schedule row):

| Field | Type | Notes |
|---|---|---|
| `id` | long | Schedule ID (used as the update/delete key by the write tool) |
| `isActive` | boolean | Whether the schedule is **currently inside its effective window** - a not-yet-started or already-ended fixed-date schedule reads `false` while still existing. ⚠️ **Do not echo this into `save_sp_sb_ai_group_schedule`**: there `isActive: false` means *delete*. See the `edit-ai-group` Skill |
| `timeType` | int | `1` = fixed date window, `2` = weekly repeat |
| `startDate` / `endDate` | string | `timeType=1` only |
| `weekDays` | array[int] | `timeType=2` only. `1`=Monday … `7`=Sunday - **the same encoding `save_sp_sb_ai_group_schedule` takes**, so these values can be written back unchanged |
| `optimizeType` | int | `1`=Drive growth/推动增长, `2`=Optimize ROAS/保持订单稳定, `3`=Promotion sales boost/活动冲量, `4`=Drive growth · Budget-utilization priority. **`timeType=2`: inherited from the parent group, read it from the group row instead. For customer output use the selected option in the user's language, not the English enum or category heading.** |
| `acos` | number | Target ACOS. Same inheritance note as `optimizeType` |
| `aiPersonality` | int | 1–5. Same inheritance note as `optimizeType` |
| `aiActionSettings` | object | Per-schedule action-space settings, same shape and same effective-config projection as on the group |
| `aiAutomation` | object | Per-schedule automation rules, keyed by rule type, same projection rules |
| `recommendedAcos` | object/null | Only when `select` includes it. The **parent group's** recommended ACOS, same shape and rules as on `aiGroup`, identical on every schedule row. The range follows the group's `targetType`, **not** the schedule's own `optimizeType` |

**Reporting rule**: for a `timeType=2` (weekly) schedule, do **not** report `optimizeType`/`acos`/`aiPersonality` from the schedule row — they're inherited. Read them from the parent group (`entity: aiGroup`) and say so.

**⚠️ `weekDays` read vs write encodings differ.** The values above (`1`=Monday … `7`=Sunday) are what the **read** side (`get_entity_metadata`) returns. The **write** tool `save_sp_sb_ai_group_schedule` expects a **different** encoding — `0`=Sunday … `6`=Saturday. Do **not** echo a `weekDays` value read here straight into a save-schedule call; translate between the two encodings first.

## sdCategory

Returns a flattened marketplace category tree. Exactly one authorized profile is required.
At least one of `keyword` (case-insensitive name substring), `parentCategoryId` (direct
children only), or `level` (integer >=1) must be supplied. `targetableOnly` is optional but
does not count as narrowing on its own. All filters are single-valued and combine with AND.

| Field | Type | Notes |
|---|---|---|
| categoryId | string | Copy unchanged into `asinCategorySameAs.value` |
| categoryName | string | Display name; use in the matching resolved expression |
| targetable | number | 0 or missing means Amazon will not accept it as a target |
| level | number | 1 is top level |
| parentCategoryId | string | omitted for top-level rows |
| childCount | number | direct children; 0 means leaf |

Pagination and sorting are ignored. More than 500 matches returns the first 500 in tree order
with `meta.truncated=true` and `meta.total`. Narrow the query; never infer unseen ids.

## categoryBrand

Requires exactly one authorized profile and one `filters.categoryId` from `sdCategory`.
Optional `keyword` filters brand names case-insensitively. It returns:

| Field | Type | Notes |
|---|---|---|
| brandId | string | Copy unchanged into `asinBrandSameAs.value` |
| brandName | string | May be absent |
| targetExpression | object | Copyable brand fragment; resolved value falls back to the id when name is absent |

For category + brand targeting, prepend the matching category expression to each brand
target. Multiple brands require multiple targets. A td-api credential error is
`service_unavailable` with `service: td-api`; do not retry or invent ids.

## automationRule

Queries which automation rule types are enabled for given campaign(s). **Must pass `amazonCampaignId` in filters — this is not optional for this entity.**

This entity is deliberately narrow: it returns an enabled-type summary, not the account's
automation-template library. It does not expose template ID/name, applicable objects,
conditions, actions, frequency, date windows, or campaign-template associations. To read a
managed group's embedded Rule-mode configuration, query `entity: aiGroup` and inspect
`aiAutomation`; that still does not expose standalone template details.

Product inventory rules are SKU/product-scoped and have no rule type in this campaign lookup.
Their absence from `enabledRuleTypes` does not prove that no product inventory rule exists.

**Return fields**: `amazonCampaignId` (string), `enabledRuleTypes` (array[int] — enabled rule type codes), `enabledRuleNames` (array[string] — human-readable rule names, already localized; there is no separate `Text` companion field for this one since the values are already human-readable)

**ruleType enum** (meaning of the ints in `enabledRuleTypes`):

| ruleType | Name | Description |
|---|---|---|
| 2 | Dayparting | Bid dayparting |
| 3 | Budget rules (legacy) | Deprecated legacy budget rule; may still appear on historical campaigns |
| 4 | Harvest Keywords | Auto-harvest search terms into keywords |
| 5 | Harvest Negative Targeting | Auto-add negative targets |
| 6 | Pause Campaign | Auto-pause campaign |
| 7 | Enable Campaign | Auto-enable campaign |
| 8 | Campaign (pause/enable) | Combined pause/enable rule |
| 13 | Budget Day Parting | Budget dayparting |
| 15 | Target | Targeting rule |
| 17 | Budget Performance | Performance-based budget rule |
| 18 | Target (new) | Targeting rule v1 |
| 19 | Placement Rule | Placement adjustment rule |
| 20 | Campaign V2 (pause/enable) | Combined pause/enable rule V2 |
| 181 | Bid Performance | Managed-group bid-by-performance action-space rule |
| 182 | Target Pause/Supplement | Managed-group target pause/supplement action-space rule |

**Filter**: only `amazonCampaignId` (required)
```json
{"amazonCampaignId": {"in": ["123456789", "987654321"]}}
```
Shorthand also accepted:
```json
{"amazonCampaignId": ["123456789", "987654321"]}
```

**Note**: `automationRule` does **not** support sort or pagination — results are returned in the **same order as the `amazonCampaignId` list you passed in `filters`** (not sorted by ID value; non-empty `orderBy` is rejected and `page` has no effect). It also has no outer `currency` field (rule configuration is not a monetary value).

**Full example**:
```json
{
  "profileIds": ["4404871489220462"],
  "entity": "automationRule",
  "filters": {"amazonCampaignId": {"in": ["123456789", "987654321", "555555555"]}},
  "userContext": "Which automation rules are enabled on these campaigns"
}
```
Response:
```json
{
  "isError": false,
  "toolName": "get_entity_metadata",
  "data": {
    "rows": [
      {"amazonCampaignId": "123456789", "enabledRuleTypes": [2, 4], "enabledRuleNames": ["Dayparting", "Harvest Keywords"]},
      {"amazonCampaignId": "987654321", "enabledRuleTypes": [], "enabledRuleNames": []},
      {"amazonCampaignId": "555555555", "enabledRuleTypes": [17, 19], "enabledRuleNames": ["Budget Performance", "Placement Rule"]}
    ],
    "rowCount": 3
  },
  "meta": {"effectiveProfileIds": ["4404871489220462"], "hint": "Limit conclusions to this query's scope. Missing fields are not zero, and empty results do not prove that no matching business data exists. Do not present partial or paginated results as complete. Distinguish returned facts from analytical inferences; state limitations or query further when evidence is insufficient."}
}
```

---

**Enum i18n**: When presenting enum values to the user or translating between API values and display labels, consult [`metadata-enum-i18n.md`](metadata-enum-i18n.md) for the complete ZH/EN/JA mapping of all enum fields documented above.

## Explicit sorting validation

`aiGroup_schedule`, `automationRule`, `keywordGroup`, `suggestedKeyword`, `suggestedTarget`, `suggestedBid`, and `amcAudience` reject non-empty `orderBy`. Omit it or use `[]`. Do not infer Top N from response order. For `asin`, supply at most one rule, use only the supported fields above, and use `ASC` or `DESC` (case insensitive; omitted direction defaults to `DESC`). Unknown fields, malformed rules, and multiple rules are rejected before the downstream call. Inventory authorization constraints described above still apply.
