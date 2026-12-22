# Field Reference — `get_entity_metadata`

## `entity` Enum Values (and backing provider)

| entity | Backing provider | Notes |
|---|---|---|
| `profile` | AdsListMetadataProvider | Store/profile list. **Can be queried standalone** — it is a first-class entity here, not a required-join-only dimension |
| `campaign` | AdsListMetadataProvider | Campaign list |
| `adGroup` | AdsListMetadataProvider | Ad group list |
| `target` | AdsListMetadataProvider | Targeting list |
| `productAd` | AdsListMetadataProvider | Product ad list |
| `keyword` | AdsListMetadataProvider | Keyword list - includes keyword groups and SB themes; see `matchType` |
| `negativeKeyword` | AdsListMetadataProvider | Negative keyword list, campaign-level and ad-group-level (see `businessType`) |
| `negativeTarget` | AdsListMetadataProvider | Negative product-target list (negative ASIN / negative brand) |
| `portfolio` | AdsListMetadataProvider | Portfolio list |
| `placement` | AdsListMetadataProvider | Placement list |
| `aiGroup` | AiGroupMetadataProvider | AI managed group list. Response is a **projection of the currently effective config** — see [`ai-group-effective-config.md`](ai-group-effective-config.md) |
| `aiGroup_schedule` | AiGroupScheduleMetadataProvider | Schedules of **one** managed group — **requires exactly one `profileId` and `filters.aiGroupId` only**, ignores pagination, rejects non-empty `orderBy` |
| `asin` | AsinMetadataProvider | ASIN product info (child ASIN + parent ASIN + product line, nested) |
| `automationRule` | AutomationRuleMetadataProvider | Enabled rule-type codes/names for given campaign(s) — **requires `amazonCampaignId` in filters; does not return template configuration** |
| `amcAudience` | AmcAudienceMetadataProvider | Targetable audiences bindable to a campaign — **requires `filters.campaignType`; one profileId; not paginated. One call returns ONE audience pool** - `filters.audienceSegmentType` takes a single value and defaults to `SPONSORED_ADS_AMC`, so query once per type to see both |
| `keywordGroup` | KeywordGroupMetadataProvider | Keyword-group suggestions — **requires `filters.asin`; one profileId; not paginated** |
| `suggestedKeyword` | SuggestedKeywordMetadataProvider | Keyword suggestions — **requires `filters.asin`; one profileId; not paginated** |
| `suggestedTarget` | SuggestedTargetMetadataProvider | Product **and** category targeting suggestions — **requires `filters.asin`; one profileId; not paginated** |
| `suggestedBid` | SuggestedBidMetadataProvider | Suggested bid for a keyword or for auto targeting — **requires `filters.asin` plus one of the two modes; one profileId; not paginated** |
| `sdCategory` | SdCategoryMetadataProvider | Marketplace category tree flattened into rows — **one profileId; requires keyword, parentCategoryId or level; not paginated; capped at 500** |
| `categoryBrand` | CategoryBrandMetadataProvider | Brands available to refine one category — **one profileId; requires one categoryId; not paginated** |
| `competitorProduct` | CompetitorMetadataProvider | Daily competitor report of **one own parent ASIN** — **one profileId; requires `filters.parentAsin` (from `entity=asin`) and `filters.reportType` (`1` = similar, same leaf category; `2` = related, different leaf category); no date range, no sorting, not paginated; at most the top 60 by `recommendationIndex`**. An empty or short result when `meta.hint` says the report is not generated does not mean there are no competitors. Row fields and how to read them: `sparkx-asin-deep-dive` → Step 0b |

### `currency` - a per-row field, plus an envelope fallback

A row's **`currency`** field holds that row's store currency. **It is emitted whenever the
underlying row carries one - it is not conditional on profile count**, so a single-profile
read can return it too (verified in the `asin` provider, whose row mapping adds it
unconditionally; the value is *omitted* rather than set to null when absent).

