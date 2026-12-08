<!-- Generated from docs/skill/shared-references/read-tools/platform-notes/pagination.md; edit the source, not this copy. -->
# SparkX AI MCP read tools - pagination

Part of the shared platform notes. Index: [../platform-notes.md](../platform-notes.md).

## Pagination Rules

| Tool | Pagination style | Default pageSize | Max pageSize | Out-of-range value |
|---|---|---|---|---|
| `get_ads_perf` | `page` + `pageSize` | 100 | 500 | **Error** |
| `get_entity_metadata` | `page` + `pageSize` | 100 | 500 | **Error** |
| `get_operation_log` | single non-`aiGroup` entity whose operation types stay in one branch: `page` + `pageSize`; anything else: limit-only | 100 | 1,000 (`aiGroup`-only 10,000) | **Error** |

**An out-of-range value is an error on all three tools — this bites when you compute `pageSize` instead of hard-coding it.** On `get_ads_perf` and `get_entity_metadata`, a `pageSize` of `0`, a negative number, or anything over `500` fails the call with `invalid_params` (`Parameter 'pageSize' must be between 1 and 500`); `page` ≤ 0 fails with `Parameter 'page' must be greater than 0`. `get_operation_log` behaves the same way with its own limits: a `pageSize` outside 1–1,000 (1–10,000 for `aiGroup`-only) fails with `Parameter 'pageSize' must be between 1 and 1000` (or `10000`), and `page` ≤ 0 fails with `Parameter 'page' must be greater than 0`, including on multi-entity and `aiGroup`-only calls where `page` is otherwise ignored. Nothing is clamped for you. So a derived value like `pageSize = min(topN, 500)` must also be floored at 1 — `topN=0` is now an error, not an empty page.

`get_entity_metadata` with `entity='aiGroup_schedule'` ignores pagination entirely and returns every schedule for the group in one call; its response omits `page`/`pageSize`/`hasNextPage`.

`get_operation_log` has **two modes**. When `entities` is exactly one non-`aiGroup` entity and its operation types (after any `operationType` / `actionType` filter) fall in one downstream branch: **real pagination**; loop `page` while `hasNextPage=true` to retrieve the complete set (raise `pageSize` toward 1,000 to cut round trips). Otherwise (empty or several `entities`, `aiGroup`-only, or a single entity whose types span branches, such as `adGroup`, `target` or `portfolio` by default): **limit-only**; a single call caps at `pageSize` (max 1,000, or 10,000 for `aiGroup`-only), always time-descending; check `truncated`. The response tells you which mode you got: `page` / `hasNextPage` means paging, `limit` / `truncated` means it does not. **When label changes flood the result**, exclude them first: `operationType` takes `NOT_IN`, e.g. `{"operator": "NOT_IN", "values": ["Campaign Label Changed"]}`; any `operationType` / `actionType` filter skips managed-group logs, so fetch those in a separate `entities: ["aiGroup"]` call. On `truncated=true` you cannot page; first prefer a single pageable entity, otherwise split the date range into non-overlapping sub-windows and recurse. `sparkx-query-operation-log` covers both in "Excluding noise and getting a pageable query" and "Getting a Complete Count". Narrowing with `resourceIds` / `changeBy` changes *what* you are searching for; flag such a result as partial.

## The response hands you the next call

When a response has `meta.hasNextPage: true` and a `meta.page`, `meta.actions` carries
`{"rel": "next", "tool": "<the same tool>", "arguments": {...}, "reason": "..."}` - your own
call with `page` incremented. The `arguments` are complete: submit them as they are instead of
rebuilding the request. No action is emitted when there is nothing to do, so an absent
`actions` key is not an error (it is omitted, never an empty array).

| Tool | `next` |
|---|---|
| `get_ads_perf`, `get_entity_metadata` (paginated entities), `get_amc_audience_perf`, `get_keyword_list` | yes, whenever `hasNextPage` is true |
| `get_peer_benchmark` | yes, but only when you passed `page` yourself |
| `get_operation_log` | yes in paging mode. Limit-only mode has no `page`, so no `next` there. Either mode can additionally carry `split` / `narrow` when the result is incomplete - see `sparkx-query-operation-log` |
| `get_entity_metadata` with `entity='aiGroup_schedule'` | no - it is not paginated at all |
| `query_labels`, `query_label_resources` | **no** - their paging fields live in `data`, not `meta`, so nothing is generated. Page them yourself |

Two things it does **not** do. It does not make an unsorted pull safe: the action copies the
arguments you sent, so if your call had no sort on a unique key, following `next` repeats that
mistake page after page - fix the sort first (see below). And when `get_operation_log` cannot
determine the total, its `reason` says so and warns the next page may come back empty; that is
expected, not a bug - stop on an empty page rather than treating it as data loss.

**Page `get_ads_perf` only with a sort on a unique key.** Sort on the grain's own ID before
paging, written in the qualified form - for campaigns `[{"field": "profile.profileId_", "direction": "ASC"}, {"field": "campaign.campaignId_", "direction": "ASC"}]`
(the bare `campaignId` is rejected here), with both fields also in `select` - and check that the IDs you collected are unique. If
you also want a business order such as `Spend` DESC, keep the ID after it as a tie-breaker.

| A **grouped** query (the normal `factEntity` shape) | Ordering the server applies |
|---|---|
| with no `orderBy` | the whole group key is appended `ASC`, so the order is total |
| with `orderBy` | your keys first, then the group key `ASC` as a tie-breaker |

Server versions before the 2026-12-01 release emitted no `ORDER BY` without `orderBy`, and only
your keys with it, so rows sharing a value could straddle a page boundary. Measured on such a
server: a 2,810-row campaign pull (2026-11) returned 231 rows twice and never returned 231
others, while the row count still looked complete.

**Keep sorting on the ID anyway.** The tie-breaker the server adds is the query's own
`GROUP BY` list, so it moves when the query's grain moves and a query that groups by nothing
gets nothing added; your own sort is the only one that does not depend on the shape of the
call. It also costs nothing: a key you already named is not repeated.
