# Platform notes - read this first

Covers the one tool, its scope, the response envelope, every error you can observe, and
how to tell a failure from an unknown outcome.

## The tool

`batch_update_ads(entity, action, request, userContext)` - a write tool: non-idempotent and
destructive by declaration.

| Parameter | Type | Notes |
|---|---|---|
| `entity` | string | same vocabulary as `get_entity_metadata`'s entity |
| `action` | string | only registered `entity`+`action` pairs execute |
| `request` | object | route-specific payload; **must** contain `profileIds` |
| `userContext` | string | the user's own request plus why, **max 100 characters** |

`userContext` is not decoration - it lands in the audit log. Write what the user actually
asked for, not a restatement of the API call. Over 100 characters is rejected.

`tenantId` and `userId` are injected server-side from the token and **cannot** be passed or
overridden. The operator recorded against the change comes from the same place. Do not try
to supply a `username`.

## Scope

This tool requires **`amazon_sa_campaign_edit:write`**, which is separate from the managed
group scopes. It is a newer scope, so tokens issued before it existed will not carry it.

**On `scope_missing` or `permission_denied`: stop.** It means this token is not authorized
for ad editing. Tell the user they need to re-authorize with the ad-editing permission.
**Do not retry, do not try a different route, and do not attempt to achieve the same change
through another tool.** A permission the user has not granted is not an obstacle to route
around.

You can see this coming: `get_user_authorized_context` returns `capabilities`, the tools **this
connection can actually see**. `batch_update_ads` missing from that list means the same thing as
`scope_missing` — say it is unavailable here rather than calling it to find out. (That response's
`intentRoutes` entries are templates with `<...>` placeholders, not calls to submit as they are —
unlike `meta.actions`.)

## profileIds is all-or-nothing

This tool **rejects the whole batch** if `request.profileIds` contains anything unauthorized
(`Unauthorized profileIds: [...]`). It never silently narrows the scope. **The read tools
behave the same way** - `get_entity_metadata` raises `Requested profileIds contain
unauthorized values` rather than intersecting - so there is no "reads are lenient, writes are
strict" asymmetry to remember.

Every item's own `profileId` is checked too - it must appear in `request.profileIds`, or the
batch is rejected.

Consequence: never pad `profileIds` "to be safe". Send exactly the profiles the write needs.

## Response envelope

```json
{ "isError": false,
  "toolName": "batch_update_ads",
  "data": { },
  "meta": { "effectiveProfileIds": ["4404871489220462"], "hint": "..." },
  "requestId": "..." }
```

- Check `isError` first, then read the top-level **`errorType`**. All pipeline and
  validation failures use `errorType`.
- `meta.hint` sometimes carries information available nowhere else - read it.
- **`requestId` is the support handle. Quote it whenever you report a failed write to the
  user.**

## Internal-route results are three-state

The five internal routes (`campaign` budget/status, `negativeKeyword` create, `keyword`
create, `target` create) return:

```json
{ "total": 3, "successCount": 2, "failCount": 1,
  "results": [ { "id": 1001, "success": true },
               { "id": 1002, "success": false, "message": "..." } ] }
```

`isError: false` with `failCount > 0` is a **partial success**. Derive the succeeded set
from `results[]`, report exactly which items failed, and **never present a partial result as
full success**. Retry only the failed ids, and only after confirming with the user if the
scope changed.

Page routes return `{code, message, data}` on success only - a downstream business failure
is raised as a tool error, so **checking `data.code` for failure never finds one.**

## `ambiguous_write` - the one you must not retry

Raised when the downstream call returned 200 but the result did not line up (empty results,
a count that does not match what was submitted, a null entry, a missing `success` flag, or
an id that is not one you sent), or when the call timed out or returned a non-2xx.

**It means the state is unknown, not that nothing happened.** The write may well have
applied.

1. Do **not** retry.
2. Read the affected entities back with `get_entity_metadata`.
3. Tell the user what you found and let them decide.

This matters most where a blind retry changes state twice - budget and bid deltas above all.

**Idempotency of `create` varies by route**, so do not generalise:

