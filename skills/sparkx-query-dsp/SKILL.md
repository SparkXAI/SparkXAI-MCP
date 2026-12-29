---
name: sparkx-query-dsp
description: >-
  Read Amazon DSP: advertiser, order (DSP campaign), line item, creative, audience, product,
  supply source, placement and deal - their current configuration, their performance over a date
  range, and who changed what. One advertiser per call. DSP orders and line items are not
  Sponsored Ads campaigns and ad groups, and DSP reads need their own permission.
metadata:
  version: 1.0.3
---

# Query Amazon DSP

<!-- shared:tool-availability-dsp -->
## If the SparkX AI MCP DSP tools are not in your tool list

The DSP tools come from the connected SparkX AI MCP connector (server key `sparkx-ai-mcp`; a host may
show them with a prefix, such as `mcp__sparkx-ai-mcp__get_dsp_perf`).

1. Look for **the tool this task needs** - `get_dsp_entity_metadata` for configuration,
   `get_dsp_perf` for performance, `get_dsp_operation_log` for change history. Each needs its own
   scope (table below), so a token can see some of the three and not the others. Check the one you
   are about to call rather than standing in for it with another: a task that only reads the change
   history is not blocked by anything about performance.
2. Not in your tool list: search the host's tool index for that name **once**. A prefixed name
   counts as found.
3. Still missing, or a call reports the tool as not found: **stop**. Do not retry with other
   spellings, and do not repeat the search.

Then work out which of these it is. **Read `get_user_authorized_context` first** - its
`authorizedAdvertiserIds` field and its `capabilities` list (the tools this connection can see,
filtered by the same rules as your tool list) settle most cases:

| What you saw | What it means | What to tell the user |
|---|---|---|
| **No `authorizedAdvertiserIds` field** | The DSP tools are switched off in this deployment. The field is written only when they are on | A deployment question, not a data question - say so rather than describing the account. Do not ask for re-authorization |
| The field is there but is an **empty array** | DSP is on, and no accessible advertiser came back for this user right now | Say exactly that, in those terms. **Do not ask for re-authorization** - more permission would not add an advertiser |
| The field is there, and `capabilities` **lacks the tool you need** - other DSP tools may be listed | DSP is on; this token lacks that tool's scope (table below) | Name that one scope, and do what the listed tools can do (see "When only some DSP tools are available") |
| `capabilities` **lists the tool**, but it is not in your tool list | The server would show it; your tool list is out of date - usually the scope was granted after this session started | Reload the connector or start a new session. Do not ask for re-authorization |
| `get_user_authorized_context` is not available either, and **no DSP tool** is in your tool list | Either DSP is switched off for this deployment, or this token has none of the DSP scopes. You cannot tell these apart from here | Name both possibilities and ask whoever manages the connector which one it is. Do not assert that DSP is unavailable for the account |
| The tool is there, and a call fails **403 naming the scope** - OAuth `insufficient_scope`, or a personal-access-token `access_denied` whose message names the scope this tool needs | The scope really is missing. The two codes mean the same thing here; PAT cannot use `insufficient_scope` because some clients auto-upscope on it | Grant that scope - re-authorize the OAuth connection, or re-issue the PAT with it - and start a new session |
| The tool is there, and a call fails **403 without naming that scope** | Something else was refused - this advertiser, this tenant, this capability. An unrecognised refusal is reported conservatively as `access_denied`, so the code alone does not make it a scope problem | Report what the message actually says. **Do not tell the user to re-authorize** on a 403 that never mentions the tool's scope |

Two things this table does **not** let you conclude:

- **A 403 is not by itself a missing scope.** Only the two refusals that name the tool's scope
  are. Treat every other 403 as what its message says.
- **An empty `authorizedAdvertiserIds` does not prove a scope was granted.** The server writes
  that field whenever the DSP tools are enabled in the deployment, without consulting the token's
  scopes - so an empty array is "nothing came back", not "you are permitted and have none". Never
  cite it as evidence that any DSP scope is in place.

