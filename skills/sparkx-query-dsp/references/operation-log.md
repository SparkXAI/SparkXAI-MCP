# `get_dsp_operation_log` - who changed what

One advertiser per call, as a decimal string. **There is no batch variant**: several advertisers
means one call each, with that advertiser's own objects and its own time window.

## Two log types, queried separately

| `logType` | Covers |
|---|---|
| `RESOURCE` | field changes on ads - the actor and the old / new values |
| `AI_GROUP` | managed-group changes, AI commands, the decision reasons and execution failures |

Need both? Query twice - one type does not contain the other. De-duplicate each on `uuid` (see
"Paging").

## The request has three required top-level parts

`logType`, `query` and `userContext` - **the advertiser, the time window and the paging all go
inside `query`**, not beside it. A flat payload is rejected.

```json
{"logType": "RESOURCE",
 "query": {"advertiserId": "585824015429908093",
           "startDateInMillis": 1764576000000, "endDateInMillis": 1764662399999,
           "adGroupIds": ["987654"], "page": 1, "pageSize": 100},
 "userContext": "User asked who paused this line item yesterday"}
```

Here "yesterday" is 2025-12-01 for an advertiser in `America/Los_Angeles` (UTC-08:00 that day),
so the window is that local day, not the UTC one (see "The time window is Unix milliseconds").
`adGroupIds` holds the line item's local `dbAdGroupId`; it also returns the line item's linked
creatives. `campaignIds` would return every line item and creative under the order as well.

An unknown key inside `query` rejects the whole request (`Unknown DSP log filter`) - it is not
ignored.

An optional top-level `select` lists the record columns to return; omit it for all of them. Use it
when scanning many records, and keep the columns that de-duplication and the success check need:

```json
{"select": ["uuid", "requestId", "operationTimeInMillis", "operationSuccess",
            "fieldName", "fieldPreviousValue", "fieldCurrentValue"]}
```

When the lookup is by Amazon id through `query.resourceSearchText` (below), also keep
`amazonResourceId`, `resourceType` and `resourceId` - without `amazonResourceId` the rows
cannot be matched to the id, and a name hit would be read as the object's history or the
object's real rows thrown away as "no record".

`select` chooses columns; `query.fieldNames` filters rows.

## The time window is Unix milliseconds

`startDateInMillis` and `endDateInMillis`, both inclusive. A calendar date is not accepted, and
**this is where answers go wrong**:

- Convert in the **advertiser's business time zone**, not UTC and not your own: the first day's
  00:00:00.000 through the last day's next midnight minus one millisecond.
- The time zone comes from the advertiser's metadata (`timezone`), unless the user named one.
- **A future end time is rejected** (`Invalid DSP log time range`), so for a window that includes
  today, `endDateInMillis` is the **earlier of** that day's last millisecond **and now**. Taking
  the end of today fails the whole call.
- **Across a daylight-saving change the two bounds have different offsets.** Take each bound's own
  offset; do not apply one offset to the whole range.
- **Do not calculate timestamps in your head.** Compute them, then convert back and check the dates
  read as intended before sending.

## Ids are the local ones

`campaignIds` and `adGroupIds` take the **local database ids** (`dbCampaignId`, `dbAdGroupId`), not
the Amazon ids that the order and line item performance reports use. Take them from the same
advertiser's metadata. Given only Amazon ids, either look them up first with
`get_dsp_entity_metadata` - `filters.campaignIds` on `order`, `filters.adGroupIds` on `lineItem`,
several in one call - and hand over the local ids, or put one complete Amazon id (at most 200
characters) in `query.resourceSearchText`. That search also matches resource names, so: set
`resourceTypes` to the object's type (`Campaign` for an order, `AdGroup` for a line item,
`Creative` for a creative), keep `amazonResourceId` in `select`, page to the end, and only then
keep the rows whose `amazonResourceId` equals the id. It finds the object's own rows; the child line
items and creatives that `campaignIds` / `adGroupIds` include still need the local ids.

