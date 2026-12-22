# DSP metrics: catalogs and scales

**Read this before quoting any ratio, share or amount.** Metric names are DSP's own, in camelCase -
they are not the Sponsored Ads names and must not be translated between the two. An unknown key is
rejected with the list of the ones that entity accepts.

## The three scales - the most expensive mistake here

| Where | A value of 0.25 means | A value of 25 means |
|---|---|---|
| **Ratios on the five delivery levels** (advertiser, aiGroup, order, lineItem, creative) - `ctr` and the other rate metrics | 0.25% | 25% |
| **`product` report** - every share and ratio (`shareTotalPurchases`, `sharePurchases`, `shareProductSales` and the rest), and metric conditions on them in `filters` | **25%** | 2500%, so you have misread something |
| **`audienceSegment` and inventory shares** (`supplySource` / `placement` / `deal`) | 0.25% | **25%** |

So the same word "share" is read three ways depending on which report produced the row. Never infer
the scale from the field name, and never carry a scale across reports. ROAS metrics are multiples,
not percentages. When in doubt, say which report the number came from.

## Which catalog applies

| Report | Catalog |
|---|---|
| `advertiser`, `aiGroup`, `order` | **174** |
| `lineItem`, `creative` | **129** - the same catalog minus the 45 that only the campaign day report carries (reach, the fee amounts and the off-Amazon event counts among them) |
| `audienceSegment` | **35**, its own |
| `product` | **33**, its own - conversion metrics only |
| `supplySource`, `placement`, `deal` | **108**, one shared inventory catalog |

Common names, so the right one is asked for first time:

- **Spend**: `spend` on the five delivery levels, **`totalCost`** on the inventory reports.
- **Impressions and clicks**: `impression` and `click` (singular) on the delivery levels,
  `impressions` / `clicks` (plural) on the inventory reports.
- **An order's promoted-product orders, sales and ROAS**: `pOrders`, `pSales`, `promotedRoas`.
  The **brand-wide** equivalents are `totalPurchases`, `totalSales`, `totalRoas`. These answer
  different questions - say which one a number is. `totalSales` minus `pSales` is brand halo sales,
  not off-Amazon sales; off-Amazon sales are `combinedProductSales` minus `totalSales`.
- **`product` report**: promoted (`purchases`, `unitsSold`, `detailPageViews`), brand halo
  (`purchasesBrandHalo` and friends) and brand totals (`totalPurchases`, `totalUnitsSold`) are three
  separate families. Do not add a promoted figure to a brand-total figure.
- **One currency across advertisers.** Amounts without a suffix are in the report's original
  currency; `Usd`-suffixed keys are USD whatever the row's `currencyCode` says. To rank, compare or
  add across advertisers:
  - delivery levels: the `Usd` keys (`spendUsd`, `pSalesUsd`, `totalSalesUsd`, ...);
  - the three inventory reports: `currency=usd` - the only reports that accept it;
  - `audienceSegment` and `product`: no USD form, and `currencyCode` is the advertiser's label, not
    necessarily the report's currency - keep each advertiser separate, even when the labels match.

  Not every amount has a `Usd` key - `supplyCost`, `combinedProductSales` and the per-event
  off-Amazon CPAs have none - so never build a key by adding the suffix; an unknown key is rejected.

## Filter enums

| Key | Values |
|---|---|
| `campaignStatus`, `adGroupStatus` | `ACTIVE`, `INACTIVE` - one value per condition |
| `campaignDeliveryStatus` | `DELIVERING` `ENDED` `ADGROUPS_NOT_RUNNING` `READY_TO_DELIVER` `SUSPENDED` `INACTIVE` `OTHER` `NONE` |
| `adGroupDeliveryStatus` | `DELIVERING` `ENDED` `INACTIVE` `READY_TO_DELIVER` `CREATIVES_NOT_RUNNING` `OTHER` `NONE` |
| `goal`, `goals` | `AWARENESS` `CONSIDERATION` `CONVERSION` |
| `aiGroup.status` | `unused` `opened` `canceled` - single value |
| `promotionTargetTypes` | `Drive_Order_Increase` `Consideration` `Maintaining_Stable_Orders` |
| `approvalStatuses`, `approvalStatusList` | `APPROVED` `WAITING_FOR_LINEITEM` `REJECTED` `PENDING` `APPROVED_WITH_EXCEPTIONS` `NOT_APPROVED` |
| `creativeAssociationStatus` | `ACTIVE` or `INACTIVE` - single value |
| `audienceSegment.statuses` | `Processing` `Active` `Failed` `Deprecated` `Deactivated` `Pending` |
| `dealTypes` | `PROGRAMMATIC_GUARANTEED` `PRIVATE_AUCTION` `PREFERRED` |
| `label.type` | `dspCampaign` `dspAdGroup` `dspCreative` - required, single value |
| `product.reportGranularity` | `ASIN level` or `Parent ASIN level` |
| `product.asinConversionTypes` | `Promoted`, `Brand halo` - omitted or with both values, a row may combine the two and its `conversionType` is unreliable; pass one value per call to keep them apart |
| `supplySource.inventoryTypes` (performance) | `AMAZON` `AMAZON_PUBLISHER_DIRECT` `THIRD_PARTY_EXCHANGE` |