- `keyword + create` and `negativeKeyword + create` **de-duplicate downstream** - an entry
  that already exists in the target ad group / campaign is skipped rather than duplicated.
- `target + create`, `productAd + create`, `negativeTarget + create` / `copy` and
  `negativeKeyword + copy` have **no documented de-duplication** - assume a retry duplicates.

Either way, on an unknown outcome the rule is the same: **read the entities back first, never
retry blindly.**

## Errors you can actually observe

| `errorType` | Meaning / what to do |
|---|---|
| `invalid_params` | Field, enum, or batch-composition problem - **also** an archived-guard rejection (archived / unknown state / unresolvable id), and a downstream parameter rejection on the page update routes. Read the message before assuming it is malformed JSON. A guard *lookup failure* is `business_error`, not this |
| `business_error` | Downstream or query-execution failure, **and all confirmation-token errors** (expired, wrong user, parameters changed, service down). Read the message and branch: unknown field -> fix it; result set too large -> narrow; execution timeout -> narrow and retry; server is busy -> retry later; internal error -> likely transient |
| `ambiguous_write` | State unknown - verify, do not retry (above) |
| `write_operation_failed` | The downstream write was rejected |
| `timeout` | Read the entities back first, then resend **only** the items whose value did not change, as a smaller batch |
| `rate_limited` | Wait `retryAfterSeconds`; do not retry immediately |
| `scope_missing` / `permission_denied` | Not authorized - stop and tell the user (above) |
| `token_invalid` / `api_not_authorized` | Auth problem - the user must re-authenticate |
| `profile_out_of_range` | A profileId is outside the authorized set |
| `service_unavailable` / `auth_service_unavailable` / `rate_limit_service_unavailable` | Infrastructure - report and stop; do not hammer. **A bad or expired token is not one of these** — it comes back as **401 / 403**, which is permanent: re-authenticate rather than retry |
| `capability_unavailable` | A dependent capability lookup failed - the request was **not executed** (nothing written). Retry the same call unchanged later; no read-back needed |

Messages from `business_error` are wrapped by the service layer
(`Service [Amazon_SA_Service] returned an error: ...`); `invalid_params` messages are not.
**Branch on `errorType`; if you must inspect text, substring-match, never exact-match.**

### Field errors and token errors are different `errorType`s

A field problem is `invalid_params`; every confirmation-token problem is `business_error`
(see the table above). The split is already made for you - you do not have to parse messages
to tell the two apart, only to pick the right response within each:

| `errorType` | Message begins with | What to do |
|---|---|---|
| `invalid_params` | `Parameter 'request....` | Fix the field. Re-sending the same payload repeats the same failure |
| `business_error` | `Confirmation token expired or not found` | The 5-minute TTL ran out - re-read current state, run a fresh Phase 1, confirm promptly |
| `business_error` | `Request parameters changed since preview` | Run a fresh Phase 1 for the new scope - the old token is burnt |
| `business_error` | `Confirmation token was issued to a different user` | Run your own Phase 1 |

The `Parameter 'request....` path names the list it came from: `data[N]` (keyword, target),
`updates[N]` (negativeKeyword `updateStatus`, productAd), `target[N]` (negativeKeyword
`copy`).

Field errors should no longer reach a confirm call at all: `keyword` + `updateBid` /
`updateStatus`, `target` + `updateBid` / `updateStatus`, and `negativeKeyword` +
`updateStatus` validate the **whole batch before a token is issued**, so a missing or
invalid field surfaces on the Phase 1 call and no `confirmToken` comes back. Seeing one on
Phase 2 means the payload changed between the two calls.

## Rate limits

The configured write budget is **20 calls/min**, per tenant+tool and per user+tool (reads
get 120). Whether limiting is enabled is an environment setting, so treat it as a ceiling to
plan against rather than something you can count on being off.

A confirmation flow costs **two** calls, and a write/read-back loop adds a read each time. A
serial pass over many entities will hit the ceiling - batch instead of looping, and honour
`retryAfterSeconds` on `rate_limited`.

- **`rate_limited` means the call did not run.** Nothing was written, and a `confirmToken`
  sent with it was not consumed. Wait the `retryAfterSeconds` it returns - the deployed limit
  can differ from the number above, and the returned wait wins - then send the same call once.
  Do not retry immediately or in a loop.