An absent `authorizedAdvertiserIds` and an empty one are different answers to different questions.
Never report either as "the customer has no DSP advertisers" without checking which one you got.

**Each DSP tool sits behind its own scope**, separate from every Sponsored Ads scope and **not
requested at first authorization** - OAuth first asks for Sponsored Ads performance only and adds
other scopes when a tool needs them:

| Tool | Scope |
|---|---|
| `get_dsp_perf` | `amazon_dsp_performance_data:read` |
| `get_dsp_entity_metadata` | `amazon_dsp_ads_configuration:read` |
| `get_dsp_operation_log` | `amazon_dsp_ads_logs:read` |

A token may hold one or two of the three, and a token that reads Sponsored Ads fine may have no DSP
access at all. When a task is blocked, ask for the one scope it needs - never for all three.

Whichever it is, do not work around it: do not read connector configuration, do not write your own
HTTP or MCP client, and do not set `Authorization` headers yourself.

The Sponsored Ads tools being present says nothing about DSP, and the reverse is equally true: the
two are separate permissions over separate accounts.
<!-- /shared:tool-availability-dsp -->

## Not this skill? Go here

| The user asks | Go to |
|---|---|
| Sponsored Products / Brands / Display performance | `sparkx-query-ads-performance` |
| Sponsored Ads campaign, ad group or keyword settings | `sparkx-query-entity-metadata` |
| Who changed a Sponsored Ads campaign | `sparkx-query-operation-log` |
| Market search demand, ABA, brand peers | `sparkx-query-market-data` |
| Anything that writes | no DSP write tool exists - say so |

## DSP is not Sponsored Ads

They are two products over two account spaces, and the words collide:

| DSP | Sponsored Ads | Do not |
|---|---|---|
| **advertiser**, keyed by `advertiserId` | **profile / store**, keyed by `profileId` | use one id in the other product's tool |
| **order** | campaign | call a DSP order a campaign to the user without saying it is the DSP one |
| **line item** | ad group | assume line item settings look like ad group settings |

A customer may have one, the other, or both. **Having Sponsored Ads access says nothing about DSP
access**, and each DSP tool has its own scope (listed above). Never answer a DSP question from
Sponsored Ads data, or the reverse, and never present the two side by side as one total: their
attribution and their currencies are not the same thing.

## Start here: the advertiser

1. **`get_user_authorized_context` first.** It returns `authorizedAdvertiserIds` - **only when the
   DSP tools are switched on in this deployment**. The field being absent means DSP is off here,
   not that the customer has no advertisers. The field being present but **empty** means nothing
   came back for this user - it is not proof that any DSP scope was granted.
2. **Every DSP call takes exactly one advertiser**, with one exception: to *list* the advertisers,
   call `get_dsp_entity_metadata` with `entity: "advertiser"` and **no** `advertiserId` - that
   returns every authorized one, and it also accepts `advertiserIds` for a subset. Everywhere else
   `advertiserId` is required. To cover several advertisers, call once per advertiser and keep the
   results apart - **never merge rows from two advertisers into one total** unless the amounts are
   in one currency, as "Money and scale" below sets out per report (`audienceSegment` and
   `product`: never).
3. An `advertiserId` outside the authorized list rejects the whole call.
4. **Pass every id as a JSON string**, exactly as the tools return it: `advertiserId`, the Amazon
   ids in filters, and the local ids of `get_dsp_operation_log`. DSP ids run to 18 digits and lose
   their last digits as JSON numbers, so a number is rejected instead of silently matching the
   wrong object.

## The three tools

| Tool | Answers | Grain |
|---|---|---|
| `get_dsp_entity_metadata` | what is configured right now | one row per object, 10 entities |
| `get_dsp_perf` | what it did over a date range | one row per report object, **totals for the whole range** |
| `get_dsp_operation_log` | who changed what, and the AI's own decisions | one row per change |

Details: [`references/metadata.md`](references/metadata.md),
[`references/performance.md`](references/performance.md),
[`references/operation-log.md`](references/operation-log.md). Metric names and their scales are in
[`references/metrics.md`](references/metrics.md) - **read it before quoting any ratio or share.**