The envelope's `meta.currency` is the fallback, and **what it does varies by entity** - the
table below is the authority. Do not generalise from one entity to another.

**So: always prefer the row's own `currency`; fall back to `meta.currency` only when the row
has none, and treat a `USD` there as a claim to check rather than a fact.**

It is not listed in the per-entity tables below because it is not an entity field.
**`select` does not strip it**: the server re-adds `currency` after applying your projection,
so you never have to list it.

### Where the currency lives, per entity

| Entities | Single profile | Multiple profiles |
|---|---|---|
| AdsList entities | row `currency` **and** `meta.currency` when the currency resolves; if it does not, the row's `currency` is `null`, `meta.currency` is **dropped**, and a `meta.hint` says so | row `currency` only — `meta.currency` is omitted |
| `asin` | row `currency` when the downstream supplied one, plus `meta.currency` from the resolver — which **falls back to `USD`** if the lookup fails | row `currency` only — `meta.currency` is omitted |
| `aiGroup` | `meta.currency` only | `meta.currency` is **`"USD"`**, and amounts are **not** converted — see below |
| `aiGroup_schedule` | `meta.currency` only | n/a — **it requires exactly one `profileId`**; asking for several is an error, not a fallback |
| `keywordGroup`, `suggestedKeyword`, `suggestedBid` | `meta.currency` only | n/a — these accept exactly one profile |
| `automationRule`, `amcAudience`, `suggestedTarget`, `sdCategory`, `categoryBrand` | none | none — they return no amounts |

⚠️ **The two read-failure modes are opposite, so trust them differently.** When AdsList
cannot resolve a currency it **removes** `meta.currency` and flags it in `meta.hint` - absence
is the signal. `asin` instead goes through the resolver, which **substitutes `USD`** - so a
`USD` on an `asin` read may be a real answer or a failed lookup, and nothing in the response
distinguishes them.

⚠️ **`meta.currency: "USD"` can mean "we could not tell".** The resolver returns `USD` as a
fallback in three situations: more than one profile is in scope, the profile lookup failed, or
it came back without a currency code. In none of those has anything been converted - the
amounts are still each store's local currency.

So a `USD` label is only trustworthy when you asked for **one** profile and that store really
is a USD marketplace. In particular:

- **Never label a multi-store `aiGroup` figure as USD**, and never sum managed-group budgets
  across stores on the strength of that code. Query one profile at a time when the currency
  matters. (`aiGroup_schedule` cannot get into this state - it refuses a multi-profile request
  outright rather than returning a fallback.)
- On the bid-carrying suggestion entities the single-profile shape removes the multi-store
  ambiguity, but not the lookup-failure one - a suggested bid is in the store's own currency
  either way, so treat `USD` there as a label to verify, not a conversion.

When a customer needs the currency behind an `aiGroup` budget and you only have a fallback
`USD`, say the currency is not established rather than guessing.

### Money value types (string vs number - not uniform)

**Money types are not uniform across entities - check the per-entity table.**

- **Decimal strings** such as `"100.00"`: `targetBid`, `portfolioBudget`,
  `profileDailyBudgetCap`, and `placement.multiplier` (which is a **percentage, not an
  amount**: `"50.00"` = +50%). MCP passes these through unchanged.
- **Numbers**: campaign `dailyBudget` / `currentBudget` and adGroup `defaultBid` - the
  downstream sends decimal strings and MCP normalizes them to JSON numbers (a value that cannot
  be parsed, e.g. `"N/A"`, is kept as the original string). The `keyword` entity's `keywordBid`
  and `keywordCurrentBid` are numbers from the downstream already.
  ⚠ **`keywordCurrentBid` can be `0` for an entire store.** Observed in production:
  76,257 keywords in one profile all reading `0.00` while `keywordBid` was populated
  normally, and a second profile where the two fields matched row for row. Treat `0` as
  "no value", never as a bid, and never filter on it (`keywordCurrentBid >= 0.01` silently
  empties such a store and looks exactly like "no keywords matched").

