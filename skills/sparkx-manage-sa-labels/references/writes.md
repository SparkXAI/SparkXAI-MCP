# Label changes and association writes

None of these has a preview or a confirmation token. Validation runs, then the write executes.

The label tools also attach **no `readBack` action** to `meta.actions` - that mechanism covers
the ad and managed-group write tools only. Every read-back below is one you build yourself,
with `query_labels` / `query_label_resources`.

## `save_labels` - create, update, move

`action` picks the route, and **exactly one** of `create`, `update`, `targetParentId` or
`changes` may be present (`Supply only the input required by the action`).

| Operation | Request |
|---|---|
| Create manual roots or children | `action=create` + `create` with `labelNames` (1-100 names), `permissionType`, optional `parentId`. Omit `labelType` or pass `MANUAL`. For a child, use the root's shops and permission type |
| Create a rule label | `action=create`, `create.labelType=RULE`, one name, a complete `create.rules`, and `enabled: true` on each rule you want running - see below |
| Create an automatic label | `action=create`, `create.labelType=AUTO`, one name, `explicitAutomaticRequest=true`, a complete `create.autoAssociation`. `enableCampaignRule=false` only if a disabled configuration was asked for |
| Rename, change shops or visibility, transfer ownership | `action=update` with 1-20 `changes`, each carrying `labelId` plus the fields to change (`name`, `targetProfileIds`, `permissionType`, `targetUserId`). Omit top-level `labelIds` on this route |
| Edit an automatic configuration or its switch | `action=update`, one id in `labelIds`, `update.labelType=AUTO`, and `autoAssociation` as a **complete replacement** or `enableCampaignRule` alone for the switch. Omitted values are preserved |
| Edit rules or their switches | `action=update`, one id in `labelIds`, `update.labelType=RULE`, `update.rules`. Name and shop changes go in a separate call |
| Move children | `action=move` with the child ids in `labelIds` and the destination root in `targetParentId` |

**An `AUTO` label cannot be a parent, and switching it off does not change that.** Creating a
child under one, or moving children onto one, is refused outright:

```
Cannot create or move a child under an AUTO label, even when it is disabled.
```

The check reads the parent's `labelType`, not its switch, and it guards both routes - so a
disabled automatic label is no more usable as a destination than a running one. Pick a `MANUAL`
or `RULE` root instead, and resolve the parent with `query_labels` `action=detail` before a move
rather than discovering it from the refusal.

**Name rules, enforced:** 1-100 names per create, each 1-50 characters, and each must be a
**single line** - a name containing a newline is rejected with `Label names must be a single
line`. Paste from a spreadsheet is the usual way this happens.

`profileIds` must cover every affected label. Every write (`save_labels`, `delete_labels`,
`manage_label_resources`) needs **every** shop the label belongs to inside both `profileIds`
and this token's authorized shops. `query_labels` `detail` lists only the shops you asked
about, so it cannot show you the full list. For a shop change, pass both the current and the
proposed shops in `profileIds`, and the **complete** replacement list in `targetProfileIds`;
shop changes apply to roots. Permission and ownership changes need administrator rights on the
root and reach its children. Moving a child can change what it is attached to.

**Creation returns no ids on the manual route.** Search by the same name, parent and shops and
confirm the id before acting on the new label. If a rule create reports the label exists but its
rules were not saved, or their status is unknown, read the label and finish with a rule update.
An `AUTO` or `RULE` submission can succeed before the background association work has run.

```json
{"action":"update","profileIds":["900001"],"changes":[{"labelId":"501","name":"Launch","permissionType":"PUBLIC_READ"}]}
```

### Automatic extraction (`autoAssociation`)

Extracts a label name out of each campaign name by splitting on a delimiter.

- `conditions` is a list of groups. The platform documents **one group with one condition**, and
  that is what to send. The server validator accepts up to **10 groups of 10 conditions**, but
  how several extraction conditions combine is not documented and has not been tested - do not
  reach for it.
- Each condition: `field` must be exactly `CAMPAIGN_NAME`, `operationType` exactly `CONTAINS`,
  `value` is the delimiter (1-50 characters), `position` picks the segment.
- **`position` has no server-side bound.** The tool documents 1-10, or `-1` for the last
  segment; the model only requires that it is present. A value outside that range is not
  rejected and the result is undefined - stay inside it.