## The ID trap: Amazon id or local id, per report

This is the single most common way a DSP answer comes back empty or wrong. Each object carries
**two** ids and the report decides which one it wants:

| You want | Filter with |
|---|---|
| An order's **own** performance | `filters.campaignIds` - the **Amazon** `campaignId` |
| A line item's **own** performance | `filters.adGroupIds` - the **Amazon** `adGroupId` |
| **Product, audience, supply source, placement** performance under an order or line item | `filters.dbCampaignIds` / `filters.dbAdGroupIds` - the **local** `dbCampaignId` / `dbAdGroupId` (`supplySource` also takes the Amazon `adGroupIds`) |

So "which ASINs did this order sell" needs the **local** id, which a user never has. Two steps:

1. `get_dsp_entity_metadata`, `entity: "order"`, `filters.campaignIds` = the complete Amazon
   campaign ids the user gave, as strings - several in one call, at most 200. Keep `advertiserId`,
   `campaignId` **and** `dbCampaignId` from each row.
2. `get_dsp_perf`, `entity: "product"`, `filters.dbCampaignIds` = the `dbCampaignId` values from
   step 1.

Line items work the same way: `entity: "lineItem"` with `filters.adGroupIds` (complete Amazon ad
group ids, at most 200) returns each row's `dbAdGroupId`. An order or line item that has no Amazon
id never matches these keys. Do not put several ids into `inKeyword`: it takes one complete word,
never a list.

Carry ids in pairs: an object id always travels with the `advertiserId` it came from. If two
advertisers each have their own objects, **do not pool the ids into one filter list** - query each
advertiser with its own ids. Keep the string form exactly as returned; do not reformat.

## When only some DSP tools are available

The three tools are granted one by one, so a token may hold some and not others. Some tasks lean on
a second tool:

| The user wants | Needs | Why |
|---|---|---|
| An order's or line item's own performance, from its Amazon id | `get_dsp_perf` alone | it filters on Amazon ids |
| Supply sources under a line item, from the line item's Amazon `adGroupId` | `get_dsp_perf` alone | `supplySource` takes the Amazon `adGroupIds` directly |
| Products, audiences or placements under an order or line item, or supply sources under an order, when you have only Amazon ids | `get_dsp_entity_metadata` + `get_dsp_perf` | these reports filter on local ids (above), so the Amazon ids have to be looked up first |
| The change history of an order or line item, from its Amazon id | `get_dsp_operation_log` alone | `query.resourceSearchText` takes the complete Amazon id, with `resourceTypes` set to the object's type and `amazonResourceId` kept in `select`; after the last page keep only the rows whose `amazonResourceId` equals it. Its line items and creatives as well need the local-id filters, so `get_dsp_entity_metadata` too |
| Changes on a local-time day ("yesterday") when the advertiser's time zone is not known | `get_dsp_entity_metadata` + `get_dsp_operation_log` | the time zone comes from the advertiser's metadata |

- **What the task needs is already in hand** - the local ids, or a time zone the user named: use the
  tools you have and do not call the missing one.
- **`get_dsp_entity_metadata` is missing**: for change history from an Amazon id, search the log
  with `query.resourceSearchText` set to the complete id and keep the rows whose
  `amazonResourceId` equals it. For anything else that needs local ids, and for the advertiser's
  time zone, ask the user. Never guess either - never put an Amazon id where a local id goes, and
  never assume UTC or your own zone.
- **Do the part the available tools can answer**, and name the part that could not be done and the
  one scope that would unlock it (see the scope table above).
- **Ask only for the scope the blocked part needs** - never tell the user to grant all three.

## Apply the user's own rule yourself

When the user defines a group by their own rule (names containing certain words, a business
category), do not swap in a filter parameter that only looks equivalent - it can cover a different
set: `inventoryTypes` on `supplySource` does not return sources whose `inventoryType` is null. Pull
every page of candidates without that parameter and classify them yourself.

Where a parameter means exactly what the user asked (an id list, a spend floor as a metric
condition), let the server filter.

## Money and scale

