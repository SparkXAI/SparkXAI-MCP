# `get_dsp_entity_metadata` - current configuration

One advertiser per call; `advertiserId` is required. Only `advertiser` accepts `advertiserIds` (an
array) instead, and returns every authorized advertiser when both are omitted. Every other entity
rejects `advertiserIds`.

Every call also takes **`userContext`** - a non-empty summary, at most 100 characters, of what the
user asked and why you are calling. It is required on all three DSP tools.

```json
{"entity": "order", "advertiserId": "585824015429908093", "pageSize": 50,
 "userContext": "Listing the advertiser's orders to map Amazon ids to local ids"}
```

## The ten entities

| entity | What it is | Its own filter keys |
|---|---|---|
| `advertiser` | the DSP advertiser and its linked Amazon account | `likeKeyword`, `countryCodes` |
| `order` | **the DSP campaign** | `dbCampaignIds`, `campaignIds`, `likeKeyword`, `inKeyword`, `campaignStatus`, `campaignDeliveryStatus`, `goal`, `labelIds` |
| `lineItem` | **the ad group** | `dbCampaignIds`, `dbAdGroupIds`, `adGroupIds`, `likeKeyword`, `inKeyword`, `inventoryTypes`, `adGroupStatus`, `campaignStatus`, `adGroupDeliveryStatus`, `campaignDeliveryStatus`, `labelIds`, `targetFilters` |
| `creative` | the creative itself | `likeKeyword`, `inKeyword`, `creativeIds`, `creativeExperiences`, `approvalStatuses`, `labelIds` |
| `creativeAssociation` | one row per ad group x creative link | `dbCampaignIds`, `dbAdGroupIds`, `labelIds`, `likeKeyword`, `inKeyword`, `creativeAssociationStatus`, `approvalStatusList` |
| `aiGroup` | AI managed group and its settings | `likeKeyword`, `searchKey`, `aiGroupIds`, `status`, `promotionTargetTypes` |
| `audienceSegment` | audience catalog, one row per audience per country | `likeKeyword`, `inKeyword`, `audienceIds`, `countryCode`, `statuses`, `categories`, `subCategories` |
| `supplySource` | supply source catalog | `likeKeyword`, `countryCodes` |
| `deal` | the advertiser's private deals plus public deals of its sites | `likeKeyword`, `dealIds`, `externalDealIds`, `dealTypes`, `countryCodes` |
| `label` | one row per label group with its leaf labels | `type` (**required**: `dspCampaign` / `dspAdGroup` / `dspCreative`), `likeKeyword` |

`flight`, `target` and `product` are **not** metadata entities and are rejected with "is not
available yet". Flight data is read from the `flights` field of an order.

## Selecting fields

Omit `select` for the entity's core fields, give a non-empty array of **top-level** field names for
a subset, or `["*"]` for everything. At most 100 fields. To read something nested - a line item's
targeting, say - select the top-level field that holds it (`targets`) and read inside the returned
object. Labels on a row come from `labels`.

Activation status and delivery status are **separate fields**: a row can be active and not
delivering. Check the one you mean against the filter key you used.

## Paging, sorting, counting

- `page` from 1, `pageSize` **1-200**, default 100. The Sponsored Ads limit of 500 does not
  apply. `select` takes **first-level fields only, at most 100**; omitted, you get the entity's
  core fields, and `["*"]` returns everything.
- **Sorting is not supported.** Never send `orderBy`, not on the first page and not on a later one.
  **Omit the parameter - an empty array counts as explicitly passing it and is refused the same
  way**, before the request reaches any downstream service. If the answer needs an order, fetch the
  pages and sort them yourself, and never read a Top N off the order rows happen to come back in.
- **A later page changes only `page`.** Keep `entity`, `advertiserId`, `select`, `filters` and
  `pageSize` exactly as the first successful call had them - adding a sort "for stable paging" is
  not available here.
- **To count objects, do not fetch them.** Ask for `page: 1`, `pageSize: 1` with the fewest
  identity fields and read **`meta.total`** - never the number of rows on the page, which that call
  deliberately holds to one. A `meta.total` for several advertisers at once is **not** each
  advertiser's count - count one advertiser per call.
- `meta.hasNextPage` true on a page means that page is not the whole set; it does not mean the call
  failed. The set is complete when every page succeeded, the page numbers are continuous, the last
  has no next, and the de-duplicated row count matches `meta.total`.

## Matching values

`campaignIds` (order) and `adGroupIds` (lineItem) take complete **Amazon** ids as strings, at most
200 - the way to look up several objects by the ids a user gives. An object that has no Amazon id
never matches them. `dbCampaignIds` / `dbAdGroupIds` take the local ids.

`audienceSegment.audienceIds` takes audience **catalog** ids only. The `audienceId` that
`get_dsp_perf` returns can be a raw report segment id when the catalog has no match, and looking
such an id up returns no rows - that is not an error, so do not retry or look the ids up in bulk.
The audience name is already on the `get_dsp_perf` row as `audienceName`; read it there.

`likeKeyword` is a fuzzy search; `inKeyword` is **one complete word**, never a list, and the two are
mutually exclusive. `creativeIds` takes complete numeric Amazon creative ids, de-duplicated, at most
50, and cannot be combined with either keyword. Country codes are two upper-case letters and `UK` is
treated as `GB`; `audienceSegment.countryCode` is a single value while `supplySource` and `deal`
take arrays. Enum values are in [`metrics.md`](metrics.md) under "Filter enums".
