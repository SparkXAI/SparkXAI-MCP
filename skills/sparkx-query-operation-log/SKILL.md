---
name: sparkx-query-operation-log
description: >-
  Query SparkX AI platform operation logs: user and AI action history on ad entities.
  For tracking change history, auditing operations, troubleshooting issues.
  Sponsored Ads (SP / SB / SD) only - for Amazon DSP use sparkx-query-dsp.
  Keywords: operation log, change history, who changed what, bid adjustment records,
  budget adjustment, AI auto-adjustment, pause/enable records, operation audit,
  modification timeline, ad adjustment log
metadata:
  version: 1.4.1
---

# Query Operation Log Skill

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

This skill maps to MCP tool: **`get_operation_log`**. Required scope: `amazon_sa_ads_logs:read`.

Profile, tenant, and user scope are resolved from the authenticated bearer token. `profileIds` is **required** — always call `get_user_authorized_context` first to obtain authorized profile IDs, then pass one or more into `profileIds`. **Every requested ID must be authorized: one unauthorized value fails the entire call** with `invalid_params` / `Requested profileIds contain unauthorized values` — nothing is silently dropped (see Platform-Wide Rules below). If the user didn't specify a store, pass **all** authorized `profileIds`. Never pass `tenantId` or `userId`; the server derives them from the token.

**⚠️ On this tool, how many `profileIds` you pass also changes the timezone of the timestamps you get back.** Read "createdDate Timezone" below before you report any time to the user.

**`userContext` (required)**: Must pass a non-empty string on every call. Preserve the user's original query as much as possible, plus the agent's reason for calling this tool. Summarize if too long, max 100 characters.

## Platform-Wide Rules

**Before using this tool, read the index [`references/platform-notes.md`](references/platform-notes.md)** and open the topic file you need — together they cover auth flow, permission scopes, error handling, pagination/date-limit tables, currency rules, the tool-selection decision tree, and implicit inference rules shared across all 3 read tools. That file ships inside this same skill folder, so it travels with this skill regardless of how it's packaged/installed. This SKILL.md only covers what's specific to `get_operation_log`.

## ⚠️ Two Pagination Modes (decided by `entities`)

`get_operation_log` behaves in one of two modes depending on `entities`. This is the most important thing to get right.

**Mode A — Real pagination** (when `entities` is explicitly set to **exactly one non-`aiGroup` entity**, e.g. `["campaign"]`):
- Supports `page` (1-based, default 1) + `pageSize` (default 100, max 1,000). Response includes `page`, `pageSize`, `hasNextPage`.

⚠️ **One entity is necessary but not sufficient.** Pagination also needs the query to resolve
to **one** downstream branch. The server groups operation types into five resource groups
(profile / portfolio / campaign / adGroup / target); if your `entities` + `operationType` +
`actionType` combination still spans more than one of them, `page` is **silently ignored** and
each branch returns its own first batch instead. The same applies when the entity name maps to
no known operation types at all.

**So do not predict the mode — read it off the response.** `page` / `pageSize` / `hasNextPage`
present means you are paginating; `limit` / `truncated` means you are not. If you sent `page: 2`
and got `limit` / `truncated` back, **you did not get page 2 — you got the first batch again**.
Never merge such results as if they were consecutive pages.
- **To get the complete history, loop `page` (incrementing each call) while `hasNextPage=true`.** This is the preferred way to retrieve a complete change history for one entity type — no date-splitting needed. (`hasNextPage` is the real-pagination equivalent of `truncated`.)

**Mode B — limit-only** (when `entities` is empty/omitted, has **multiple** entities, is **only `aiGroup`**, or is a **single entity that does not resolve to exactly one downstream branch** — either it maps to no known operation types at all, or its types span more than one resource group):
- `page` is ignored. A single call returns at most `pageSize` rows (default 100, max 1,000; **`aiGroup`-only max 10,000**), sorted on the raw timestamp string (newest-first only when every row shares one clock — see Shared Rules). Response includes `limit` and `truncated`.
⚠️ **The cap is small relative to how fast the log grows.** In an account where AI is
active, machine rows alone can run into the hundreds per hour (measured: ~530/h in one
store), so **a full day of AI activity does not fit in one call and often not in a day's worth
of sub-windows either**. Before promising a customer "every change in the last N days", check
the volume first with a narrow probe window and say plainly what period can actually be
enumerated. For an AI-activity question, prefer narrowing by `resourceIds` (`aiGroup` is the one
filter that reliably narrows) over trying to page the whole account.