- `resourceRange.campaignTypes`: 1-3 of `sponsoredProducts`, `sponsoredBrands`,
  `sponsoredDisplay`. Required.
- `schedule`: `frequencyType` `DAILY` / `WEEKLY` (+ `weekDay` 1-7) / `MONTHLY` (+ `monthDay`
  1-28), `executeTime` as `HH:mm` (24-hour), and `timezone` from **`CST`, `PST`, `GMT`, `UTC`,
  `Asia/Shanghai`, `America/Los_Angeles`, `America/Chicago`, `America/New_York`** - do not
  invent another zone name.

Send the same shape as `autoRule` to `query_labels` `action=auto_names` to preview the names
first. The preview saves nothing.

```json
{"conditions":[[{"field":"CAMPAIGN_NAME","operationType":"CONTAINS","value":"_","position":2}]],"resourceRange":{"campaignTypes":["sponsoredProducts"]},"schedule":{"frequencyType":"DAILY","timezone":"America/Los_Angeles","executeTime":"09:00"}}
```

### Rule associations (`rules`)

One entry per resource kind - `campaign`, `keyword`, `product`. Each may carry an `enabled`
switch and a `configuration`; **a switch-only update preserves the existing configuration**, and
omitting `configuration` keeps the current rule. Collect a valid configuration before creating a
rule label.

Conditions are **ANDed inside a group and ORed across groups**.

**A rule you create without `enabled: true` is saved switched off.** The service reads the
switch as `Boolean.TRUE.equals(...)`, so omitted and `null` both become `false` - the label
exists, the rule is stored, and nothing is ever associated. When the user wants it running,
send `enabled: true` explicitly after confirming, then read back and report the three states
apart: **saved**, **enabled**, and **has produced associations** (the last one lags - see the
AUTO/RULE note above).

| Rule | `resourceRange` keys and values | Condition `field` |
|---|---|---|
| `campaign` | `campaignTypes` (sponsoredProducts / sponsoredBrands / sponsoredDisplay), `campaignStatuses` (enabled / paused / archived) | `CAMPAIGN_NAME`, `PORTFOLIO_NAME`, `CAMPAIGN_NAME_CUSTOMIZED_FRONTROW` |
| `keyword` | `keywordSources` (keyword / searchTerm) | `KEYWORD_NAME` |
| `product` | `productStatuses` (delivering / not delivering) | `PRODUCT_NAME` |

`operationType` is `CONTAINS` or `NOT_CONTAINS`; **campaign rules, and only campaign rules,
also take `STARTS_WITH` and `ENDS_WITH`**. Campaign and text rules have separate enums, so the
parameter description the tool shows you - "Text comparison applied to the field value" - does
not name the allowed values. The rejection does:

```
Unsupported operationType 'STARTS_WITH' for KEYWORD and PRODUCT rules. Allowed values: [CONTAINS, NOT_CONTAINS]
```

A `field` that does not belong to that resource type is refused the same way. `value` is 1-50
characters.

## `delete_labels`

`profileIds` plus 1-20 explicit `labelIds`. Deleting a root also removes its direct children,
their associations, and disables related automatic schedules. There is no dry run: a request to
"see what would be affected" is answered with the read tools, and calling `delete_labels`
performs the delete.

**Read the result; the count is not a confirmation.** It carries `status`, `requestedLabelIds`
and `deletedCount`, with the note `Count is the downstream deletion result; read back state
before any retry`. `requestedLabelIds` is the **resolved cascade** - the children the service
expanded to, not only the ids you sent - so it is normally longer than your request.

| `status` | What it means |
|---|---|
| `DELETED` | `deletedCount` reached the requested count. A count **above** it is not an error either - it is still `DELETED` |
| `PARTIAL` | fewer than requested came back. **The receipt carries no per-label result**, and `deletedCount` can be `0`, so which ones went is not in the response - take `requestedLabelIds` and read the cascade back with `query_labels` `action=search` on those ids, then report three groups: deleted, still present, and could not be confirmed. Do not name anything as deleted before that read |
| ambiguous write | a **negative** count: `Label returned a negative deletion count: <n>`. Nothing can be inferred about what was removed - read back, never retry blind |