Parse the string form before doing arithmetic, and never compare those as strings
(`"9.00" > "10.00"` is true as text).

Internal ids are numbers (`campaignId`, `adGroupId`, `targetId`, `keywordId`, `portfolioId`,
`aiGroupId`, `productAdId`); Amazon-side ids and `profileId` are strings (a `campaign` row's
`portfolioId` is the Amazon one, so also a string; `profileId` is a string on the `profile` entity too).

Dates are inconsistent: campaign dates are strings and may be `YYYYMMDD` or `YYYY-MM-DD` or
empty; portfolio dates are numbers (`YYYYMMDD`, `0` when unset). Build a date filter in the
shape a read of that same entity actually returned. `profileUseBudgetCap` can be `null` -
**null is not `false`**.

### The field to answer with, per entity

Answers go out by name (see `platform-notes/naming-in-answers.md` -> "Naming things in your answer"), so every
read that will be shown to a user needs its label field - and `select`, being a strict
projection, will not add it for you.

| Entity | Label field | Amazon-side id |
|---|---|---|
| `campaign` | `campaignName` | `amazonCampaignId` |
| `adGroup` | `adGroupName` | `amazonAdGroupId` (parent campaign: none - see below) |
| `keyword` / `negativeKeyword` | `keywordText` | `amazonKeywordId` |
| `target` / `negativeTarget` | **none** - see below | `amazonTargetId` |
| `productAd` | **none** - use `asin` + `sku` | `amazonAdId` |
| `asin` / `parentAsin` | `asinTitle` / `parentAsinTitle` | the ASIN itself is Amazon-side |
| `portfolio` | `portfolioName` | `amazonPortfolioId` |
| `profile` | `profileName` | `profileId` is already Amazon-side |
| `aiGroup` | `aiGroupName` | **none** - platform-only object, report `aiGroupId` |
| `placement` | the placement label itself | n/a - an enum, not an object |

`automationRule` returns `enabledRuleNames`, already human-readable and already localized.

**Three entities have no name to report**, so "answer with the name" needs a different shape
for them - say *what the thing is*, not a bare identifier:

| Entity | What identifies it | How to say it |
|---|---|---|
| `productAd` | `asin` + `sku` | "推广商品 B0XXXXXXXX (SKU: ...)" |
| `target` | `targetText` — an ASIN, a category, or an expression, depending on `targetType` | "商品定向 B0XXXXXXXX" / "类目定向 Headphones" — name the kind, then the value |
| `negativeTarget` | `negativeTargetText` — **the ASIN, or the brand id** | "否定商品 B0XXXXXXXX" / "否定品牌 <id>" — and say it is a brand id when that is what it is |

⚠️ `targetText` / `negativeTargetText` are **not** display names, so do not present them as
one. A brand id in particular is a number the user has no way to recognise: label it rather
than dropping it into a sentence where a brand name belongs.

The suggestion entities are recommendations rather than objects in the account, so they carry
no id/name split: report `audienceName` (with `audienceId` when binding one), `keywordText`,
`keywordGroupText`, `categoryName` / `categoryPath`.

## Fields by Entity

Each entity's fields are in their own file, so read only the one you need:

| Entity | File |
|---|---|
| `campaign` | [field-reference-campaign.md](field-reference-campaign.md) |
| `aiGroup` | [field-reference-ai-group.md](field-reference-ai-group.md) |
| `asin` | [field-reference-asin.md](field-reference-asin.md) |
| profile, adGroup, target, productAd, keyword, negativeKeyword, negativeTarget, Filtering and id types on these three entities, Joining campaigns to portfolios, Field-name traps across these entities, Performance data lives under a different entity, If these ids are headed for a write, portfolio, placement, aiGroup_schedule (managed-group schedules), sdCategory, categoryBrand, automationRule, Explicit sorting validation | [field-reference-other-entities.md](field-reference-other-entities.md) |
