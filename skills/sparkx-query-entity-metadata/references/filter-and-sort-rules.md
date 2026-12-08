<!-- Split out of SKILL.md; SKILL.md keeps a short summary and a pointer here. -->
# `get_entity_metadata` - AdsList filter and sort rules

## AdsList filter and sort rules (enforced - you get an error, not a silent fallback)

**Scope: the AdsList entities only** - `profile`, `campaign`, `adGroup`, `target`, `keyword`,
`negativeKeyword`, `negativeTarget`, `productAd`, `portfolio`, `placement`. `aiGroup`,
`aiGroup_schedule`, `asin`, `automationRule` and the five suggestion entities (`amcAudience`,
`keywordGroup`, `suggestedKeyword`, `suggestedTarget`, `suggestedBid`) come from other
providers and **do not share these validations** - each has its own, so check the entity's own
section rather than assuming either way. `aiGroup`, for example, now **rejects** a bad sort
instead of absorbing it: more than one `orderBy` rule (`aiGroup supports exactly one orderBy
rule`), a field outside its sortable list, or a direction that is neither `ASC` nor `DESC` are
all errors. Earlier guidance here said it silently took the first rule and treated anything but
`ASC` as descending - that is no longer true.

The AdsList service used to fail silently on several of these. **It now rejects them**, so a
request that would once have quietly returned the wrong rows returns an error instead. Build
requests to these rules rather than discovering them at runtime.

⚠️ **Unknown filter keys are now rejected on every entity, not just AdsList** - and this is the
failure that used to be worst, because an ignored filter returned a full unfiltered page that
looked like a successful answer. `asin`, `asset`, `sdAudience`, `automationRule` and `pageAsins`
each have a key whitelist; `pageAsins` and the suggestion entities also reject keys they do not
document. A misspelled key (`asins` for `asin`) is an error now, never a silent full scan.

**On `entity=asin` the *shape* of the value is checked too.** These used to be skipped and are
now `invalid_params`:

| Field | Rejected shapes |
|---|---|
| `asin` / `parentAsin` / `sku` / `asinInventoryStatus` | numbers, `notin`, `like`, `{"in": <not an array>}` |
| `asinBrand` | bare arrays and `{"in": ...}` |
| `asinTitle` | a bare string |
| `asinIsDelete` | strings and booleans |
| the three eligibility-status fields | arrays |
| `productLineParentName` | any other object or array |
| range fields (`asinBsr`, `asinPrice`, inventory, availability days) | a scalar, or an empty object - including an availability window that would otherwise be ignored |

**Empty arrays and `null` values behave differently per entity** - there is no rule that covers
all of them:

| Entity | Empty array | `null` value |
|---|---|---|
| `asin` | rejected | counts as "not passed" |
| AdsList entities | rejected | **not** dropped - the field becomes an `eq` comparison against `null`, which is not the same as omitting it. Pass a real value or leave the field out |
| `aiGroup` | rejected (`must contain at least one non-null value`) | **rejected** (`cannot be null`), and a list containing `null` is rejected too |
| `asset`, `sdAudience` | **accepted and ignored** - `assetSubType: []` comes back unfiltered | counts as "not passed" |

So on `asset` and `sdAudience` a malformed filter can still pass silently; check the row count
against what you expected there rather than assuming an error would have caught it. `productLineParentId` / `productLineChildId` now accept a plain array of integers
as a synonym for `in`, while `{"in": ["abc"]}` is a parameter error rather than a raw number
parse failure.

Two consequences for how you work. A rejected filter means the field name or the value shape is
wrong - re-read the field table rather than dropping the filter and reporting the unfiltered
rows as an answer. And when a filter returns every row, **check the filter against the result
before concluding anything**: a correct condition can legitimately match everything (every
campaign really is `enabled`), while on `asset` and `sdAudience` it may instead mean the filter
was ignored. The row count alone does not tell you which.