⚠️ **Today's count is still moving; finished days are settled.** New rows show up within minutes
of the change. Re-querying a saved pull six weeks later returned the same rows for every finished
day, Amazon-side Out of Budget events included (measured 2026-11-27). So a count for the current
day is a count **as of when you ran it** — say so when the number is the answer ("47 changes as
of 10:20 today"); a finished day needs no such caveat. If a finished day seems to grow, check the
day boundary first: it follows the timestamp timezone rules below, and a window cut on another
clock (for example the user's own timezone) shifts rows between days.

When paging, rows that share the same second can straddle a page boundary and one can be
dropped. If an exact count matters, narrow the window until it fits in one page, or compare
`totalSize` with the rows you collected.

- `truncated=true` means more matched than could be returned. **You cannot page.** Handle it in this order:
  1. **Prefer steering the user to a single entity.** If they really only care about one kind of change ("just budget changes", "just campaign pause/enable"), guide them to narrow `entities` to a single non-`aiGroup` entity → this switches to Mode A, where you can page through the complete set. Only do this when it matches the user's actual intent; if they genuinely want the full cross-entity history, don't silently narrow — say the result is a partial view.
  2. **Split the date range** into non-overlapping sub-windows and recurse (see "Getting a Complete Count" below).
  3. **Exclude label noise first.** When most rows are `Campaign Label Changed` / `AdGroup Label Changed` and the user did not ask about labels, exclude them with `operationType` NOT_IN - this does not change the question. It does skip managed-group logs, so fetch those in a separate `aiGroup` call (see "Excluding noise and getting a pageable query" below).
  4. **Add other filters** (`resourceIds`/`actionType`/`operationType` IN/`changeBy`) as a last resort — this changes *what* you're searching for, so flag the result as partial when you do. Any `actionType` / `operationType` filter also skips managed-group logs.
  5. `aiGroup` is inherently limit-only (but its 10,000 cap is usually enough for a window).

**The response proposes steps 1 and 3 for you.** When the result is incomplete, `meta.actions`
carries ready-to-submit variants of your own call — `arguments` complete, nothing to assemble:

| `rel` | When it appears | What it is |
|---|---|---|
| `split` | limit-only **and** `truncated`, with **two or more** entities resolved — the server fills in the defaults, so an omitted `entities` can still produce these | one action per non-`aiGroup` entity, each `entities: ["<one>"]` with `page` dropped. Step 1, already built |
| `split` to `entities: ["aiGroup"]` | `aiGroup` is among the entities **and** at least one ad entity is too, the aiGroup source filter is available, and either the call was truncated or an `actionType` / `operationType` filter pushed aiGroup out | the separate managed-group call. It drops `page`, `actionType`, `operationType` and `changeField`, and keeps `pageSize`, `campaignTypes`, `targetTypes`, `placementTypes` |
| `narrow` | the result is incomplete (`truncated` **or** `hasNextPage`) and one `operationType` is **≥ 80%** of the returned ad-log rows, counted over **at least 20** of them | your call with that type excluded. Step 3 — but for whatever actually dominates, not only label noise |

Three things to keep straight:

- **A single-entity `split` is not promised to be pageable.** `portfolio` and `target` operations
  sit in two log branches, and so does `adGroup` without an `operationType` filter; the action's own
  `reason` says so. If that call still comes back limit-only, narrow `operationType` as well.
- **`narrow` respects the operator you sent.** No filter → it builds `NOT_IN [type]`; an existing
  `NOT_IN` → it appends; an existing `IN` containing that type → it removes it. Any other operator,
  or a removal that would empty the list, produces **no action at all** — so the absence of `narrow`
  is not evidence that nothing dominates.
- **`narrow` is still an ad-log filter**, so following it skips managed-group logs. Its `reason` says
  so and points at the `aiGroup` split when one was generated.

An action is a suggestion, not a verdict: `split` and `narrow` both change what a single call
covers, so when you follow one, say which part of the history you actually retrieved.

## Excluding noise and getting a pageable query

`actionType` and `operationType` accept `NOT_IN` as well as `IN`:

    "operationType": {"operator": "NOT_IN", "values": ["Campaign Label Changed"]}

`NOT_IN` means "every operation type except these", intersected with your `entities`. The
values are the same closed enum as `IN` (an unknown value is rejected and the error lists the
valid ones), and matching is case-insensitive. `changeBy` does not accept `NOT_IN`.

**Label changes can bury everything else.** `Campaign Label Changed` / `AdGroup Label Changed`
rows can fill a 1,000-row call on their own. Excluding them does not narrow the user's question
unless the user asked about labels, so exclude them by default for budget, bid, status and
"what changed" questions, and say that label changes were left out.

**Which single entity pages.** One entity in `entities` is necessary but not sufficient: the
operation types left after your filters must all sit in one downstream branch.

| `entities` | Pages by default? | Make it pageable |
|---|---|---|
| `campaign`, `placement`, `profile`, `productAd` | yes | - |
| `adGroup` | no - `AdGroup Added` is also logged on the campaign branch | `operationType` NOT_IN `["AdGroup Added"]`; fetch `AdGroup Added` in a separate IN call |
| `target` | no - `AudienceId Changed` and `AudienceBidPercentage Changed` are campaign-branch | `operationType` NOT_IN those two; fetch the two in a separate IN call |
| `portfolio` | no - `Portfolio Changed` (campaign membership) is campaign-branch | `operationType` NOT_IN `["Portfolio Changed"]`, plus a separate IN `["Portfolio Changed"]` call |
| `aiGroup`, several entities, or omitted | never | limit-only; split dates (see "Getting a Complete Count") |

An IN list that stays inside one branch also pages - for example `entities: ["campaign"]` with
`operationType` IN `["DailyBudget Increased", "DailyBudget Decreased"]`. Always confirm from the
response: `page` / `hasNextPage` means paging, `limit` / `truncated` means it does not.

**Any `actionType` / `operationType` filter drops managed-group logs** (`meta.hint`: "Filtering
by operationType applies to ad logs only. aiGroup logs were skipped."). So a complete "what
changed" pull is two kinds of query, never one:

1. Ad logs: one call per entity you need, each pageable per the table, with label noise
   excluded; loop `page` while `hasNextPage=true` (`pageSize` up to 1,000).
2. Managed-group logs: `entities: ["aiGroup"]` with **no** `actionType` / `operationType`
   (`pageSize` up to 10,000, limit-only); filter the returned rows yourself. If
   `truncated=true`, split the date range (see "Getting a Complete Count").

AI's own bid and budget edits on campaigns are ad logs (`changeBy` IN `["ai"]`); the `aiGroup`
query returns managed-group changes.

```json
{"profileIds": ["4404871489220462"], "dateStart": "2026-12-01", "dateEnd": "2026-12-03",
 "entities": ["campaign"],
 "operationType": {"operator": "NOT_IN", "values": ["Campaign Label Changed"]},
 "pageSize": 1000, "page": 1, "userContext": "Campaign changes except label noise"}
```

## When to Use

Use this tool when the user needs any of the following:
- Query ad operation history
- Find out who made what changes (manual vs AI)
- Track AI auto-adjustment records (bid, budget, etc)
- View bid/budget adjustment history
- Audit a specific campaign's change timeline
- Troubleshoot ad status changes (pause, enable, archive)
- Count how many changes of a given type happened, grouped by operator or entity (do this by pulling rows and aggregating client-side — the tool itself has no server-side `groupBy`)

See the Tool Selection Decision Tree above if the user's ask might belong to `get_ads_perf` or `get_entity_metadata` instead.

## Explaining a Historical Automated Change

For questions such as "why did AI change this bid?" or "which mechanism changed this budget?",
separate historical evidence from current configuration:

1. Resolve the named entity first with `get_entity_metadata` and preserve the correct internal
   and Amazon ids. `resourceIds` for campaign/ad group use Amazon ids; `aiGroup` uses its internal id.
2. Query the narrowest single entity and date window that contains the event. Fully paginate Mode A;
   for Mode B, split non-overlapping windows until `truncated=false` or disclose the lower bound.
3. Report the log facts exactly: timestamp with its real timezone, previous/new value,
   `changedBy`, `operationSource`, `operationType`, and `aiGroupScheduleId` when present.
4. If the row belongs to an AI-managed campaign, read the campaign's **current** controller inventory
   using `sparkx-query-entity-metadata` (campaign, `aiGroup`, `aiGroup_schedule`, and campaign
   `automationRule`). This answers what can still act now, not what was necessarily configured at
   the historical timestamp.
5. Use three evidence levels in the answer:
   - **Confirmed historical fact**: fields present on the matching log row;
   - **Current configuration context**: mechanisms and configured limits effective now;
   - **Not available from MCP**: the model inputs/reasoning used for that historical AI decision,
     a historical point-in-time config snapshot, an exact hidden trigger threshold, or a guaranteed
     next execution time unless a returned rule/schedule explicitly supplies it.

An `aiGroupScheduleId` links an operation to a schedule. A null value does not prove there was no
scheduled influence unless the operation contract for that row guarantees the field. Likewise,
`changedBy=AI` identifies the actor class, not the model's causal explanation. Never use today's
bid range or rule configuration as proof of the ceiling or trigger that applied on the event date.

## DSL Parameter Format

```json
{
  "userContext": "User's original query + agent's reason for calling",
  "dateStart": "YYYY-MM-DD",
  "dateEnd": "YYYY-MM-DD",
  "profileIds": ["1234567890123456"],
  "entities": ["entity_type_list"],
  "resourceIds": [{"idEntity": "campaign", "ids": ["123456"]}],
  "changeBy": {"operator": "IN", "values": ["ai", "automation"]},
  "actionType": {"operator": "IN", "values": ["Bid Increased"]},
  "operationType": {"operator": "IN", "values": ["Campaign Paused"]},
  "campaignTypes": ["campaign_type_list"],
  "targetTypes": ["target_type_list"],
  "placementTypes": ["placement_type_list"],
  "page": 1,
  "pageSize": 100
}
```

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| profileIds | array[string] | **Yes** | — | Profile IDs from `get_user_authorized_context` -> `profiles[].profileId`, **as decimal strings** (`"4404871489220462"`); IDs above 2^53 are rounded by some clients when sent as JSON numbers. JSON numbers are rejected. **All must be authorized** — one unauthorized value fails the whole call; there is no silent intersection |
| dateStart | string | **Yes** | — | Start date `YYYY-MM-DD`. Max span vs `dateEnd` is 90 inclusive calendar days (see `references/platform-notes/dates-and-timezones.md` for the precise off-by-one-safe definition); cannot be more than 15 months before today |
| dateEnd | string | **Yes** | — | End date `YYYY-MM-DD` |
| userContext | string | **Yes** | — | User's original query + reason, max 100 chars |
| entities | array[string] | No | all eight entity types | Entity type filter. Unknown values (incl. `keyword`, `audience`, `productLine`) are rejected with `invalid_params`, and the error lists the valid values. See [field-reference.md](references/field-reference.md) -> entities |
| resourceIds | array[object] | No | — | Resource ID filter (see below) |
| changeBy | object | No | — | Operator filter (see below) |
| changeField | string | No | — | **Exact** raw `changeField` value, e.g. `servingStatus` or `dailyBudget` — the same string the response rows carry, so read one off a row and feed it back. Exact match, not a prefix or pattern. **Requires explicit `entities` that exclude `aiGroup`**; a blank string is rejected. Narrower than `operationType`: it targets the field that changed rather than the kind of change |
| operationSources | array[string] | No | — | Channel filter: `PAGE` / `MCP` / `FEISHU`, case-insensitive. Omit it or pass `[]` for no filter. **Read "`operationSources` - the channel filter" below before using it**: it behaves very differently on ad logs and managed-group logs, and two of the three values currently return nothing |
| actionType | object | No | — | Action type filter — coarse-grained (see below). `operator` is `IN` or `NOT_IN`; values are case-insensitive. Any value skips managed-group logs. **Filter only - rows carry no `actionType`**; count and group on their `operationType`. ⚠️ **Only use values from the [actionType enum table](references/field-reference.md#actiontype)** — do not invent or guess values |
| operationType | object | No | — | Operation type filter — fine-grained (see below). `operator` is `IN` or `NOT_IN`, e.g. `{"operator": "NOT_IN", "values": ["Campaign Label Changed"]}`; values are case-insensitive. Any value skips managed-group logs. ⚠️ **Only use values from the [complete operationType table](references/field-reference.md#complete-operationtype-values-by-entity)** — do not invent or guess values |

> **Recommended strategy**: when unsure which exact `operationType` values to use, first query with `actionType` (coarse-grained) to explore results and identify the specific `operationType` values appearing in the returned rows, then follow up with `operationType` (fine-grained) for precise filtering.
| campaignTypes | array[string] | No | — | Campaign type filter |
| targetTypes | array[string] | No | — | Targeting type filter (see below) |
| placementTypes | array[string] | No | — | Placement type filter (see below) |
| page | int | No | 1 | Page number (1-based). **Only effective when `entities` is exactly one non-`aiGroup` entity** (Mode A); ignored for multi-entity or `aiGroup`-only queries (Mode B) |
| pageSize | int | No | 100 | Max rows per page (Mode A) / per call (Mode B). Non-`aiGroup` max **1,000**; **`aiGroup`-only max 10,000**. Results are sorted on the raw timestamp string, which is newest-first only within one clock |

## `operationSources` - the channel filter

`operationSources` takes `PAGE`, `MCP` and `FEISHU` (case-insensitive; an unknown value is
rejected and the error lists the three). It looks like one filter over one field. It is not:
ad logs and managed-group logs store the channel in completely different ways, and the filter
is pushed down differently for each.

**Managed-group (`aiGroup`) logs are currently skipped whenever you pass this filter.** The
server-side push-down for them is behind a switch that is **off**, so if `aiGroup` is in scope
and `operationSources` is non-empty, that half of the query is not run at all and `meta.hint`
says so: `operationSources filtering is not yet available for aiGroup logs, so aiGroup logs
were not queried` (with `; rows contain ad logs only` appended when ad logs were in scope too).
**Read the hint before reporting.** Rows coming back without a managed-group row in them is
not evidence no managed-group change happened - the query never looked.

### `aiGroup` refuses several other filters, and what happens depends on `entities`

Managed-group logs cannot be narrowed by `actionType`, by `operationType`, by `resourceIds`
that mix more than one `idEntity`, or by a `portfolio` / `productLine` `resourceIds` entry. One
`idEntity` with several IDs of that type is fine - it is the **mixing** that is refused, because
the managed-group side unions resource dimensions instead of intersecting them.

| Your `entities` | What happens |
|---|---|
| **only `aiGroup`** | the call **fails**: `aiGroup does not support filtering by <list>. Omit these filters to query aiGroup, or select ad entities.` |
| **mixed, or omitted** | the managed-group half is skipped and `meta.hint` says `Filtering by <list> applies to ad logs only. aiGroup logs were skipped.` |

Same trap as `operationSources` above: in the mixed case you get rows, they are ad logs only, and
nothing in them says a managed-group change did not happen. Read the hint.

### `placementTypes` can narrow `entities` for you

Leaving `entities` out normally means "all of them" - **except** when `placementTypes` is set and
`changeField` is not. Then the scope collapses to `["placement"]`, or to
`["placement", "target"]` when `targetTypes` is also set. So an omitted `entities` plus a
placement filter is not a whole-account query with a filter on top; it is a placement query.
Set `entities` explicitly whenever you mean something wider.

**`FEISHU` returns nothing at all today.** Ad logs have no Feishu channel, and the only rows
that could carry it are the managed-group rows that get skipped. `operationSources: ["FEISHU"]`
therefore produces an empty result that means "not queried", not "no Feishu changes". Do not
report it as an answer.

**`PAGE` is an approximation.** Ad logs have no channel column; `PAGE` is pushed down as
`sourceType = platform`, which covers the web console but also API and some AI-initiated
changes. Narrow it with `changeBy` when the distinction matters, and describe the result as
"platform-originated" rather than "done in the console".

**`MCP` is exact on ad logs.** Changes written through this server are rewritten to the `MCP`
source downstream, so the filter matches them precisely, and they are the only ad rows whose
`operationSource` comes back non-null.

**You cannot reproduce `PAGE` by filtering the returned rows.** An MCP ad row reports
`sourceType: platform` as well - the MCP channel shows up in `operationSource`, not in
`sourceType`. Filtering returned rows on `sourceType == "platform"` therefore sweeps MCP
changes back in. Push the filter down, or split on `operationSource`.

| You want | Pass | What actually comes back |
|---|---|---|
| Only MCP changes to ads | `["MCP"]` | Exact. Managed-group rows skipped - say so |
| Console / platform changes to ads | `["PAGE"]` | Platform-originated, may include API and AI. Managed-group rows skipped |
| Feishu changes | - | Not available. `["FEISHU"]` returns zero rows regardless |
| Everything, including managed groups | omit the parameter | Full result; split by `operationSource` client-side |

Combined with a concrete `changeBy`, both filters apply (intersection). If the combination
leaves no possible source, no ad logs come back - an empty result there is the filter, not the
data.

## Parameter Details, ChangeLogVO Field Reference

**See [`references/field-reference.md`](references/field-reference.md)** for the complete parameter enum reference (entities, resourceIds, campaignTypes, changeBy, actionType, operationType, targetTypes, placementTypes) and the ChangeLogVO response field table.

## Response Structure

`data.rowCount` is **this response's** row count. `data.totalSize`, when present, is the total
matching rows before pagination - see "Getting a Complete Count". It is **absent**, not `0`,
when it cannot be determined. The `meta` block carries either `page` / `pageSize` /
`hasNextPage` (paginated) or `limit` / `truncated` (limit-only), never both - that pair is how
you tell which mode you actually got. The example below is the **paginated** shape; a
limit-only response carries `limit` / `truncated` instead and has **no** `totalSize`.

```json
{
  "isError": false,
  "toolName": "get_operation_log",
  "data": {
    "rows": [
      {
        "entity": "campaign",
        "entityName": "Brand-SP-Auto-US",
        "amazonEntityId": "298539385213868",
        "entityId": 298539385213868,
        "operationType": "DailyBudget Increased",
        "profileId": "4404871489220462",
        "aiGroupName": "Growth-Group-1",
        "amazonCampaignId": "298539385213868",
        "campaignName": "Brand-SP-Auto-US",
        "campaignType": "sponsoredProducts",
        "amazonAdGroupId": null,
        "adGroupName": null,
        "changeField": "dailyBudget",
        "previousValue": "50.0",
        "newValue": "65.0",
        "countryCode": "US",
        "currencyCode": "USD",
        "createdDate": "2024-06-15 14:30:00",
        "changedBy": "AI"
      }
    ],
    "rowCount": 1,
    "totalSize": 37
  },
  "meta": {
    "page": 1,
    "pageSize": 100,
    "hasNextPage": false,
    "effectiveProfileIds": ["4404871489220462"],
    "hint": "Limit conclusions to this query's scope. Missing fields are not zero, and empty results do not prove that no matching business data exists. Do not present partial or paginated results as complete. Distinguish returned facts from analytical inferences; state limitations or query further when evidence is insufficient."
  },
  "requestId": "a1b2c3d4e5f6"
}
```

**Everything is nested.** `rows` and `rowCount` live under **`data`**; pagination, currency and
hints live under **`meta`**. Only `isError`, `toolName` and `requestId` are top level. Reading
`response.rows` returns nothing - it is `response.data.rows`. `meta` keys are **omitted when
they do not apply** (not set to null). A successful read always has `meta.hint`: any
query-specific warning comes first, followed by the shared interpretation boundary.

The pagination fields differ by mode, and they all live under **`meta`**: **Mode A (real pagination)** gives `meta.page`, `meta.pageSize`, `meta.hasNextPage`; **Mode B (limit-only)** gives `meta.limit`, `meta.truncated` (as shown above). Rows are always `data.rows` and `data.rowCount`.

## ⚠️ `createdDate` Timezone (depends on entity + profileIds count)

**`createdDate` is not always UTC. Its timezone depends on which entity the row belongs to and on how many `profileIds` you passed.** Confirmed by testing (2026-08):

| Entity | profileIds count | `createdDate` timezone | Example |
|---|---|---|---|
| `aiGroup` (SP/SB) | one or many | **UTC** | `2026-08-24 05:58:50` |
| `aiGroup` (SD) | one or many | **downstream DB timezone — undocumented** | `2026-08-24 05:58:50` |
| `campaign` / `adGroup` / `target` / `placement` | **one** | **Store-local** | `2026-08-24 00:01:06` (LA time) |
| `campaign` / `adGroup` / `target` / `placement` | **many** | **UTC** | `2026-08-24 07:01:06` (UTC) |

Verified on one pause record for a US profile (`America/Los_Angeles`, UTC-7 in August):
- `profileIds: ["4404871489220462"]` → `"2026-08-24 00:01:06"`
- `profileIds: ["4404871489220462", "2618208845223116"]` → `"2026-08-24 07:01:06"`

Same event, 7 hours apart — exactly the LA daylight-saving offset.

### What you must do about it

1. **Always label the timezone when you show a timestamp.** "2026-08-24 07:01 UTC" or "2026-08-24 00:01 store time". An unlabeled timestamp from this tool is ambiguous by construction, and the ambiguity is a whole business day near midnight.
2. **Never merge or compare a single-profile result with a multi-profile result.** They're on different clocks. If you already pulled one store and then widen the scope, **re-pull** — don't stitch.
3. **Watch for mixed clocks inside one response.** `entities: ["campaign", "aiGroup"]` on a single profile returns store-local campaign rows *and* UTC SP/SB aiGroup rows in the same list — and SD aiGroup rows in the downstream DB's own timezone, which is documented nowhere. Rows are sorted on the raw timestamp string, so a mixed-clock result is **not reliably chronological** — don't present it as an ordered timeline, and don't compute "X happened before Y" across entity types.
4. **Pick the mode deliberately:**
   - The user wants times they can match against their Amazon console → query **one profile at a time**, restrict `entities` to ad entities (`campaign`/`adGroup`/`target`/`placement`), and label the output store-local.
   - The user wants a comparable cross-store timeline → query **multiple profiles**, which puts **ad-entity rows** in UTC, or convert client-side using each row's `countryCode`, and label the output UTC. **Querying more profiles does not normalise managed-group rows**: SP/SB `aiGroup` rows are already UTC regardless, and SD `aiGroup` rows stay in the downstream DB's timezone and are still unplaceable. If the timeline must include SD managed-group history, say those rows could not be put on the same clock.
5. **Don't equate `createdDate` with the `dateStart`/`dateEnd` boundary.** Which zone the request-level filter uses is not documented, so a row can sit near the edge of your requested window in one clock and outside it in another. For boundary-sensitive questions ("what changed yesterday" on a non-UTC store), say results at the edges are approximate.
6. **Don't derive "AI acts at night" style conclusions from raw timestamps** without first pinning down which clock you're in — an hour-of-day pattern computed on UTC rows for a US store is shifted by 7-8 hours.

The MCP layer does no conversion; this is how the log data itself is returned.

| Field | Type | Description |
|---|---|---|
| `isError` | boolean | Top level. Whether the call errored — check this before reading `rows` |
| `toolName` | string | Top level |
| `data.rows` | array[ChangeLogVO] | Log entries, sorted on the **raw timestamp string**. With one clock that is newest-first; across mixed clocks it is **not** a reliable chronology — see `references/platform-notes/dates-and-timezones.md` |
| `data.rowCount` | int | Number of rows returned on this page/call |
| `meta.page` / `meta.pageSize` | int | **Mode A only.** Current page and page size |
| `meta.hasNextPage` | boolean | **Mode A only.** `true` → fetch `page+1` to continue; loop until `false` for the complete set. (Semantically equivalent to Mode B's `truncated`) |
| `meta.limit` | int | **Mode B only.** The `pageSize` cap actually applied |
| `meta.truncated` | boolean | **Mode B only. `true` means more matched than `limit` could return.** You cannot page — steer the user to a single entity (→ Mode A), else split the date range into non-overlapping sub-windows, else add filters as a last resort (flagging the result as partial) |
| `meta.hint` | string | Always present on success. Truncation guidance, when applicable, precedes the shared interpretation boundary |
| `meta.effectiveProfileIds` | array[string] | Profile IDs the query ran against — an echo of your request (unauthorized IDs fail the call outright) |
| `requestId` | string | **Top level.** Trace ID — quote it when reporting a failure to the user. May be absent locally |
| `meta.currency` | string | Optional roll-up of the rows' currencies: a single code if all rows agree, the literal **`"mixed"`** if they don't, absent if no row carries one. **`"mixed"` is not a currency** — fall back to each row's `currencyCode`, and never sum or format amounts across a mixed result |

On error, the response instead follows the shared error envelope described in Platform-Wide Rules above (all errors use a single top-level `errorType`, tool and pipeline alike, e.g. `rate_limited`).

## Getting a Complete Count (handling large result sets rigorously)

There is no server-side `groupBy` for this tool — to answer "how many budget changes did each operator make" or "count of placement adjustments per campaign" **completely and correctly**, first pull the complete row set, then aggregate client-side. How you get the complete set depends on the mode:

**First, look for `data.totalSize`.** When the query qualifies for Mode A, the response may
carry `totalSize`: the **total matching log rows before pagination**. Three rules:

- **It counts rows, not entities.** It is not a distinct-campaign count - do not report it as
  "N campaigns were changed".
- **Omitted means unavailable, not zero.** It appears only when a single non-`aiGroup` entity
  resolves to one downstream query *and* the count can be determined; otherwise the key is
  simply absent. Treat absence as "unknown" and fall back to the loops below.
- **`totalSize: 0` is a real zero**, but only reliably so on the first page - the downstream
  omits zero counts, so the server can only conclude "0" when page 1 came back empty and
  successful.

When `totalSize` is present you can answer "how many" without paging at all. When it is absent
but `hasNextPage` is `true`, that means **another page may exist** - not that it does. **The
next page can come back empty**, which is a normal stop condition, not an error.

**If you can scope to a single non-`aiGroup` entity (Mode A) — preferred:** loop `page` (incrementing each call) while `hasNextPage=true`, collecting rows; raise `pageSize` toward the max (1,000) to cut round trips. Once `hasNextPage=false` you have the complete set — aggregate and you're done. No date-splitting needed.

**Otherwise (Mode B: multi-entity or `aiGroup`-only) — use date-splitting:**
1. Issue the query with your filters and check `truncated`.
2. **If `truncated=false`**: the rows are complete for that window — aggregate client-side and you're done.
3. **If `truncated=true`**: split the date range into two **non-overlapping** sub-windows (bisect at the midpoint, second half starting the day after the first half ends — never share a date), and recursively repeat on each half.
4. Only sum/merge counts across **non-overlapping** sub-windows — overlapping ranges double-count.
5. **If a single day still returns `truncated=true`** on its own (more than the cap — 1,000, or 10,000 for `aiGroup`-only — in one day for your filters), this tool **cannot guarantee a complete count** for that day. Don't report a partial number as exact — tell the user it's a lower bound (e.g. "at least 1,000 changes on 2024-06-15; can't return an exact count for a single day this active") and suggest scoping to a single entity (Mode A) or narrowing by `resourceIds`/`operationType`.

## Examples

**Query last 7 days of AI auto-adjustment records:**
```json
{
  "profileIds": ["4404871489220462"],
  "dateStart": "2026-07-13",
  "dateEnd": "2026-07-19",
  "changeBy": {"operator": "IN", "values": ["ai"]},
  "pageSize": 100,
  "userContext": "Last 7 days of AI auto-adjustments"
}
```

**All operations on a specific campaign (resolve name to ID first via get_entity_metadata, then):**
```json
{
  "profileIds": ["4404871489220462"],
  "dateStart": "2026-06-01",
  "dateEnd": "2026-06-30",
  "resourceIds": [{"idEntity": "campaign", "ids": ["298539385213868"]}],
  "pageSize": 1000,
  "userContext": "Full change history for this campaign"
}
```

**Budget increases made by people (not AI/automation):**
```json
{
  "profileIds": ["4404871489220462"],
  "dateStart": "2026-06-01",
  "dateEnd": "2026-06-30",
  "entities": ["campaign"],
  "actionType": {"operator": "IN", "values": ["Budget Increased"]},
  "pageSize": 1000,
  "userContext": "Budget increases made by people this month"
}
```
No `changeBy` filter: `manual` is **rejected by the server**, and it never covered changes
recorded under a user's email anyway (see [`field-reference.md`](references/field-reference.md) ->
changeBy). Keep rows whose `changedBy`
is an email or `Manual` (`Amazon Console` is a source, not a person), and whose `changeField` is `dailyBudget` - in AI
managed groups, AI's hourly `currentBudget` rows also land under `Budget Increased`.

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

- **`operationType` and `actionType` are closed enums** — you MUST only use values listed in [`references/field-reference.md`](references/field-reference.md). Never invent, guess, or interpolate values. If unsure whether a value exists, consult the reference table before sending the request. Values are English display strings (e.g. `"DailyBudget Increased"`, `"Campaign Paused"`) — spell them as listed; matching is case-insensitive
- `dateStart`/`dateEnd` request params use `YYYY-MM-DD`; `createdDate` in returned rows is a full timestamp — **but its timezone varies** (SP/SB `aiGroup` = UTC, SD `aiGroup` = the downstream DB's timezone and therefore unknown; ad entities = store-local for one `profileId`, UTC for several). Always label the zone, never merge single- and multi-profile results, and treat a mixed-entity result as not reliably chronological. See "createdDate Timezone" above
- `dateEnd` must be equal to or later than `dateStart`
- Max date span is 90 days, max lookback is 15 months — these are hard limits, not auto-truncation. Split longer windows into multiple calls
- **Pagination has two modes (decided by `entities`)**: a single non-`aiGroup` entity whose operation types stay in one downstream branch → real pagination (`page` + `pageSize`, loop until `hasNextPage=false`; `adGroup`, `target` and `portfolio` need an `operationType` NOT_IN first - see "Excluding noise and getting a pageable query"); multi-entity or `aiGroup`-only → limit-only (`pageSize` caps the call, max 1,000 / `aiGroup` 10,000, check `truncated`). For a complete count in limit-only mode, prefer steering to a single entity, otherwise use the non-overlapping date-split procedure above
- When `entities` is not specified, the server queries all eight entity types - `portfolio`, `campaign`, `profile`, `aiGroup`, `productAd`, `adGroup`, `target`, `placement`
- `profileIds` is **required**. Always call `get_user_authorized_context` first. If the user doesn't name a store, pass all authorized `profileIds` — but note this also switches ad-entity timestamps to UTC (see above)
- **Every requested `profileId` must be authorized** — one bad value fails the whole call (`Requested profileIds contain unauthorized values`); nothing is silently dropped
- An out-of-range `pageSize` (≤0, or over the max: 1,000, or 10,000 for `aiGroup`-only) or a `page` ≤ 0 is an **error** (`invalid_params`), not clamped — the same as `get_ads_perf`/`get_entity_metadata`; floor any computed value at 1
- `changeBy`, `actionType`, and `operationType` must be passed as objects with explicit `operator`/`values` (not bare arrays). **Incomplete filters are rejected with `invalid_params`** (no longer silently ignored): a missing `operator`, or `values` that is `null` / an empty array / all-`null`, all fail — build the full `{"operator": "IN", "values": [...]}` object (`NOT_IN` for `actionType` / `operationType`) or omit the filter entirely.
- **`resourceIds` is strictly validated too**: each item must be an object with `idEntity` and an `ids` array — for `campaign` / `adGroup` / `keyword` / `target` / `portfolio` the ids are **Amazon IDs as decimal strings** (`"298539385213868"`; numbers are rejected because IDs above 2^53 are rounded by some clients when sent as JSON numbers), for `aiGroup` / `productLine` local IDs as numbers or strings. A missing `idEntity`, a non-numeric ID, or a non-array `ids` returns `invalid_params` (previously such items were silently dropped, e.g. "3 IDs requested, only 2 queried"). **Exception:** an explicit `ids: null` is a *reserved* value meaning "no ID restriction" (different from `[]`, which means the scope genuinely has no results) — it is accepted, not rejected.
- To find a resource by name (campaign name, keyword text, ASIN) rather than ID, resolve it first via `get_entity_metadata`, then pass the ID into `resourceIds`
- No server-side aggregation (`groupBy`) — aggregate client-side after pulling rows, splitting non-overlapping date windows whenever `truncated=true`
- When `profileIds` spans multiple stores, map each row's `profileId` to a `profileName` before describing results
- Amounts in `previousValue`/`newValue` are always local currency — read the row's `currencyCode`, don't assume USD. The optional top-level `currency` may be the literal `"mixed"` on cross-store results; that's a marker, not a currency
- `placementTypes` has exactly 6 values (listed in `references/field-reference.md`) — don't invent additional ones. Amazon Business adjustment is not one of them: it is a `campaign` operation, queried with `entities: ["campaign"]` + `operationType`
- On error, check `errorType` and handle per the guidance above (e.g. `rate_limited` means wait `retryAfterSeconds` before retrying, not that the question is unanswerable)

## Reference Docs

- Shared cross-tool behavior (auth, errors, pagination, dates, currency, decision tree, inference rules): [`references/platform-notes.md`](references/platform-notes.md)
- Field dictionary (parameter enums, ChangeLogVO fields): [`references/field-reference.md`](references/field-reference.md)
- Enum i18n (ZH/EN/JA display labels for changeBy, actionType, operationType, entity — use this when presenting log entries to the user or translating between API values and localized display text): [`references/log-enum-i18n.md`](references/log-enum-i18n.md)
- Query examples:
  - [AI bid adjustment records (and how to broaden to all AI ops)](references/example-ai-bid-changes.md)
  - [All bid-change operations on a specific campaign](references/example-campaign-operations.md)
  - [SP budget changes (fine-grained filter)](references/example-user-budget-changes.md)
  - [Pause operations](references/example-pause-operations.md)
  - [Resolving a name to an ID before querying logs](references/example-resolve-name-to-id.md)