Rows keep the two id spaces apart: local `resourceId` / `firstLevelResourceId` /
`secondLevelResourceId` against Amazon `amazonResourceId` / `amazonCampaignId` / `amazonAdGroupId`.
Quote the one the user can recognise, and say which it is.

## Who the operator was

Filter on **`operatorTypes`** - `AMAZON`, `AI`, `USER`, `UNKNOWN` - rather than trying to tell
actors apart by name. If you filter by `operatorIds` instead, note that **`-1` is Amazon and `-3`
is the AI**: a numeric operator id is not evidence of a person.

The display name for an Amazon or AI change **can come back empty**. An empty name is not an
unknown actor - take the actor from the operator type, and never report an AI or Amazon change as
a person's.

## Targeting changes are recorded in container fields

Device type, mobile device, mobile environment and orientation are **not** separate log fields:
they are recorded together inside one container field, `deviceTargets`. The same holds for
`videoAdFormatTargets`, `adPlayerSizeTargets`, `domainTargets` and
`supplySourceInventorySourceTarget`. So "what changed about device targeting on this line item" is
answerable; "when did the device *type* change, separately from orientation" is not. Say which of
the two you are giving.

## Field names for line item settings

Filter on them with `query.fieldNames`. Three common line item settings are logged as:

| Setting | `fieldName` |
|---|---|
| Budget | `budget.budgetAmount` |
| Max bid (max average CPM) | `bid.maxAverageCpm` - not `bid.baseBid`, which is the base bid |
| Frequency cap | `frequencies` |

A first-time setting can also be logged with `operationType` `UPDATE` and an empty
`fieldPreviousValue`, so `operationType` does not tell a first setting from a change. An empty
previous value does not prove one either - the field may have been cleared earlier, or the old value
not recorded. Report it as "no previous value in the record". Check `operationSuccess` first: a
failed record's new value never took effect.

## Paging

`page` from 1 and `pageSize` **1-2000, default 25**; `orderBy` is the single word `descending`
(default) or `ascending`, not the object form the other two tools take.

**This tool's response carries no `meta`** - but it does carry a count, one level up from where
the other two tools put theirs:

| Field | What it is |
|---|---|
| `data.records.total` | the number of matching **field-level** rows, repeated versions included (see below). Page until what you have pulled equals it, **per `logType`** - the two types are counted separately |
| `data.records.list` | the rows of this page |
| `data.status` | `EMPTY` only when `total` is 0. **Paging past the last page gives an empty `list` but still says `SUCCESS`** - an empty page is not an error, and `SUCCESS` is not a sign there was more |
| `data.coverageStatus` | always `UNKNOWN` |
| `data.limitations` | always the same four codes |

**Rows can repeat, in both log types - de-duplicate on `uuid`.** The log store can return several
versions of one change; each is counted in `total` and listed once, and the server does not remove
them (on one test advertiser `total` was 2,716, and 2,034 after de-duplication). So:

- judge whether paging is complete from the **raw** rows pulled, against `total`;
- count and list changes only after de-duplicating on `uuid` across every page;
- one row is one changed field, and one operation can change several fields (those rows share a
  `requestId`) - say whether a number counts field changes or operations.

**The source never claims its history is complete.** `coverageStatus` is fixed at `UNKNOWN` and
`limitations` always carries `SOURCE_COMPLETENESS_AND_RETENTION_NOT_PROVIDED` - so even when your
row count matches `total` exactly, the most you may say is **"every record the API returned for
this window"**, never "the complete change history for this window".

Two of the other codes change how you word an answer:

- **`EMPTY_RESULT_DOES_NOT_PROVE_NO_OPERATION`** - no rows does not mean nothing happened. Say "no
  change was recorded", never "nothing was changed".
- **`RESOURCE_METADATA_IS_CURRENT`** - the names and resource details on a row are today's, not the
  ones in force when the change was made. A renamed object shows its new name on an old row.

Page to the end before answering, and never present a truncated list as the full set of changes.
