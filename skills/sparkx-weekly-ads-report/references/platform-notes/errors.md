<!-- Generated from docs/skill/shared-references/read-tools/platform-notes/errors.md; edit the source, not this copy. -->
# SparkX AI MCP read tools - errors and null filters

Part of the shared platform notes. Index: [../platform-notes.md](../platform-notes.md).

## Error Response Format

**Every error uses a single `errorType` key.** Check `isError:true` first, then read `errorType`; depending on the error, extra fields accompany it (`requestId`, `recoveryHint`, `service`, `dimension`, `retryAfterSeconds`).

**Tool-execution errors** (parameter validation, query failures) — `errorType`:
```json
{
  "isError": true,
  "toolName": "get_ads_perf",
  "requestId": "a1b2c3d4e5f6",
  "errorType": "invalid_params",
  "message": "Parameter 'profileIds' is required and cannot be empty",
  "recoveryHint": "..."
}
```

**Pipeline errors** (auth, rate limit, downstream service) — same `errorType` key, plus error-specific fields:
```json
{
  "isError": true,
  "errorType": "rate_limited",
  "dimension": "tenant",
  "retryAfterSeconds": 30,
  "message": "Rate limit exceeded on dimension [tenant]. Retry after 30 seconds."
}
```

`requestId` is present on responses (success and error) and is the support handle. **When you report a tool failure to the user, include `requestId`** — it's what lets the platform team trace the call. It may be absent in local/dev environments.

**Some errors carry the fix as a call.** An error envelope can include `recoveryActions`, same shape as `meta.actions` on a success — `{"rel": "recover", "tool": "...", "arguments": {...}, "reason": "..."}` with complete arguments you can submit as they are. Today it covers exactly one situation, so do not wait for one on other errors:

| When | What you get |
|---|---|
| `profile_out_of_range` | a `get_user_authorized_context` call — fetch the authorized profiles, then retry with the **intersection** of what you originally asked for and what came back |
| `invalid_params` whose message says the profiles are unauthorized, out of scope or not authorized for this user | the same call, for the same reason |
| everything else, **`rate_limited` included** | nothing. Rate limiting already tells you `retryAfterSeconds`; follow that, not an action |

The key is absent when there is nothing to offer — never an empty array. And `recover` points at a read: it re-checks what you are allowed to see, it does not re-run your call, so you still have to reissue the original request yourself.

**Reissue it over the intersection, never over the whole authorized list.** The recovered context is what this token *may* read, not what the user asked about. Keep the stores from your original `profileIds` that are still in `profiles[]`, drop the rest, and **name the dropped ones to the user as no longer queryable** — if they asked about store A and A lost access while B is still authorized, the answer is "A is no longer available", not a silent report about B. **An empty intersection means do not retry at all**: nothing the user asked for can be read, so say that instead of sending a call over stores they never mentioned.

**`errorType` enum** (every value uses the `errorType` key):

| identifier | Meaning | Common cause |
|---|---|---|
| `invalid_params` | Bad parameters | Missing required param, bad date format, date span over limit, unauthorized `profileIds`, `pageSize` out of range, illegal `timeGranularity`, null filter value |
| `serialization_error` | Serialization failure | Rare fallback case |
| `rate_limited` | Rate-limited | Token bucket exhausted on one dimension — retry after `retryAfterSeconds` |
| `rate_limit_service_unavailable` | Rate limiter down | The limiter fails **closed**: when it can't check, the request is rejected (429), not let through |
| `token_invalid` | Auth failure (401) | Token expired/invalid |
| `permission_denied` / `scope_missing` / `api_not_authorized` | Auth failure (403) | Token lacks the tool's scope, or the user's role lacks the underlying permission |
| `profile_out_of_range` | Auth failure (403) | Requested profile outside the token's grant |
| `business_error` | Backend / query-execution error (most common) | Read the semantic `message` and branch (unknown field, filter value type mismatch, result set too large, execution timeout, server busy); downstream service errors carry a `service` field (e.g. `Amazon_SA_Service`) |
| `timeout` | Query timeout | Narrow the range and retry |
| `service_unavailable` | A dependency the call needed was unavailable — **read the message, not just the code**, because the dependency differs per tool and the right response differs with it. ClickHouse connection pool exhausted: transient, retry shortly. `service: td-api` (sdCategory / categoryBrand): the platform credential for the category service was rejected — server-side configuration, retrying will not help. **Asset library** (`entity='asset'`, message names the creative center): the asset query failed or is temporarily unavailable — **your parameters are not the cause**, so do not start changing filters; retry later. **AMC audience pool** (campaign creation with an `audienceId`): the lookup **failed** — the call errored, came back with a non-success code, or returned null / malformed data. **A pool that is simply empty is no longer this error**: it comes back as `invalid_params` saying the store has no audience for that `campaignType` + `audienceSegmentType`, because the downstream signals failure with a non-success code rather than an empty list, so "successful and empty" is a reliable "no audience". **No write was submitted** either way. Retry once; if it persists, check `get_entity_metadata(entity='amcAudience')` for that exact profile / campaignType / pool before telling the user anything about their audiences |
| `auth_service_unavailable` | Auth service unavailable | Auth check failed closed (503) — transient, retry shortly. **An invalid or expired token is not this**: the auth service answers 4xx and the gateway now returns **401 / 403**, which is permanent — re-authenticate instead of retrying |
| `capability_unavailable` | Capability check unavailable | A dependent capability lookup failed; the request was **not executed** — retry the same call unchanged later (`service: Auth_Service`, message `能力查询暂不可用，请稍后重试`) |
| `query_shape_unsupported` | The entity combination cannot be joined | **Not retryable — change the query, not the timing.** The requested `factEntity` and dimensions cannot be connected: either a granularity rule blocked the path or the entities are unrelated. Messages read `Cannot connect CTEs: [...]` or `Cannot connect all terminal nodes, remaining: [...]`. Drop the dimension that doesn't belong to the fact entity's own hierarchy, or query it separately and join the results yourself. Previously this came back as `business_error`, so older advice to "retry" does not apply |

