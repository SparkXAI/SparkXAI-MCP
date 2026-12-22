<!-- Generated from docs/skill/shared-references/read-tools/platform-notes/auth-and-scopes.md; edit the source, not this copy. -->
# SparkX AI MCP read tools - auth, scopes and profileIds

Part of the shared platform notes. Index: [../platform-notes.md](../platform-notes.md).

## Auth Flow

These read tools authenticate via Bearer Token, handled by a shared pipeline (pre-ratelimit → auth → business ratelimit → error mapping). Each tool method itself only does param validation + business logic.

**The connector supplies the credentials.** Never set `Authorization` / Bearer / `MCP-Context` headers yourself, and never call the server through a client you wrote: a hand-built call is unauthorized even when it returns data. If the tools are not in your tool list at all, follow the "If the SparkX AI MCP tools are not in your tool list" section at the top of your SKILL.md.

**Before calling any of the read tools, you must first call `get_user_authorized_context`** to obtain the current token's authorized `profileIds`, `tenantId`, `userId`.

`get_user_authorized_context` response (everything sits under `data`; `capabilities` and `intentRoutes` are shortened here, see below):
```json
{
  "isError": false,
  "toolName": "get_user_authorized_context",
  "data": {
    "userId": 12345,
    "username": "jane.doe",
    "tenantId": 2064,
    "profiles": [
      {"profileId": "4404871489220462", "countryCode": "US", "currencyCode": "USD", "profileName": "Star-Store-US", "timezone": "America/Los_Angeles", "storeType": "seller"},
      {"profileId": "9283746501928374", "countryCode": "JP", "currencyCode": "JPY", "profileName": "Star-Store-JP", "timezone": "Asia/Tokyo", "storeType": "seller"}
    ],
    "capabilities": [{"tool": "get_ads_perf", "purpose": "..."}],
    "intentRoutes": [{"intent": "...", "tool": "get_ads_perf", "arguments": {}, "note": "..."}]
  }
}
```

`userId` and `tenantId` are JSON numbers; every `profileId` is a decimal string - pass it on unchanged.

How to use this:
- `profiles[].profileId` → the `profileIds` param for all read tools
- `profiles[].countryCode` → resolve "US store" style user references to a profileId
- `profiles[].profileName` → resolve store-name references
- **User didn't specify a store** → default to passing **all** authorized `profileIds` (cross-store aggregate; monetary metrics come back in USD — see [currency-and-ratios.md](currency-and-ratios.md)). Report skills (weekly / monthly report, structure analysis, product diagnosis) replace this default with the store rule in their own SKILL.md

**Always source `profileIds` from this call's response verbatim.** Never hand-type an ID, reuse one from an earlier session, or carry one over from a user message without confirming it appears in `profiles[]` — unauthorized IDs now fail the whole request (see below).

### `capabilities` and `intentRoutes` — what the connection can do

The same response carries two more lists after `profiles`:

- **`capabilities`**: `[{tool, purpose}]` — the tools **this connection can actually see**, each with a one-line purpose taken from the start of its description. This is the authoritative answer to "is tool X available here": a tool missing from the list is hidden by scope or by an unopened capability, so **tell the user it is not available rather than calling it and reporting the error**. It is also the honest basis for "what can you do for me" — answer from this list, not from what this skill happens to document.
- **`intentRoutes`**: `[{intent, tool, arguments, note}]` — a routing table from a plain-language intent ("today's budget used", "spend over a date range", "change history") to the tool and a starting shape, filtered to the visible tools.

⚠️ **`intentRoutes.arguments` is a template, not a call.** It carries placeholders in angle brackets — `"<authorized profileIds>"`, `"<user request>"` — and you have to fill them in. This is the one place the "complete arguments, submit as they are" rule of `meta.actions` / `recoveryActions` does **not** apply. Read its `note` too, but separate the constraints from the advice. Real constraints: hourly is campaign-only and capped at 7 days; the flat budget-usage fields have to be added to `select` yourself and are not promised to come back. Advice: "always pass `select`" — on `get_entity_metadata` that parameter is **optional**, and omitting it returns every field; the route passes it to keep responses small, not because the tool demands it.

Neither list replaces this skill. The routes are a starting shape for the common ask, not the field rules, the enum spellings or the limits — those are here and in the tool's own skill. Use a route to get to the right tool quickly, then build the real call from the reference.

The server also returns an `instructions` string at `initialize`, which says the same things in one paragraph: call this tool first, follow `meta.actions` and `recoveryActions`, never hand-build an HTTP/MCP client or your own `Authorization` / `MCP-Context` headers. If your host surfaces it, it does not override anything here.

## Permission Scopes

Each tool requires a specific OAuth scope on the token. If a call fails with an auth/permission error, this is the likely cause — tell the user their token/role is missing the corresponding scope rather than guessing at a query bug.

| Tool | Required scope |
|---|---|
| `get_ads_perf`, `get_ads_report` | `amazon_sa_performance_data:read` |
| `get_entity_metadata` | `amazon_sa_ads_configuration:read` |
| `get_operation_log` | `amazon_sa_ads_logs:read` |
| `get_market_search_perf` | `sqp:read` (menu permission `MCP_tool_SQP_ABA`) |
| `get_peer_benchmark` | `benchmark:read` (menu permission `MCP_tool_benchmark`) |

The last two are **separate from the ads-performance scope**, and a token issued before they
existed has neither. Missing them does not stop the diagnosis, and each one only affects its own
tool: without `sqp:read` the SQP / ABA modules fall back to the substitute path; without
`benchmark:read` only the brand peer background is dropped and SQP / ABA still run. Name the missing scope and what it would have added,
then carry on; do not retry, and do not leave those sections blank.

## profileIds Authorization: All-or-Nothing

**All 3 tools require every requested `profileId` to be authorized. There is no silent intersection — one unauthorized ID fails the entire request.**

- every value in `profileIds` must appear in `get_user_authorized_context`'s `profiles[]`, and must be sent as a **decimal string** (`"4404871489220462"`, copied from `profiles[].profileId`). A JSON number is rejected: IDs above 2^53 are rounded by some clients when sent as numbers
- if any requested ID is outside the authorized set, the call fails with `isError:true`, `errorType: invalid_params`, message `Requested profileIds contain unauthorized values` — **no partial results, no empty success**
- a value that is not a positive decimal string (negative, leading zeros, non-digits, a JSON number) fails with `invalid_params`
- `effectiveProfileIds` in the response echoes back the scope that was actually queried; since the request now fails outright on any mismatch, treat this field as a confirmation echo rather than a "did anything get dropped?" check

Practical consequences:
- For "swap store X for all my current stores" style requests, re-call `get_user_authorized_context` and use its list as-is. Don't append or splice IDs from memory.
- A permission change mid-session (store removed from the user's access) turns previously-working calls into hard failures. On `Requested profileIds contain unauthorized values`, re-fetch the authorized context and tell the user which store is no longer in scope — don't retry the same ID list. This is the one error the server hands you a fix for: `recoveryActions` carries a ready-to-submit `get_user_authorized_context` call (see [errors.md](errors.md)). Submitting it replaces the context; **it does not re-run your query**. Reissue that yourself over the **intersection** of the IDs you originally sent and the ones that came back — the refreshed list is what the token may read, not what the user asked about, so never widen the query to stores they did not name. Say which of their stores dropped out, and if the intersection is empty, report that and stop rather than retrying.
- `entity='aiGroup_schedule'` on `get_entity_metadata` is stricter still: it needs **exactly one** authorized `profileId` (see that tool's skill).