The full value lists for the three long enums, and the business rules behind the catalogs,
are below.

## What a metric can be broken down to

The source of truth here is the DSP field / metric requirements sheet, measured against the real
fact tables. Two things follow from it:

**An order-level-only tier exists.** These 45 keys are in the advertiser / aiGroup / order catalog
and **not** in the line item or creative one: `reach`, the off-Amazon CPAs (`leadCpa`, `signUpCpa`,
`checkoutCpa` and the other per-event ones), ten share metrics (`shareAtc` among them), the fee
amounts, the off-Amazon event counts and `combinedProductSales` (both listed below). A line
item or creative query rejects them, and that is not a bug to retry. When a request needs one of
them *per line item*, say it cannot be done and offer the order-level figure.

`reach` adds up each order's daily reach and is **not de-duplicated** across days or orders, so it
is not a count of unique people - never write "reached N people".

**Fee amounts, order level only.** `amazonPlatformFee`, `amazonAudienceFee`, `agencyFee`,
`thirdPartyFees` (third-party fees) and `totalAiCost`, each also as a `Usd` key
(`agencyFeeUsd`, ...). `totalAiCost` is what AI-managed delivery spent, not one more fee: show it on
its own line and never add it to the fees or to spend - it is already part of spend. Which fees make up a
"service fee" is the question's definition, not a field - add up only the keys it names.

**Off-Amazon event counts, order level only.** `lead`, `signUp`, `pageViews`, `addToShoppingCart`,
`checkout`, `search`, `contact`, `subscribe`, `application`, `appStoreFirstOpens`, `other` -
integers, `0` when the event did not happen. There is no total key: add up the events the question
names.

- **`offAmazonCpa` is not a period CPA.** It adds up the daily report's CPA, so over more than one
  day it is a sum of daily ratios. For an off-Amazon CPA over a period, divide `spend` by the event
  counts the question names; never present `offAmazonCpa` for a multi-day range as the CPA.
- **`combinedProductSales`** is on- plus off-Amazon product sales, in the original currency only. It
  already contains `totalSales`; never add the two. Off-Amazon sales are `combinedProductSales`
  minus `totalSales`.

**Not available at any level.** The Pixel conversion counts are in no catalog, order level included.
Say they cannot be read here; do not retry at another grain.

By contrast `Total cost` and `Supply cost` sit in all five fact tables, so they do drill down to
creative, placement and audience.

**DSP carries no organic business metrics.** There is no TACOS, Buy Box, session or glance-view
data anywhere in DSP - every metric here is ad-attributed. A question about a product's overall
store performance has to go to the Sponsored Ads / ASIN side, not here.

**Attributed metrics use a 14-day window.** Do not compare them with a Sponsored Ads figure on a
7-day window as though they were the same measure.

## Metrics that carry a known risk

From the same sheet, four classes worth checking before quoting a number:

| Class | What it means |
|---|---|
| **Zero denominator** | A ratio or share with nothing to divide by comes back `null` on the delivery and inventory reports - not a measured 0. Two reports return a number instead: `audienceSegment` shares are `0`, and `product` shares are `0` when the whole scope is 0, so a `0` share there can mean "nothing to share" |
| **Not addable** (12 metrics) | `Click-throughs`, `Product sales` and others must not be summed across rows or compared across reports - the definitions differ by table |
| **Naming inconsistent** (11 metrics) | `Total cost` / `Supply cost` among them: the same idea has different names in different reports. Quote the report with the number |
| **Share denominators** | A cross-row share divides the row by the total of every row of that period in the queried scope - the scope the dimension filters set (ids, `searchText`, `inventoryTypes`, ...), before metric conditions, sorting and paging, so a metric condition never changes a share. Present it as "share of the queried scope", never as market share. On the inventory reports the **amount** shares (`shareTotalProductSales`, `pShareProductSales`) divide only by rows of the same `currencyCode` under `currency=local`, so each currency adds up to 100% on its own; count shares divide across currencies; under `currency=usd` the amount shares are of the USD total. Two exceptions: `shareClickThroughPurchases` and `shareClickThroughDpv` are ratios inside the row (over its own brand purchases / detail page views), and `supplySourceShareWithinCreative` divides by `creativeImpressions` |