- **A two-phase confirmation uses two calls** of the write budget (preview and execution).
  Read-backs through `get_entity_metadata` use that read tool's own budget.
- **Same value on many objects -> one batch call**, up to the tool's batch limit, not one call
  per object. Loop one object at a time only when the values differ per object, and pace that
  loop.
- **One writer per tenant at a time.** The tenant budget is shared by every user and agent in
  the tenant, so parallel writers throttle each other - run them one after another.
- **If a long run keeps hitting `rate_limited`,** tell the user it is being throttled and how
  far it got. Do not stop half way without saying which items are done.

## Verify - the envelope is not proof

After any write, re-read the entities with `get_entity_metadata` and confirm the fields took
the values you intended. This is mandatory for anything irreversible, anything bid- or
budget-related, and anything that returned `ambiguous_write` or `timeout`.

**On a successful write the response hands you that call.** `meta.actions` carries one
`{"rel": "readBack", "tool": "get_entity_metadata", "arguments": {...}}` entry whose `arguments`
are complete - submit them as they are instead of assembling the query. It is a read, so it needs
no confirmation of its own, and it never writes.

| | `readBack` |
|---|---|
| `create`, `copy`, `createFromKeywordList` | **no** - the new ids are not returned, so there is nothing to read back; find what you created yourself |
| every other action, on all eight entities in the route table (`campaign`, `adGroup`, `keyword`, `target`, `productAd`, `negativeKeyword`, `negativeTarget`, `portfolio`) | yes |
| Phase 1 of a two-phase route - the preview | **no**; it appears on the Phase 2 execution |
| any failed call, `ambiguous_write` included | **no** - those are error envelopes. That is exactly when the read is yours to build |
| `partial_failure` | **yes** - it is a success envelope, and this is the shortest way to find out which items actually landed |

Two routes read back something other than what you wrote: `campaign` + `updatePlacementBid`
goes to `entity: "placement"` filtered by `campaignId`, not to the campaign; and on
`updateBudget` the action's own `reason` warns that the saved budget can differ from the
projected value - reconcile against what comes back, never against what the preview projected.

⚠️ **Following the action is not the same as verifying the value.** Its `select` carries the id
field, the state field and the fields the action changed — but for two routes there is no such
field in it, so the rows come back with the id and the state and nothing else:

| Route | What its `readBack` proves | Where the value actually lives |
|---|---|---|
| `campaign` + `updateBusinessPlacementBid` | only that the campaign exists, and its state | `get_entity_metadata(entity="placement")`, the campaign's `placement="siteAmazonBusiness"` row — `multiplier` is the percentage. A missing row or null multiplier leaves it unknown |
| `campaign` + `updateOffAmazonStrategy` | the same | `select: ["campaignId", "profileId", "offAmazonBudgetControlStrategy"]` on `campaign` — an empty or missing value is evidence of neither option |

**Until that second read agrees, do not report the value as verified**; say the write was accepted
and the setting is unconfirmed. `updateStatus` and `archive` also add no field, but there the state
*is* what changed, so for those the action is enough. The general rule: if the fields that came
back do not include what you set, you have not verified anything — go and read it.

⚠️ **One `readBack` is one page, not the whole batch.** It carries no `page`, and its `pageSize` is
`min(number of ids, 500)` — a fixed `500` on `updatePlacementBid`. So:

- **A batch over 500 ids is truncated at the first page.** The response says so with
  `meta.hasNextPage`, and carries a `next` action; follow it until `hasNextPage` is false.
- **`updatePlacementBid` can overflow well below 500 campaigns.** The read is filtered by
  `campaignId` but returns **placement rows**, and one campaign has up to four — a couple of
  hundred campaigns is already more than 500 rows. Worse, **`placement` cannot be sorted at all**
  (`placement does not support orderBy; omit sorting and do not infer Top N from its page order`),
  so its page order is not stable and paging through it is not a reliable way to see every row.
  **Split the verification by campaign id instead** — around 100 campaigns per read keeps each
  batch inside one page — rather than leaning on `next` to eventually cover the batch.