- **Every row carries `currencyCode`. Never add amounts across different ones.** The `Usd` metric
  keys are the exception: they are always USD, whatever the row's `currencyCode`. For advertiser,
  aiGroup, order, line item and creative it is the advertiser's currency (null when the advertiser
  has none). `audienceSegment` and `product` rows are **labelled with the advertiser's currency even
  though their daily reports may be in another** - say so rather than converting. `supplySource`,
  `placement` and `deal` carry their own, and only those three accept `currency=usd`.
- **Three different scales for percentages**, by report. Getting this wrong misreports by 100x -
  the table is in [`references/metrics.md`](references/metrics.md). Never infer a scale from a
  field name.
- **Ranking or adding amounts across advertisers**, by report:
  - the five delivery levels: only the `Usd` metric keys (`spendUsd`, `pSalesUsd`,
    `totalSalesUsd`, ...), read as USD;
  - the three inventory reports: `currency=usd`;
  - `audienceSegment` and `product`: there is no USD form, and the row's `currencyCode` is the
    advertiser's label rather than the report's own currency - show each advertiser on its own. A
    matching `currencyCode` is not enough to add them.

  Never build a key by adding `Usd` yourself; see `references/metrics.md`.
- **Some metrics exist only at order level** (the advertiser, aiGroup and order reports): `reach`,
  the per-event off-Amazon CPAs, ten of the share metrics, the fee amounts (`amazonPlatformFee`,
  `amazonAudienceFee`, `agencyFee`, `thirdPartyFees`, `totalAiCost`), the off-Amazon event counts
  (`lead`, `signUp`, `checkout`, ...) and `combinedProductSales`. A line item or creative query
  rejects them, so a plan that needs them per line item has to change, not retry.
- **`totalAiCost` is not a fee** but what AI-managed delivery spent; show it on its own and never
  add it to the fees. **`combinedProductSales` already contains `totalSales`**: off-Amazon sales are
  the difference, never the sum.
- **`offAmazonCpa` adds up daily values.** Over more than one day it is not the period's CPA; divide
  `spend` by the event counts the question names instead.
- **Pixel conversion counts are not available at any level.** Say they cannot be read here; do not
  look for them at another grain. Both lists are in `references/metrics.md`.
- **`reach` is not a count of people.** It adds up each order's daily reach, with no
  de-duplication across days or orders. Never report it as "reached N people".
- **DSP has no organic business metrics**: no TACOS, Buy Box, sessions or glance views. Everything
  here is ad-attributed, on a **14-day** window - do not line it up against a 7-day Sponsored Ads
  figure as if they measured the same thing.

## Limits that differ from Sponsored Ads

| | DSP | Sponsored Ads |
|---|---|---|
| Metadata page size | **1-200**, default 100 | up to 500 |
| Performance page size | only **10, 25, 50, 100, 200**, default 25; `advertiser` rejects paging entirely | free integer |
| Metadata sorting | **not supported at all** - never send `orderBy` (an empty array counts) | supported per entity |
| Performance trend | **none** - each call is one date range; a 12-month trend is 12 calls | `timeGranularity` daily / hourly |
| Date window | start date within the last **24 months** (UTC) | 15 months |

`meta.status` is `success`, `empty` or **`incomplete`** - `incomplete` means some data could not be
retrieved, so the rows are not the whole answer and must not be reported as complete.

A `get_dsp_perf` or `get_dsp_entity_metadata` call that runs past its time limit fails with
`errorType: "timeout"`. Retry once with fewer advertisers or ids, or narrower filters; if that also
times out, report the query as failed - not as empty.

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

## Reference files

| File | Read it when |
|---|---|
| [`references/metadata.md`](references/metadata.md) | Reading configuration: entities, filter keys, fields, paging, counting |
| [`references/performance.md`](references/performance.md) | Reading performance: report entities, dimensions, comparison periods, sorting |
| [`references/metrics.md`](references/metrics.md) | **Before quoting any metric** - catalogs per report and the three scales |
| [`references/operation-log.md`](references/operation-log.md) | Change history, the AI's decisions, and the millisecond time window |