**The configured rate-limit policy** (token-bucket, per 60s window). Whether limiting is switched on is an environment setting, so you may never hit these — but plan against them rather than assuming they're off:

| Layer | Dimension | Budget |
|---|---|---|
| Pre-auth | client IP | 60 / min |
| Pre-auth | token prefix | 300 / min |
| Business | tenant + tool name | read **120 / min**, write 20 / min |
| Business | user + tool name | read **120 / min**, write 20 / min |

The `dimension` field on a `rate_limited` error tells you which bucket you hit: `ip`, `token_prefix`, `tenant`, or `user`. All 3 read tools count as reads (120/min per tool, per tenant and per user). A "loop pages until `hasNextPage=false`" plan over a large account can realistically hit this — pace the loop and raise `pageSize` toward the cap instead of firing many small pages.

**How to handle each error when talking to the user:**
- `invalid_params` → almost always a query-construction bug on the agent's side (bad field name, missing required param, date range too wide, unauthorized profile, out-of-range `pageSize`). Fix the call and retry — don't tell the user "the tool doesn't support this" until you've checked field names/param names against this skill's reference tables.
- `rate_limited` → wait `retryAfterSeconds` before retrying the *same* call. Don't retry in a loop. If it recurs, tell the user the query is being throttled and narrow scope (smaller date range, fewer profiles, fewer pages).
- `rate_limit_service_unavailable` → not your query's fault and not retryable immediately; the platform is failing closed. Tell the user the service is temporarily rejecting requests.
- `token_invalid` / `permission_denied` / `scope_missing` / `profile_out_of_range` → an auth/permission problem, not a query bug. Name the scope the tool needs (see Permission Scopes in [auth-and-scopes.md](auth-and-scopes.md)) and tell the user to have their token/role updated. Retrying the same call won't help.
- `business_error` → **read the `message` and branch — it is semantically translated, do NOT blindly retry**: `unknown field 'X'` → fix the field name against field_reference and retry; `filter value type mismatch` → fix the filter value's type and retry; `result set too large` → narrow the date range / add filters; `execution timeout` → narrow and retry; `server is busy` → wait a few seconds and retry; any other internal error → report as a transient failure and quote `requestId`.
- `timeout` / `service_unavailable` / `auth_service_unavailable` → backend/dependency temporarily unavailable, not a param problem. (**A bad or expired token is not in this group** — it comes back as **401 / 403** and retrying never fixes it.) Retry once; if it persists, tell the user the data source is temporarily unavailable (quote `requestId`). Exception: `service_unavailable` with `service: td-api` (sdCategory / categoryBrand) means the platform credential was rejected — do not retry and never invent category or brand IDs; tell the user category lookup is currently unavailable.
- `serialization_error` → rare edge case; report as a transient tool error, retry once.

Messages are sanitized server-side: SQL, tokens, signed URLs, internal hostnames, stack traces, and raw table names are redacted (you may see `[SQL_REDACTED]`, `[redacted_token]`, `[internal]`, `[table]`). Don't treat a redaction marker as corruption, and don't try to reconstruct what was removed.

Always check `isError` before reading `rows` — do not assume a response without `isError:false` explicitly checked is safe to parse as data.

## Null Filter Values Are Rejected

**Do not put null in `filters`.** All 3 read tools reject a null filter value (`invalid_params`, naming the field). This is intentional: a null used to be silently dropped, turning the query unconditional and returning **unfiltered full data** — indistinguishable from "the condition matched every row". The classic trigger: you look up an ID, the lookup returns empty, and you splice that empty result straight in as a filter value. **Abort on the empty result** instead.

### Query for genuinely-empty rows (`get_ads_perf` only)

```json
{"filters": {"campaign.campaignName_": {"isNull": true}}}
{"filters": {"campaign.campaignName_": {"isNotNull": true}}}
```

The boolean says whether the test holds, so `{"isNull": false}` equals `{"isNotNull": true}`. `isNull` rows + `isNotNull` rows = the unfiltered whole.

**`get_entity_metadata` has no null-test operator** (its downstream vocab is only eq/ne/in/notin/like/between) — to drop a constraint, just omit the field.