`brandedSearchRate` is already a percentage - branded searches / impressions x 100 - so 0.25 means
0.25%. Do not multiply it again. Where a ratio and its counts both come back, recomputing from the
counts is still a good check.

## The long enums, in full

Values are exact and case-sensitive. Keep leading zeros on any id; a value not on its list is
rejected.

### `creative.creativeExperiences` (metadata) - 43 values

`DYNAMIC_ECOMMERCE` `DYNAMIC_ECOMMERCE_MOBILE_AAP` `DYNAMIC_ECOMMERCE_MOBILE_OO`
`DYNAMIC_ECOMMERCE_HQP` `RESPONSIVE_ECOMMERCE` `LEGACY_RESPONSIVE_ECOMMERCE`
`DYNAMIC_ECOMMERCE_PINPOINT` `IMAGE` `IMAGE_MOBILE_OO` `IMAGE_MOBILE_AAP` `IMAGE_FIRE_TABLET`
`VIDEO_CREATIVE_BUILDER` `VIDEO` `STREAMING_TV_VIDEO` `ONLINE_VIDEO` `THIRD_PARTY`
`THIRD_PARTY_VIDEO` `THIRD_PARTY_DISPLAY` `LEGACY_THIRD_PARTY_DESKTOP`
`LEGACY_THIRD_PARTY_VIDEO` `THIRD_PARTY_AUDIO` `THIRD_PARTY_VIDEO_STAGING` `OTT_STUDIO`
`AMAZON_VIDEO_ADS_FULL_VIDEO` `STREAMING_TV_STUDIO` `THIRD_PARTY_MOBILE_AAP` `NATIVE`
`STANDARD_DISPLAY` `AMAZON_VIDEO_ADS_FULL_VIDEO_MOBILE_OO` `DIGITAL_SIGNAGE` `AUDIO_PODCAST`
`AUDIO` `STANDARD_AUDIO` `FIRE_TABLET_AMAZON_VIDEO_ADS` `OTHER` `LEGACY_VIDEO`
`ASSET_BASED_CREATIVE` `BRAND_STORE` `REWARDED_AD` `PODCAST` `LEGACY_PODCAST`
`LEGACY_STANDARD_AUDIO` `LEGACY_INTERACTIVE_AUDIO`

### `lineItem.inventoryTypes` (metadata) - 14 values

`DISPLAY` `STANDARD_DISPLAY` `AAP_MOBILE_APP` `AMAZON_MOBILE_DISPLAY` `VIDEO` `STREAMING_TV`
`ONLINE_VIDEO` `AUDIO` `PODCAST` `AUDIO_AMAZON_DEAL` `STREAMING_TV_AMAZON_DEAL` `LIVE_EVENTS`
`FIRE_TABLET_AND_KINDLE` `OTHER`

**This is not the performance `inventoryTypes`.** On `get_dsp_perf` the key of the same name takes
only `AMAZON`, `AMAZON_PUBLISHER_DIRECT` and `THIRD_PARTY_EXCHANGE`. One name, two lists, two tools.

### `lineItem.targetFilters` (metadata) - 30 types

An array of objects; each needs a `type` from this list and a non-empty array of string `values`:

`AD_INITIATION` `AD_PLAYER_SIZE` `APP` `AUDIENCE` `AUTO` `BRAND_SAFETY_CATEGORY`
`BRAND_SAFETY_TIER` `CONTENT_DURATION` `CONTENT_GENRE` `CONTENT_INSTREAM_POSITION`
`CONTENT_OUTSTREAM_POSITION` `CONTENT_RATING` `DEAL` `DEVICE` `DOMAIN` `IAB_CATEGORY`
`INVENTORY_SOURCE` `KEYWORD` `LOCATION` `NATIVE_CONTENT_POSITION` `ON_SCREEN_POSITION`
`PLACEMENT_TYPE` `PRE_BUILT_AUDIENCE` `PRODUCT` `PRODUCT_CATEGORY` `SAVED_GROUP` `SKIPPABILITY`
`SUPPLY_SOURCE` `THIRD_PARTY` `VIDEO_AD_FORMAT`

Four rules on the items:

- Only **`AUDIENCE`** may carry a two-letter upper-case `countryCode`.
- Only **`SUPPLY_SOURCE`** may carry `supplySourceType`: `AMAZON`, `AMAZON_PUBLISHER_DIRECT`,
  `THIRD_PARTY_EXCHANGE`.
- **`DEAL` and `SUPPLY_SOURCE` take no `negative`**; the other types may take a boolean one.
- `DEVICE` values are `CONNECTED_DEVICE`, `CONNECTED_TV`, `DESKTOP`, `MOBILE`, `OTHER`;
  `PLACEMENT_TYPE` accepts only `REWARDED`. Every other type takes that type's own verified enum or
  real object ids.