## `manage_label_resources`

`profileIds`, one `resourceType`, one `action`, and `labelIds`.

| Action | Labels used | Payload |
|---|---|---|
| `add` | **all** the ids you pass, 1-20 | 1-1000 `associations` |
| `remove` | **only the first id** | 1-200 `associationIds` |
| `update` | **only the first id** | 1-200 `associationIds` **and** 1-1000 replacement `associations` |

Passing twenty ids to `remove` does not remove from twenty labels - nineteen are ignored. Read
the association record ids first (`references/queries.md`).

**`update` is add-then-remove, and it is not atomic.** The service adds the replacements, then
**reads every one of them back**, and only removes the old records once all of them are
visible. Any stumble short of that leaves the old associations untouched, and the message says
which stage it stopped at:

| `PARTIAL` message | What is true |
|---|---|
| `Additions were incomplete; no removal was attempted.` | the add itself did not fully succeed |
| `Additions accepted; no removal attempted. <error>` | the read-back call failed |
| `Additions accepted but not all were visible on readback; no removal was attempted.` | some new ones are not visible yet |
| `Additions verified; Label did not confirm removal. Read back the old records before retrying.` | new ones are in, the removal is unconfirmed |
| `New associations verified; removal outcome unknown.` (ambiguous write) | same, and the outcome cannot be known from here |

**Recovering by hand keeps the same gate.** Do not resend the original request, and do not
remove anything just because the additions were accepted:

1. Read both sides back with `query_label_resources` `action=items`.
2. Add only what is still missing.
3. **Read back again.** If anything is still missing, stop - keep every old association and
   report the replacement as incomplete.
4. Only when the read-back shows all of the new associations may you remove the old records,
   and only the ones still present.

Removing first, or removing on the strength of an accepted add, is how a label ends up with
neither set.

Association shapes for `add` / `update`:

| `resourceType` | `resourceKey` (max 200 chars) | Also required |
|---|---|---|
| `CAMPAIGN` | internal campaign id as a string | `campaignProfileId` = the campaign's shop id as a **decimal string** (`"900001"`; a JSON number or a leading zero is rejected), `dataSource` = `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` |
| `KEYWORD` | the exact keyword text | `dataSource` = `keyword` |
| `PRODUCT` | the ASIN | `countryCode` as **two uppercase letters** (`[A-Z]{2}`), `dataSource` = `asin` |

Results are per label: each carries `allSuccess`, and on failure `overCapacity`,
`failedKeywords` or `invalidProfileCampaignIds`. Read them rather than treating the call as all
or nothing.

```json
{"action":"add","profileIds":["900001"],"labelIds":["501"],"resourceType":"KEYWORD","associations":[{"resourceKey":"sample keyword","dataSource":"keyword"}]}
```

```json
{"action":"add","profileIds":["900001"],"labelIds":["501"],"resourceType":"CAMPAIGN","associations":[{"resourceKey":"10501","dataSource":"sponsoredProducts","campaignProfileId":"900001"}]}
```

## The 200-label ceiling

Any operation whose **affected** labels - the ids you passed plus their descendants - exceed 200
is refused before anything is written: `Operation affects more than 200 labels; narrow the
selection`, or `Too many affected children; narrow the operation to at most 200 labels`. It is
not a partial apply and not a warning. Narrow the selection and call again.

## Rate limits

Label writes (`save_labels`, `delete_labels`, `manage_label_resources`) share the write budget
of **20 calls/min** per tenant+tool and per user+tool (reads get 120); whether limiting is
enabled is an environment setting.

- **`rate_limited` means the call did not run**: nothing was written. Wait the
  `retryAfterSeconds` it returns - the deployed limit can differ from the number above, and
  the returned wait wins - then send the same call once. Do not retry immediately or in a loop.
- **Same value on many labels -> one batch call**, up to the tool's batch limit, not one call
  per label. Loop one label at a time only when the values differ per label, and pace that
  loop.
- **One writer per tenant at a time.** The tenant budget is shared by every user and agent in
  the tenant, so parallel writers throttle each other - run them one after another.
- **If a long run keeps hitting `rate_limited`,** tell the user it is being throttled and how
  far it got. Do not stop half way without saying which items are done.