**1. Paging and `total` (this one applies to every paginated entity).** `meta.total` is the
exact number of matching rows - use it directly, **do not page through results to count
anything.** `meta.hasNextPage` is derived from `total` when the downstream supplies one; when
it does not, `total` is omitted and `hasNextPage` falls back to "this page came back full", so
a completely full last page can report `hasNextPage: true` and cost one extra empty request.
`automationRule`, `aiGroup_schedule` and the five suggestion entities (`amcAudience` / `keywordGroup` / `suggestedKeyword` / `suggestedTarget` / `suggestedBid`) are not paginated at all and carry none of these.

**2. Only `>=` and `<=` exist.** `>` and `<` are **rejected**:
`Strict comparison operators > and < are not supported ... do not substitute them unless
intended.` If you need a strict bound, use the inclusive one and drop the boundary rows
yourself.

**3. One operator per field**, except the `>=` + `<=` pair, which may be combined into a
range. Anything else is rejected (`supports only one operator, except the combined inclusive
>= and <= range`).

**3b. A range must be closed - a lone `>=` or a lone `<=` is rejected.** `One-sided range
filters are not supported for AdsList field '<field>'. A closed inclusive range requires both
>= and <= bounds. Do not invent a missing bound or remove the requested restriction.` Take the
error at its word: when the user asked for "budget over 50", do not silently add an upper
bound you made up, and do not drop the condition and report unfiltered rows as if they matched.
Either supply a bound you can justify (the entity's own maximum, a figure the user gave) and
say which one you used, or page the rows and apply the threshold yourself.

**4. The operator set is exactly** `in`, `notin`, `like`, `!=`, `ne`, `>=`, `<=`. Anything else
is rejected, including **`eq`** - equality is expressed by assigning the value directly
(`{"campaignState": "enabled"}`), not by `{"eq": ...}`. An empty operator object and a `null`
operator value are both rejected too.

**4b. `campaignState` and `costType` values are validated, case-sensitively.** A bad value is
rejected with `Invalid <field> '<value>'. Allowed values (case-sensitive): [...]` instead of
silently returning nothing, so `"Enabled"` and `"ENABLED"` now fail rather than looking like
"no campaigns". `campaignState` accepts `enabled` / `paused` / `archived`; `costType` accepts
`cpc` / `vcpm`, plus the empty string.

Two things about `costType` that the value list does not show:

- **`cpc` means "not vcpm", not "stored as cpc".** SP campaigns store an empty `costType`, so
  an equality match on `cpc` would miss all of them. The filter is rewritten to `!= vcpm`, the
  same definition the campaign page uses, and campaign rows report a blank stored value back
  as `cpc`. The empty string is accepted as a filter value for the same reason - it is the
  only enum field where blank is legal.
- **Selecting both values is not a filter.** `{"costType": {"in": ["cpc", "vcpm"]}}` covers
  every campaign, so the condition is dropped before the call. Excluding both
  (`{"notin": ["cpc", "vcpm"]}`) matches nothing and is rejected outright:
  `Filter 'costType' excludes both cpc and vcpm, which matches no campaign`.

**5. `orderBy` is validated.** It throws on: more than one rule (`AdsList supports exactly one
orderBy rule`), any sort on `placement`, a field that is not sortable for that entity, or a
direction other than `ASC` / `DESC`. So a bad sort field no longer silently degrades to the
default order - the call fails, which is what you want before reporting a "Top N".

**6. `like` is always "contains".** Every `%` you write is stripped. A literal `%` cannot be
matched. **Exact matching is still available** - pass the bare value, which maps to equality:
`{"campaignName": "Exact Campaign Name"}` (a bare array maps to `in`).

**7. `placement` has no sorting and an unstable page order.** `orderBy` on it is rejected, and
`meta.hint` says `Page order is not stable.` Never take "Top N placements" from its page order.
(The earlier gap where Sponsored Brands adjustments were not returned **has been fixed**: SB
now expands to `topOfSearch` / `home` / `detailPage` / `other`, SP to `topOfSearch` /
`productPage` / `restOfSearch` / `siteAmazonBusiness`. Rows with no adjustment value are
still skipped.) `topOfSearch` means a different placement on SP than on SB — see
`references/metadata-enum-i18n.md`.