- **Reconcile per item, not per page.** Tick off each id you sent (and for placements, each
  `campaignId` × `placement` pair) against the rows you actually received. Anything you never saw
  is **unconfirmed** — list it as such. A row count that looks plausible is not a check, and
  "no contradicting row" is not evidence that a change landed.

Following the action does not relax anything below: the mirror can still trail, and a
disagreement still means what this section says it means.

⚠️ **A read-back that disagrees is not automatically a failed write.** The metadata mirror can
trail Amazon by **20 minutes or more**, so an immediate re-read may still show the old value for a
write that landed. Never re-send on that basis. Retry the read a couple of times with a short
wait; if it still disagrees, report the row as **`pending sync`**, and leave it for the user to
re-check later. What `pending sync` means depends on what the write returned:

- after a **success** envelope — written, not yet visible in the mirror;
- after **`ambiguous_write`** or **`timeout`** — **outcome unknown.** The old value may mean the
  write never landed, or that it landed and the mirror trails. Do not assert it was written;
  say the result is unconfirmed and that the user should re-check before acting on it.

**A third value means a different problem.** If the read-back shows a value that is neither the
old one nor the one you wrote, this is not sync lag at all — someone or something else wrote
in between. Report it as a conflicting write and stop; do not re-send.

When reconciling a budget change, remember that the confirmation preview's `currentBudget`
is the campaign's **`dailyBudget`** - see [`confirmation.md`](confirmation.md).

<!-- shared:naming-in-answers -->
## Naming things in your answer: names first, Amazon ids when asked

Users think in names, not numbers. An internal id is this platform's own primary key - it
means nothing on Amazon and nothing to the person reading your answer.

**Default to names.** Unless the user asked for an identifier, report `campaignName` /
`adGroupName` / `portfolioName` / `aiGroupName` / `asinTitle` and leave ids out entirely -
"Summer Tent SP - Exact spent $1,200 last week", not "campaign 41398 spent $1,200".

**If an id is shown, the name goes with it**: `Summer Tent SP - Exact (ID: 298539385213868)`.
Never a bare number.

**When the user asks for an id, give the Amazon one.** The same object has two different
numbers, and which one you get depends on the tool:

| Source | What its `campaignId` holds |
|---|---|
| `get_ads_perf` | the **Amazon** campaign id |
| `get_operation_log` | the **Amazon** campaign id |
| `get_entity_metadata` | the **internal** id - the Amazon one is the separate `amazonCampaignId` field |

Amazon-side fields per entity: `amazonCampaignId`, `amazonAdGroupId`, `amazonKeywordId`
(keywords and negative keywords), `amazonTargetId` (targets and negative targets),
`amazonAdId` (product ads), `amazonPortfolioId`. **Never present an internal id as "the
campaign ID", and never derive one identifier from the other** - they are unrelated numbers.

**Exports and tables carry both.** For a CSV, a spreadsheet, or any table the user will
reconcile against another system, give a name column **and** an Amazon-id column.

**Previews and confirmations.** A write preview echoes back the **internal** ids you sent.
Translate them to names before showing the user - nobody can meaningfully approve a change
to objects they cannot identify.

### Three exceptions

1. **Managed groups have no Amazon id.** A managed group is this platform's own construct,
   not an Amazon object, so no Amazon-side identifier exists. Report its name, and its
   internal `aiGroupId` when an id is asked for. The **campaigns inside** a managed group are
   ordinary Amazon objects and follow the rule above.
2. **Product ads have no name.** Identify one by **ASIN + SKU**; do not invent a label.
   (`placement` is an enum rather than an object - report the placement label itself.)
3. **A just-created object has only an internal id.** Creation returns local ids; the Amazon
   id appears later, once the object syncs. Report the name, and if an id is asked for give
   the internal one and say plainly that the Amazon id is not available yet. Do not poll for
   it, and do not invent one.

### Getting the name in the first place

`select` is a **strict projection**: ask for ids only and no name comes back. Whenever a
result will be shown to a user, put the name field in `select` as well - or omit `select`
entirely and take the full row.
<!-- /shared:naming-in-answers -->
