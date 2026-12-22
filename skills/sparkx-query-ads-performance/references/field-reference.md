# Field & Metrics Reference — `get_ads_perf`

> **The ids for Amazon advertising entities are Amazon's.** `campaign.campaignId_`,
> `adGroup.adGroupId_`, `target.targetId_`, `productAd.amazonAdId_` and the rest of the ad hierarchy are
> Amazon's identifiers, **not** the internal keys `get_entity_metadata` returns under the same
> names. For each such object the two are different numbers and neither can be derived
> from the other: to go from a value here to a write, filter `get_entity_metadata` by
> `amazonCampaignId` (or the entity's own `amazon*Id`) and use the internal id from the
> matched row.
>
> **The exceptions are the objects Amazon does not own**: `aiGroup.aiGroupId_` is a managed
> group, a platform-only construct, and `productLine.*Id_` are platform tagging ids. These
> have **no second id to reconcile against** - report them as-is.
>
> **Report names, not ids.** Put `campaign.campaignName_` / `adGroup.adGroupName_` /
> `asin.asinTitle_` in `select` alongside the id and answer with the name; give an id only
> when asked, and then the Amazon one. Full convention:
> [`platform-notes/naming-in-answers.md`](platform-notes/naming-in-answers.md) -> "Naming things in your answer".

## Supported Dimension Fields (by entity)

### Campaign

| Field | Description | Enum |
|---|---|---|
| `campaign.campaignId_` | Campaign ID | — |
| `campaign.campaignName_` | Campaign name | — |
| `campaign.campaignType_` | Campaign type | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |
| `campaign.campaignState_` | State | `enabled` / `paused` / `archived` |
| `campaign.campaignServingStatus_` | Serving status | — |
| `campaign.biddingStrategy_` | Bidding strategy | `legacyForSales` / `autoForSales` / `manual` / `ruleBased` |
| `campaign.targetingType_` | Targeting mode | `manual` / `auto` |
| `campaign.costType_` | Cost type | `cpc` / `vcpm` / `fixedprice` |
| `campaign.isAiCreate_` | Whether AI-created | `0` (no) / `1` (yes) |
| `campaign.dailyBudget_` | Daily budget | — |
| `campaign.currentBudget_` | Current budget | — |

**⚠️ "How much budget do I have left today?" cannot be reliably answered by combining these fields with today's `Spend`.** `dailyBudget`/`currentBudget` are configuration values (from `get_entity_metadata`, or these dimension fields here) that can change intraday and aren't a live spend-tracking ledger; today's `Spend` from `get_ads_perf` is still accumulating through the day (measured: the same query 12 minutes apart returned a higher figure for the current store-local day), so "today's spend so far" is a snapshot that goes stale immediately, not a live balance. Subtracting one from the other (`remaining = dailyBudget − today's Spend`) produces a number that looks precise but is not reliable. If asked this, say plainly that real-time remaining budget can't be computed reliably from this data — don't present a computed number with false confidence. You can still show the configured `dailyBudget` and the most recent *complete* day's `Spend` as background context, clearly labeled as such (not as "today's remaining budget").

| Field | Description | Enum |
|---|---|---|
| `campaign.campaignStartDate_` / `campaign.campaignEndDate_` | Start/end date | — |
| `campaign.portfolioId_` | Portfolio ID | — |
| `campaign.aiGroupId_` | AI managed group ID | — |
| `campaign.campaignAiFirstOnDate_` / `campaign.campaignAiLastOnDate_` / `campaign.campaignAiLastOffDate_` / `campaign.campaignAiStudyDate_` | AI managed lifecycle dates | — |
| `campaign.offAmazonBudgetControlStrategy_` | Off-Amazon budget strategy | `MINIMIZE_SPEND` / `MAXIMIZE_REACH` |
| `campaign.siteRestrictions_` | Site restrictions | `AMAZON_BUSINESS` / `AMAZON_HAUL` |
| `campaign.bidAdjustmentTopOfSearch_` | Top-of-search bid adjustment % — **SP only** | — |
| `campaign.bidAdjustmentProductPage_` | Product-page bid adjustment % — **SP only** | — |
| `campaign.bidAdjustmentRestOfSearch_` | Rest-of-search bid adjustment % — **SP only** | — |

⚠️ **These three read SP's placement columns, and they come back on SB rows too, carrying a
value that is not that campaign's configuration.** On one store every single SB campaign
returned `50 / 0 / 0` regardless of what was actually set. Never quote them for a Sponsored
Brands campaign — SB's placement adjustments live on entirely different fields. Read placement
configuration, SB's especially, from `get_entity_metadata(entity='placement')`: one row per
placement, with the correct value and a `writeField` naming the field to write.

### AdGroup

| Field | Description | Enum |
|---|---|---|
| `adGroup.adGroupId_` | Ad group ID | — |
| `adGroup.campaignId_` | Parent campaign ID | — |
| `adGroup.adGroupName_` | Ad group name | — |
| `adGroup.adGroupState_` | State | `enabled` / `paused` / `archived` |
| `adGroup.adGroupServingStatus_` | Serving status | — |
| `adGroup.defaultBid_` | Default bid | — |
| `adGroup.sdBidOptimization_` | SD bid optimization | `conversions` / `clicks` / `reach` |

⚠️ **Do not add a product dimension to an ad-group query.** `productAd.asin_` / `asin.*` / `productLine.*` on `factEntity: "adGroup"` is accepted and returns the ad group's **full** spend, sales and orders on every product — no error. Use `factEntity: "productAd"` for per-product figures.

### Target

| Field | Description | Enum |
|---|---|---|
| `target.targetId_` | Target ID | — |
| `target.adGroupId_` / `target.campaignId_` | Parent IDs | — |
| `target.targetText_` | Target text (keyword/ASIN/category) | — |
| `target.targetMatchType_` | Match type | `broad` / `phrase` / `exact` / `asinSameAs` / `asinCategorySameAs` / `asinAccessoryRelated` / `asinSubstituteRelated` / `asinExpandedFrom` / `keywordGroupSameAs` / `queryHighRelMatches` / `queryBroadRelMatches` |
| `target.targetState_` | State | `enabled` / `paused` / `archived` |
| `target.targetServingStatus_` | Serving status | — |
| `target.targetBid_` | Set bid | — |

**⚠️ No negative-targeting variant exists in `targetMatchType_`'s enum above.** There is no negative-target performance data in this tool. `get_operation_log` only tells you *when* a negative target was added/removed (`targetTypes`: `negativeKeyword`/`negativeAsin`/`negativeBrand`), not a queryable current snapshot. For a **current snapshot** of negatives, use `get_entity_metadata(entity='negativeKeyword')` and `get_entity_metadata(entity='negativeTarget')` - those entities exist and are filterable by `campaignId` / `adGroupId`. What does not exist is negative-target *performance*, and that is inherent: a negative blocks traffic, it never serves. So answer "what am I negating in this campaign?" from metadata, and never claim spend/clicks for a negative.
| `target.targetCurrentBid_` | Current bid. **Only meaningful for keywords.** On keyword rows it is a separate stored value that can differ from `target.targetBid_`. On every other targeting type (product / category / audience) the two are **the same underlying column**, so they can never differ — do not read "equal" there as "AI has not adjusted it" | — |
| `target.targetPreCurrentBid_` | Previous day's bid | — |
| `target.targetingType_` | Targeting category | `keyword` / `target` / `auto` / `audience` |

### SearchTerm (no entity prefix on fields — see naming rules above)

| Field | Description | Enum |
|---|---|---|
| `query_` | Shopper search text or matched ASIN, depending on `matchType_` — real search text for `CLOSE-MATCH`/`LOOSE-MATCH`; an ASIN for `SUBSTITUTES`/`COMPLEMENTS`, since those are product-detail-page placements with no search query behind them | — |
| `matchType_` | Match type | `broad` / `phrase` / `exact` / `targeting` / `SUBSTITUTES` / `COMPLEMENTS` / `LOOSE-MATCH` / `CLOSE-MATCH` / `asin-expanded` / `asin` / `category` — the four Auto values are **verified upper-case** (only `LOOSE-MATCH`/`CLOSE-MATCH` are hyphenated, `SUBSTITUTES`/`COMPLEMENTS` are single words); the non-Auto values (`broad`/`phrase`/`exact`/`targeting`/`asin-expanded`/`asin`/`category`) have not been separately re-verified for casing — confirm before assuming they follow the same pattern |
| `targetId_` | Related target ID | — |
| `adGroupId_` / `campaignId_` | Parent IDs | — |

**`matchTypeText` cannot be added to `select` on this entity** — confirmed to fail with `business_error` (`invalid query parameters`). `matchType_` itself works fine in `select`/`filters`; only its `Text` companion is rejected here (unlike most enum fields elsewhere, where the `Text` companion is normally readable — see the Enum-to-Text convention in this skill's SKILL.md).

### KeywordPlacement (bare names in the request and in the response)

Only valid when `factEntity` is `keywordPlacement`. Sourced from Amazon Marketing Stream (AMS), **SP only, hourly by nature, max 7-day span**. Do not pass `timeGranularity` with this entity (neither `hourly` nor `daily`), and do not use these bare names under any other `factEntity`.

| Write this in `select`/`filters`/`orderBy` | Read this key in the response | Description | Enum |
|---|---|---|---|
| `keywordId` | `keywordId` | Keyword ID | — |
| `keywordText` | `keywordText` | Keyword text | — |
| `matchType` | `matchType` | Match type | `EXACT` / `PHRASE` / `BROAD` (upper case here, unlike `target`'s lower-case `exact`/`phrase`/`broad`) |
| `placement` | `placement` | Placement | Raw stream value, matched **verbatim** — see the full value list & filter caveat below. ⚠️ **Three different value spaces share the name "placement"** — read the Placement section below before reusing a value that came from another entity or tool. |
| `campaignId` | `campaignId` | Campaign ID | — |
| `adGroupId` | `adGroupId` | Ad group ID | — |
| — | `hour` | Hour of day, `0`-`23`, comes back automatically with hourly granularity | — |
| — | `date` | Date | — |
| — | `profileId` | Store ID | — |

Response keys never carry a table prefix or a trailing `_` (the server strips both on every entity), so the request name and the response key are the same bare name here. Don't add a prefix or suffix in the request: a `keywordPlacement.<field>` reference is passed through literally, so `keywordPlacement.keywordText_` happens to resolve while `keywordPlacement.placement_` fails (the column is `placement`, no underscore). The bare form avoids the trap.

**`placement` filter — use the raw stream value (exact match).** The backend does **no** code→label mapping for `keywordPlacement`: `placement` is matched verbatim against the raw AMS value, so a short code like `topSearch` (or an `SP-…`-prefixed form) silently returns **zero rows**, not an error. Filter with one of these exact strings:

- **Legacy names** (SP daily naming, still present in the AMS stream): `Top of Search on-Amazon`, `Detail Page on-Amazon`, `Other on-Amazon`, `Off Amazon`
- **AMS newer names**: `Top of Search` (no `on-Amazon` suffix), `Product Detail Page` (= `Detail Page on-Amazon`), `Rest of Search` (search part of `Other on-Amazon`), `Rest of Browse`, `Amazon Onsite`, `Offsite` (= `Off Amazon`), `Amazon O&O`

Legacy and AMS-new forms can coexist in the stream and matching is exact/case-sensitive — if a `placement` filter returns empty, suspect a value-form mismatch: prefer reading `placement` from the returned rows instead of filtering on it, or query the candidate forms explicitly.

**`campaignType` filters are dropped on this entity** (SP-only source, so nothing is pushed down): `sponsoredProducts` changes nothing, `sponsoredBrands`/`sponsoredDisplay` yields an empty result set that means "wrong entity", not "no data".

⚠️ **Do not add a product dimension here either.** `productAd.asin_` / `asin.*` / `productLine.*` on this entity is accepted and repeats each keyword's full metrics on every product, with no error. This entity cannot be split by product.

**Restricted metric set**, with two distinct failure modes:

| Metrics | Behaviour |
|---|---|
| `Impressions`, `Clicks`, `Spend`, `Sales`, `Conversions`, `Units`, `SalesSameSKU`, `ConversionsSameSKU`, `UnitsSameSKU`, `SalesOtherSKU`, `ConversionsOtherSKU`, `UnitsOtherSKU`, `CTR`, `CVR`, `CPC`, `CPA`, `ACOS`, `ROAS` | Available |
| `AISpend`, `AISales` | **No usable value** at this grain - never a real zero |
| `AIACOS`, `AIROAS` | **No usable value** at this grain - never a real zero |
| NTB family, DPV / video / viewability / vCPM / impression-share, ASIN business metrics | **Query fails** (no such column in the stream table) |

Never report AI performance from this entity or divide by those values; use `factEntity: campaign`. **Those fields come back `null`** (older server versions returned `0` for `AISpend` / `AISales`). Neither is a real zero, and the table of what returns what is kept in one place, `platform-notes/empty-and-inflated-results.md`; do not restate it here. Never include a metric from the last row — it breaks the whole call rather than returning blanks.

### Placement

| Field | Description | Enum |
|---|---|---|
| `placement.campaignId_` | Campaign ID | — |
| `placement.placement_` | Placement | `SP-Top of Search on-Amazon` / `SP-Detail Page on-Amazon` / `SP-Other on-Amazon` / `SB-Top of Search on-Amazon` / `SB-Homepage on-Amazon` / `SB-Detail Page on-Amazon` / `SB-Other on-Amazon` |
| `placement.multiplier_` | Bid adjustment % | Percentage scale (`50` = +50%), 0–900. `null` means the stored value was out of range — see the note below |

⚠️ **"placement" names three different value spaces. They are not interchangeable, and the
wrong one returns zero rows with no error.**

| Where | Values |
|---|---|
| `factEntity: "placement"` (this entity) | `SP-` / `SB-` prefix + `Top of Search on-Amazon` / `Detail Page on-Amazon` / `Other on-Amazon`, plus `SB-Homepage on-Amazon` |
| `factEntity: "keywordPlacement"` | raw AMS display strings, no prefix — see the KeywordPlacement section above |
| `get_entity_metadata(entity='placement')` | SP: `topOfSearch` / `productPage` / `restOfSearch` / `siteAmazonBusiness`; SB: `topOfSearch` / `home` / `detailPage` / `other` |

So `{"placement.placement_": "topOfSearch"}` is **accepted and returns 0 rows** — that value
belongs to the metadata tool's space. Prefer reading `placement_` out of the returned rows over
filtering on it.

**A `null` `multiplier_` means the adjustment is unavailable.** The server returns any stored
value outside 0–900 (historically `-99`) as `null`, here and in
`get_entity_metadata(entity='placement')` alike. Report that placement's adjustment as
unavailable - never as 0%, and leave it out of comparisons, averages and totals.

**Sponsored Brands has four placement rows**, each carrying its own adjustment:
`SB-Top of Search on-Amazon` (搜索结果顶部), `SB-Homepage on-Amazon` (首页),
`SB-Detail Page on-Amazon` (商品页面) and `SB-Other on-Amazon` (搜索结果的其余位置). Earlier
versions returned only three SB rows and put the Home value on the top-of-search row; an SB
placement adjustment pulled before that fix is not comparable with today's.

**What this entity does not cover.** Sponsored Display has no rows at all — SD is outside
placement reporting, and the console's placement tab offers only 全部 / SP / SB. 企业购 /
Amazon Business (`siteAmazonBusiness`, SP-only) has no performance row either. A placement
rollup therefore does **not** add up to the profile's total spend; say so rather than
presenting it as a complete breakdown.

**An unattributed bucket exists.** Rows can come back with `placement_`, `campaignId_` and
every campaign field `null`. On one store that bucket held 26% of SP impressions (4% of SP
spend) and reconciled exactly against `factEntity: campaign`. Report it as its own
"unattributed" line — never drop it silently, never fold it into a named placement.

**Talk to the user in console labels, not these codes.** One trap: SP's
搜索结果顶部（**首页**） means the first *page* of search results (EN "Top of search (first
page)"), while SB's **首页** is the Amazon *homepage* (EN "Home"). Same Chinese word, different
placements — always pair the label with its campaign type. Full label table in
[`perf-enum-i18n.md`](perf-enum-i18n.md).

### ProductAd

| Field | Description | Enum |
|---|---|---|
| `productAd.amazonAdId_` | Amazon ad ID | — |
| `productAd.adGroupId_` | Parent ad group ID | — |
| `productAd.asin_` | ASIN | — |
| `productAd.sku_` | SKU | — |
| `productAd.productAdState_` | State | `enabled` / `paused` / `archived` |
| `productAd.campaignType_` | Campaign type of the parent campaign | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |

### ASIN (child)

| Field | Description |
|---|---|
| `asin.asin_` | Child ASIN |
| `asin.parent_asin_` | Parent ASIN |
| `asin.sku_` | SKU |
| `asin.asinTitle_` | Product title |
| `asin.asinBrand_` | Brand |
| `asin.asinOpenDate_` | SP go-live date (`sp_open_date`) — when the ASIN first ran Sponsored Products, **not** when the product was first listed |
| `asin.asinCategoryInfo_` | Category info |
| `asin.asinBsr_` | Best Seller Rank |
| `asin.asinPrice_` | Price — **always local currency, even in a multi-profile USD-normalized query** |
| `asin.asinFbaQuantity_` | FBA inventory quantity |
| `asin.asinInventoryStatus_` | `Active` / `Inactive` / `Incomplete` |
| `asin.asinSpEligibilityStatus_` / `asin.asinSbEligibilityStatus_` / `asin.asinSdEligibilityStatus_` | Ad-type eligibility, `ELIGIBLE` / `INELIGIBLE` |
| `asin.asinIsDelete_` | `0` (active) / `1` (deleted) |

**⚠️ Vendor-only fields `distributorView_` and `sellingProgram_` do NOT follow the `entity.field_` convention above.** They keep the `_` suffix but have **no entity prefix** (not `asin.distributorView_`), and are recognized by dedicated server-side extraction logic rather than the general dimension-join system every other field in this table goes through. See "Vendor dimension auto-locking" below for what they mean and how to use them — don't pattern-match them onto the `asin.xxx_` style used everywhere else in this file.

### ParentAsin

| Field | Description |
|---|---|
| `parentAsin.parent_asin_` | Parent ASIN |
| `parentAsin.parentAsinTitle_` / `parentAsin.parentAsinBrand_` / `parentAsin.parentAsinOpenDate_` / `parentAsin.parentAsinCategoryInfo_` / `parentAsin.parentAsinBsr_` / `parentAsin.parentAsinPrice_` / `parentAsin.parentAsinFbaQuantity_` / `parentAsin.parentAsinInventoryStatus_` / `parentAsin.parentAsinIsDelete_` | Same semantics as ASIN, rolled up to parent |

### ProductLine

| Field | Description |
|---|---|
| `productLine.productLineParentId_` / `productLine.productLineParentName_` | Top-level product line |
| `productLine.productLineChildId_` (0 = no sub-tag) / `productLine.productLineChildName_` | Sub product line |
| `productLine.productLineCreator_` | Creator |
| `productLine.asin_` | Associated ASIN |

### Portfolio

| Field | Description | Enum |
|---|---|---|
| `portfolio.portfolioId_` | Portfolio ID | — |
| `portfolio.portfolioName_` | Portfolio name | — |
| `portfolio.portfolioState_` | State | `enabled` / `paused` / `archived` |
| `portfolio.portfolioServingStatus_` | Serving status | — |
| `portfolio.portfolioStartDate_` / `portfolio.portfolioEndDate_` | Date range | — |
| `portfolio.portfolioBudget_` | Budget amount | — |
| `portfolio.portfolioBudgetType_` | Budget type | `dateRange` / `monthlyRecurring` |
| `portfolio.portfolioCreator_` | Creator | — |

### AI Group

| Field | Description | Enum |
|---|---|---|
| `aiGroup.aiGroupId_` / `aiGroup.aiGroupName_` | AI managed group ID/name | — |
| `aiGroup.aiStatus_` | Status | `0` (AI never turned on) / `1` (AI currently running) / `2` (AI turned off) |
| `aiGroup.targetAcos_` | Target ACOS (%) | — |
| `aiGroup.aiTargetType_` | Objective | `1` (Drive growth) / `2` (Optimize ROAS) / `3` (Promotion sales boost) / `4` (Drive growth with budget utilization priority) |
| `aiGroup.aiPersonality_` | AI aggressiveness | `1` (conservative) … `5` (aggressive); `2` reads back as `Moderately Conservative`, `4` as `Moderately Aggressive`. ⚠️ **When `aiTargetType_` is `4` this is the stored value only** - the running personality is locked to `5`; never report it as the effective personality |
| `aiGroup.aiGroupStatusOnDate_` / `aiGroup.aiGroupLastStatusOnDate_` / `aiGroup.aiGroupLastStatusOffDate_` | Lifecycle dates | — |
| `aiGroup.aiCreator_` / `aiGroup.aiGroupCreateTime_` | Creator / create time | — |
| `aiGroup.budgetDynamicStatus_`, `aiGroup.competitorStatus_`, `aiGroup.negativeTargetStatus_`, `aiGroup.targetPausedAddStatus_`, `aiGroup.targetHarvestStatus_`, `aiGroup.bidDaypartStatus_`, `aiGroup.bidPerformanceStatus_`, `aiGroup.bidAdPlaceStatus_`, `aiGroup.bidAmazonBusinessStatus_`, `aiGroup.btbRangeStatus_`, `aiGroup.structPauseProductStatus_`, `aiGroup.structPauseCampaignStatus_`, `aiGroup.budgetDaypartStatus_`, `aiGroup.budgetRedistributeStatus_` | Action Space feature switches (`0`/`1`; `targetPausedAddStatus_` and `targetHarvestStatus_` are `0`/`1`/`2` — see enum-i18n) | — |

### AutomationRule

| Field | Description |
|---|---|
| `automationRule.campaignId_` | Campaign ID |
| `automationRule.ruleDaypartingBid_` | Dayparting bid rule enabled (`0`/`1`) |
| `automationRule.ruleAddSearchTerm_` | Harvest search term rule |
| `automationRule.ruleAddNegativeKeyword_` | Harvest negative keyword rule |
| `automationRule.rulePauseCampaign_` / `automationRule.rulePauseCampaignV2_` | Auto-pause campaign rule |
| `automationRule.ruleDaypartingBudget_` | Dayparting budget rule |
| `automationRule.ruleTargeting_` | Auto-pause targeting rule |
| `automationRule.ruleInventory_` | Inventory rule |
| `automationRule.ruleBudget_` | Performance-based budget rule |
| `automationRule.rulePlacement_` | Placement adjustment rule |

### Profile

| Field | Description | Enum |
|---|---|---|
| `profile.profileId_` | Profile ID | — |
| `profile.profileName_` | Profile name | — |
| `profile.countryCode_` | Country | `US`/`CA`/`MX`/`JP`/`UK`/`DE`/`FR`/`IT`/`ES`/`NL`/`AU`/`SG`/`BR`/`SE`/`AE`/`PL`/`IN`/`TR`/`SA`/`BE`/`EG`/`ZA` |
| `profile.profileDailyBudgetCap_` | Account daily budget cap | — |
| `profile.profileUseBudgetCap_` | Whether budget cap enforced | — |

**Whenever `profileIds` has more than one entry, add `select: ["profile.profileId_", "profile.profileName_", ...]`** (alongside whatever other entity you're grouping by) so each row can be attributed to a specific store.

## Metrics × Entity Support Matrix

**Only request metrics valid for the chosen `factEntity`.** Requesting an unsupported combination (e.g. `NTBOrders` on `placement`, or `TACOS` on anything but `asin`) is a common source of invalid-call errors.

| Metric category | campaign | adGroup | target | searchTerm | placement | productAd | asin | keywordPlacement |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Basic (Impressions/Clicks/Spend) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Sales/Conversion (Sales/Conversions/Units + Same/Other SKU) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Derived (CTR/CVR/CPC/CPA/ACOS/ROAS) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| NTB (NTBOrders/NTBSales/NTBUnits etc) | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ | ✗ |
| DPV (DPV/DPVClick/DPVR) | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Attribution (OrdersClick/SalesvCPM etc) | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Viewability (ViewableImpressions/vCPM) | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Video (VideoCompleteViews/VTR etc) | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Impression share (TopOfSearchIS) | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| AI (AISpend/AISales/AIACOS/AIROAS) | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | **no usable value** |
| ASIN business (TotalSalesAmount/TACOS/Sessions etc) | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ |

**`keywordPlacement` caveats**: it's the only hourly-native entity (AMS-sourced, **SP only**, ≤7-day span), and its metric set is the narrowest of any entity — base + Same/Other-SKU + the six derived ratios, nothing else. AI metrics are accepted but carry no usable value there (never read any of the four as a real zero - see `platform-notes/empty-and-inflated-results.md`): don't report or divide by them. See the KeywordPlacement section above for the full available / unavailable split.

**Hourly campaign queries** (`factEntity: campaign` + `timeGranularity: hourly`) cover **SP + SB + SD** over a ≤7-day span, but support only a **subset** of the daily campaign metric set: basic traffic, sales/conversion (incl. Same-SKU / Other-SKU), the derived ratios (CTR/CVR/CPC/ACOS/ROAS etc.), NTB, `ViewableImpressions`, and click/view attribution. **Not supported**: DPV, video, and impression-share (e.g. top-of-search IS) — requesting these fails with a `business_error` (`message`: `unknown field 'X'`), not a value. AI metrics carry no usable value (never read any of the four as a real zero - see `platform-notes/empty-and-inflated-results.md`) — real AI values are daily-only.

## Metrics Reference

### Basic metrics
`Impressions`, `Clicks`, `Spend`, `AISpend`

### Conversion metrics
`Sales`, `Conversions` (maps from user's "Orders" — there is no metric literally named `Orders`), `Units`, `SalesSameSKU`, `ConversionsSameSKU`, `UnitsSameSKU`, `SalesOtherSKU`, `ConversionsOtherSKU`, `UnitsOtherSKU`

#### ⚠️ The attribution window is not the same for every ad type

A conversion is counted against the **click date**, and how long after that click it still
counts differs by ad type — and, for SP, by store type. There is no parameter for this: the
window is fixed per row and the metric name does not reveal it.

| Ad type | Window | Attribution |
|---|---|---|
| **SP on a Seller profile** | **7 days** | click only |
| **SP on a Vendor profile** | **14 days** | click only |
| **SB** | 14 days | — |
| **SD** | 14 days | **click + view combined** — `Sales` / `Conversions` include view-attributed conversions; SD also reports them separately |
| **DSP** | **not fixed** — the advertiser's own click/view lookback setting | varies per advertiser |

`get_user_authorized_context` returns `storeType` (`seller` / `vendor`), so the SP split is
something you **can** determine before reporting - do it rather than assuming 7 days.

**Three consequences you have to act on:**

1. **Do not compare conversion efficiency across ad types as if it were like-for-like.** On a
   Seller profile, SP's sales are counted over **7 days** and SB/SD's over **14**. The same
   true performance therefore reads as a **higher ACOS and a lower ROAS on SP**. Any "SP vs SB
   vs SD" ranking by ACOS / ROAS / CVR is partly an artefact of the window - say so, or compare
   within one ad type.
2. **Seller SP and Vendor SP are not comparable either** (7 vs 14 days). Do not pool them or
   rank them against each other across profiles of different `storeType`.
3. **SD's figures include a kind of conversion SP cannot have at all.** View-attributed
   conversions exist on SD and not on SP, so SD's `Sales` is not just "a wider window" - it is
   a different definition.

Cross-check against Amazon's Reporting API v3 column definitions: v3 exposes `sales1d` /
`sales7d` / `sales14d` / `sales30d` for SP and SB and lets the caller choose, while SD's
`sales` is defined as "Total value of sales occurring within 14 days of an ad click **or
view**" with `salesClicks` as the click-only variant. The platform picks one column per ad
type; the table above is that choice. **Never quote an Amazon console figure as a
cross-check without first establishing which window it was pulled on.**

### Derived ratio metrics
| Metric | Formula |
|---|---|
| CTR | Clicks/Impressions×100 |
| CVR | Conversions/Clicks×100 |
| CPC | Spend/Clicks |
| CPA | Spend/Conversions |
| ACOS | Spend/Sales×100 |
| ROAS | Sales/Spend |

**⚠️ Confirmed percentage metrics are returned pre-scaled ×100** — a value of `17.61` means 17.61%. This includes `CTR`, `CVR`, `ACOS`, `AdsCVR`, `TACOS`, `UnitSessionPercentage`, and the derived `*Rate` metrics explicitly listed in Platform Notes. Don't re-scale the number, but **append `%`** when presenting it to the user: "ACOS is 17.61%". Filters stay on the raw ×100 scale with no `%` in the JSON (`{"ACOS": {"<": 20}}`). Do not infer an unlisted field's scale from its name alone. `CPC`/`CPA`/`ROAS` are plain ratios, not percentages at all.

### NTB (New-to-Brand) metrics
`NTBOrders`, `NTBUnits`, `NTBSales`, `NTBOrdersRate`, `NTBUnitsRate`, `NTBSalesRate`

⚠️ **Not available for SP (sponsoredProducts)** — must filter `campaignType` to SB/SD. See [`ad-type-dependent-metrics.md`](ad-type-dependent-metrics.md) for split-query rules.

### DPV (Detail Page View) metrics
`DPV`, `DPVClick`, `DPVvCPM`, `DPVR`

⚠️ **Not available for SP** — SB/SD only. See [`ad-type-dependent-metrics.md`](ad-type-dependent-metrics.md).

### Attribution-window metrics
`OrdersClick`, `UnitsClick`, `SalesClick`, `OrdersvCPM`, `UnitsvCPM`, `SalesvCPM`

⚠️ **Not available for SP** — SB/SD only; not supported on placement or asin entity. See [`ad-type-dependent-metrics.md`](ad-type-dependent-metrics.md).

### Viewability / vCPM metrics
`ViewableImpressions`, `ViewImpressions`, `ViewableImpressionsRate`, `vCPM`

⚠️ `ViewImpressions` is **SD vCPM only**; `ViewableImpressions`/`ViewableImpressionsRate` available for all types. See [`ad-type-dependent-metrics.md`](ad-type-dependent-metrics.md).

### Video metrics
`VideoUnmutes`, `VideoFirstQuartileViews`, `VideoMidpointViews`, `VideoThirdQuartileViews`, `VideoCompleteViews`, `Video5SecondViews`, `Video5SecondViewRate`, `VTR`, `vCTR`

⚠️ **Not available for SP** — SB/SD only. See [`ad-type-dependent-metrics.md`](ad-type-dependent-metrics.md).

### Impression share
`TopOfSearchIS`

⚠️ **Only supported on campaign and target `factEntity`** — not available on other entities. See [`ad-type-dependent-metrics.md`](ad-type-dependent-metrics.md).

### AI metrics (campaign entity only)
`AISales`, `AIACOS`, `AIROAS`

⚠️ **Only supported on campaign `factEntity`**. See [`ad-type-dependent-metrics.md`](ad-type-dependent-metrics.md).

### ASIN business metrics (asin entity only)
`TotalSalesAmount`, `OrderCount`, `UnitCount`, `AverageOrderPrice`, `AverageProductPrice`, `TACOS`, `CPO`, `Sessions`, `UnitSessionPercentage`, `PageViews`, `GlanceViews`, `BuyBoxPercentage`, `OrderedUnits`, `OrderedRevenue`, `ShippedUnits`, `ShippedRevenue`, `ShippedCogs`, `CustomerReturns`, `NetPPM`, `UnavailabilityRate`, `AdsSalesRate`, `AdsOrdersRate`, `AdsUnitsRate`, `AdsSalesSameSKURate`, `AdsOrdersSameSKURate`, `AdsCVR`, `OrganicSales`, `OrganicOrders`, `ShippedAverageProductPrice`, `ShippedTACOS`, `OrderedAverageProductPrice`, `OrderedTACOS`

> **`OrganicSales` / `OrganicOrders` are derived, not stored**: total product sales minus the
> advertised share. Two consequences worth knowing before you quote them:
>
> - **An un-advertised ASIN now reports its full sales as organic.** It previously reported
>   `0`, because the ad-side term was `NULL` for an ASIN with no ads and the subtraction
>   collapsed. If you are comparing against a figure someone pulled earlier, that is where the
>   difference comes from - the old number was wrong, not the new one.
> - **They are floored at zero.** When ad-attributed sales exceed product sales for a period -
>   attribution windows differ - the difference is clamped to `0` rather than going negative.
>   So `OrganicSales: 0` means "no organic sales *that we can compute*", which is not
>   necessarily "no organic sales".

⚠️ **Only supported on asin `factEntity`** — do NOT join with Campaign/AdGroup/aiGroup dimensions (causes row duplication). See [`ad-type-dependent-metrics.md`](ad-type-dependent-metrics.md).

#### Two different TACOS, and only one of them is self-consistent

Two figures go by this name, and they are **not the same measure at two zoom levels**. Name
which one a figure is, every time. **Only the `asin` one is a metric you can request** - this
skill's `platform-notes.md` lists `TACOS` as `asin`-entity only, and `TotalSalesAmount`, its
denominator, is an `asin` metric too. The store/campaign figure is one you **compute**: all ad
spend over store sales, same store, same period, same currency. Never pair store sales with a
single campaign's spend.

| | Numerator | Denominator |
|---|---|---|
| Store-level TACOS (calculated) | **all** ad spend (SP + SB + SD) | store sales |
| `asin` grain | **SP + SD only** | `TotalSalesAmount` - every sale of those ASINs |

**The denominator is right; the numerator is the problem.** A TACOS denominator is meant to be
all business sales - that is what separates it from ACOS - and `TotalSalesAmount` cannot be
split by ad type anyway, because it is the ASIN's sales, not an advertising figure. What is
incomplete is the spend: SB has no ASIN to attribute to, so the numerator is missing a whole
ad type while the denominator still counts every sale, including the ones SB contributed to.

**This cannot be fixed at this grain.** There is no SP+SD-only version of `TotalSalesAmount`
to pair it with, so the figure understates by construction, not by a bug you can work around.
Measured on one Seller store, 2026-11-01 to 11-14:

```
asin grain:  6,401.03 (SP+SD) / 29,557.40 = 21.66%   <- what the tool returns
all spend:   7,183.88          / 29,557.40 = 24.30%
                                              2.64 points low, 10.9% relative
```

The error scales with the brand's SB share, so it is largest exactly where SB matters most.

**Do not mix them.** Comparing an ASIN-grain TACOS against a store-level target, or against
another account's store-level TACOS, compares two different quantities. If an ASIN-level total
ad cost is what the user wants, say that SB cannot be attributed to an ASIN and give the
store-level figure alongside, labelled.

#### Ad spend on the `asin` entity is SP + SD only — Sponsored Brands is excluded

**`Spend` on `factEntity: asin` does not reconcile with `factEntity: campaign`, and the whole
difference is Sponsored Brands.** SB buys a brand headline rather than one advertised product,
so its spend never attributes to an ASIN row. Measured on one Seller store, two windows, to the
cent:

| Window | SP | SD | SB | SP + SD | `asin` total |
|---|---|---|---|---|---|
| 2026-11-01 - 11-14 | 6,257.48 | 143.55 | 782.85 | **6,401.03** | **6,401.03** |
| 2026-10-01 - 10-14 | 6,881.01 | 167.20 | 515.95 | **7,048.21** | **7,048.21** |

The practical consequences:

- **An ASIN-grain spend figure is not the account's ad spend.** Call it what it is, and never
  present it as a store total or a campaign-level reconciliation.
- **Any TACOS built on it understates the numerator by the whole SB budget**, and the error
  grows with the brand's SB share. Take the denominator and the numerator from the same grain,
  or say which ad types the figure covers.
- You cannot check this with a filter: `campaignType` on the `asin` entity is rejected with
  `UNSUPPORTED_PERFORMANCE_JOIN`. Compare a `factEntity: campaign` query grouped by
  `campaign.campaignType_` against the `asin` total for the same profile and dates, as above.
- For advertised-product metrics that do include SB, use `factEntity: productAd`.

#### Unified metrics on Vendor rows use shipped, not ordered

**`TotalSalesAmount`, `OrderCount`, `UnitCount` mean something different depending on the row's store type** — same field name, different underlying source:

| Metric | Seller row | Vendor row |
|---|---|---|
| `TotalSalesAmount` | Consumer order sales total | **Amazon-shipped revenue** (`shippedRevenue`) |
| `OrderCount` / `UnitCount` | Consumer order count / units | **Amazon-shipped units** (`shippedUnits`) |
| `TACOS` | `Spend ÷ TotalSalesAmount`, ordered-basis denominator | `Spend ÷ TotalSalesAmount`, **shipped-basis** denominator |

Both are intended to represent "this ASIN's overall retail performance" and **can be summed directly in a mixed Seller+Vendor query** — that's the point of using shipped as the Vendor proxy. Don't tell the user "Vendor uses a different, incompatible metric" — the values are deliberately unified so `TotalSalesAmount`/`OrderCount`/`UnitCount`/`TACOS` can be treated the same way regardless of `storeType_`.

#### `Sessions` is not available for Vendor, and says so two different ways

Amazon reports sessions to sellers, not to vendors. **It returns `null` on every Vendor
row**. Server versions before the 2026-12-01 release returned `0.0` instead - observed on a
Vendor ASIN carrying millions in shipped sales. Both mean "not provided".

Anything computed from the zero inherits the error: a session-based conversion rate reads
`0%`, and `UnitSessionPercentage` has no usable denominator. Do not report it as traffic, do
not put it in a total, and do not let it become a finding. Say sessions are not available for
Vendor. Judge each field on its own, not from how the rest of the row looks. The general rule
and the other known cases are in [`platform-notes/empty-and-inflated-results.md`](platform-notes/empty-and-inflated-results.md) under "A zero that
means 'unavailable' is not a value".

If the user specifically needs to distinguish ordered vs. shipped (rather than just "total sales"), use the Vendor-specific metrics instead:

| Need | Use | Availability |
|---|---|---|
| Consumer-order basis | `OrderedRevenue`, `OrderedTACOS` | Only `MANUFACTURING` rows contribute ordered revenue and ad spend to these metrics. A `SOURCING` group returns `null` for both. A `MANUFACTURING` group with zero ordered revenue returns `0` for revenue and `null` for TACOS. |
| Amazon-shipped basis | `ShippedRevenue`, `ShippedTACOS` | Available under both `MANUFACTURING` and `SOURCING` |

An ungrouped summary that requests only these two metrics can return an empty row list when both values are unavailable. Include `distributorView_` in the grouping to see each view explicitly.

#### Vendor dimension auto-locking (`distributorView_` / `sellingProgram_`)

**These two fields don't follow this file's normal `entity.field_` dimension convention.** They're bare — `distributorView_`, `sellingProgram_` — carrying the usual `_` suffix but **no entity prefix** (not `asin.distributorView_`). They're recognized by dedicated server-side extraction logic rather than the general dimension-join system every other field in this file goes through, and that extraction logic is what applies the auto-locking behavior below.

`storeType_` is a **different kind of field** — a normal returned dimension usable in `select`/`groupBy`/`filters` like any other, **not** subject to the auto-locking below and never appearing in `meta.appliedDefaults`. Don't group it with `distributorView_`/`sellingProgram_` when reasoning about locking behavior; it's only relevant here because it's what you group by to split a mixed Seller+Vendor query (see "Mixed Seller + Vendor queries" below).

Vendor's underlying table has up to 4 rows per `(profileId, date, ASIN)` — one per `distributorView_` (`MANUFACTURING`/`SOURCING`) × `sellingProgram_` (`RETAIL`/`BUSINESS`) combination. **These 4 rows are different observation angles on the same business fact, not additive** — summing across them inflates ad metrics (Spend/Sales/Impressions) and `GlanceViews` by up to 4×, since those fields store the full value on every row.

**Auto-locking only activates when the query includes at least one Vendor profile.** A query scoped to Seller profiles only is never locked and never returns `meta.appliedDefaults` — these dimensions have no meaning on Seller rows, so don't expect or look for `appliedDefaults` there. A mixed Seller+Vendor query is treated as a Vendor query for locking purposes (the table below applies).

To prevent accidental fan-out on Vendor rows, the server **auto-locks both dimensions when you don't otherwise pin them**:

| Your `select` | Your `filters` | `distributorView_` locked to | `sellingProgram_` locked to | `meta.appliedDefaults` |
|---|---|---|---|---|
| neither field | neither field | `MANUFACTURING` | `RETAIL` | `{"distributorView":"MANUFACTURING","sellingProgram":"RETAIL"}` |
| neither field | `distributorView_=SOURCING` | your value (`SOURCING`) | `RETAIL` | `{"sellingProgram":"RETAIL"}` |
| neither field | both filtered | your values | your values | not present |
| includes `distributorView_` | no `sellingProgram_` filter | not locked (returned per-value) | `RETAIL` | `{"sellingProgram":"RETAIL"}` |
| includes both fields | — | not locked | not locked | not present |

`meta.appliedDefaults` on the response only lists the dimensions that actually fell back to a server default — a field you set explicitly (via `select` or `filters`) never appears there. **Check this field when a Vendor `asin` query's numbers look off** — if you didn't intend the default single-slice view (e.g. the user wants direct-supply performance), re-issue with `filters: {"distributorView_": "SOURCING"}` rather than trying to sum across views yourself.

Practical guidance:
- Default behavior (no explicit dimension) gives the brand's full-retail single-slice view (`MANUFACTURING` + `RETAIL`) — this is usually what "how is this ASIN doing" means.
- For self-supply/direct performance specifically, filter `distributorView_: SOURCING` — remember only `Shipped*` metrics have data there (see table above).
- Prefer `sellingProgram_: RETAIL` (the full-program figure) over `BUSINESS` unless the user specifically wants the B2B subset — never add the two together.
- Never pass either dimension as a multi-value filter (`IN [...]`) — there is no "both views combined" business concept, and the server doesn't support it.

Source: platform fix ticket BC-9770, confirmed against the MCP server's `pre` branch.

#### Mixed Seller + Vendor queries

- The unified metrics (`TotalSalesAmount`/`TACOS`/`OrganicSales`/etc.) can be aggregated directly across a query spanning both Seller and Vendor profiles — the result is a genuine store-type-blended figure (see "Unified metrics" above for why this is valid).
- `OrderedRevenue` and `OrderedTACOS` describe the Vendor `MANUFACTURING` rows in a mixed query. Seller spend and `SOURCING` spend are excluded from `OrderedTACOS`.
- For `ShippedTACOS`, group by `storeType_` or query Vendor profiles separately. Its numerator includes all selected stores’ spend, while shipped revenue comes from Vendor rows.

### Common user-to-field mapping
| User says | Standard field |
|-----------|---------------|
| Impressions | Impressions |
| Clicks | Clicks |
| Spend | Spend |
| Sales | Sales |
| Orders | Conversions |
| Units | Units |
| CTR | CTR |
| CVR | CVR |
| ACOS | ACOS |
| ROAS | ROAS |

---

**Enum i18n**: When presenting enum values to the user or translating between API values and display labels, consult [`perf-enum-i18n.md`](perf-enum-i18n.md) for the complete ZH/EN/JA mapping of all enum fields documented above.
