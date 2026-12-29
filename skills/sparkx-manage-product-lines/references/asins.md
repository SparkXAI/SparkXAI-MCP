# Product line ASINs - `manage_product_line_asins`

One tool, four actions, label scope `amazon_sa_label:write`. The product center checks every rule
below (ASIN format, limits, shops, permissions); the tool does not repeat them, so a refusal quotes
the product center's reason. Nothing here has a preview or a confirmation token: **every call runs
at once**. `add` loses nothing, but `remove`, `replace` and `clear` delete ASIN bindings and cannot
be undone. The user's request is the instruction, so do not ask for a second confirmation; check
the ids and ASINs against what was asked before you call, and report what changed.

**Ids** are decimal strings in every response and as input, for example `"68505"`.
**Shop ids** (`profileIds`) are decimal strings too, as input and in every response. The tool never reads a tenant or user from the request.

## Common rules

- **Only a line without children holds ASINs.** `add` (as `failCode` 180102 on that line),
  `replace` (code 180009) and `query_product_lines` `action=asins` (code 180009) refuse a top-level
  line that has children: use a child line. `remove` has no such check, and `clear` empties a
  top-level line together with its children.
- **ASINs** are 10 characters (`B` plus 9 letters or digits, or 9 digits plus a digit or `X`),
  case-insensitive; the product center upper-cases and de-duplicates them. One malformed ASIN
  rejects the whole call (code 154001, with the count and the first ten).
- **Limits** per call: 1-2000 ASINs, 1-50 lines for `add` and `remove`, 1-1000 lines for `clear`.
  Over the limit is refused as a whole, never cut. A single ASIN can belong to at most 50 lines.
- **Every line must be yours to manage**: all of its shops (a child follows its parent's) must be
  within your authorized, SP-API authorized shops, else the whole call is refused (code 154004)
  and nothing changes. An id that does not exist is refused too (code 180006), except for `clear`,
  which ignores it and lists it in `missingIds`.
- `asinType` is `CHILD` (default) or `PARENT`. With `PARENT`, `asins` are parent ASINs and the
  product center expands each to its child ASINs (at most 5000 in all) in the shops of the target
  lines.

## `add` - append, never remove

```json
{"action":"add","productLineIds":["68506","68507"],"asins":["B00000000A","b00000000b"]}
```

The call is not an error just because some lines failed. Read the result:

```json
{
  "status": "partial_success",
  "asinType": "CHILD",
  "requestedAsinCount": 2,
  "invalidAsins": ["B0INVALID0"],
  "successCount": 1,
  "failCount": 1,
  "productLines": [
    {"id": "68506", "name": "Running", "parentId": "68505", "level": 2, "success": true,
     "addedAsins": ["B00000000A"], "existingAsins": [], "exceedLimitAsins": ["B00000000B"]},
    {"id": "68507", "name": "Walking", "parentId": "68505", "level": 2, "success": false,
     "addedAsins": [], "existingAsins": [], "exceedLimitAsins": ["B00000000A", "B00000000B"],
     "failCode": 180108, "failReason": "The ASINs would exceed the limit of 50 product lines per ASIN"}
  ],
  "hint": "..."
}
```

| Field | Meaning |
|---|---|
| `status` | `success`: at least one line gained an ASIN and none failed. `no_change`: every line already held all the valid ASINs, nothing was added (idempotent, not an error). `partial_success`: some lines really failed, the others were applied or already held the ASINs. When **every** line fails the call errors instead |
| `successCount`, `failCount` | lines that gained ASINs or already held them, and lines that failed. A line that already held every valid ASIN counts as a success, not a failure |
| `productLines[*].success` | the line gained at least one ASIN, or already held every valid ASIN. A successful line can still have `existingAsins` and `exceedLimitAsins`: those ASINs were skipped, not added |
| `addedAsins` | ASINs added to this line by this call |
| `existingAsins` | ASINs that were already in this line |
| `exceedLimitAsins` | ASINs skipped because they already belong to 50 lines |
| `invalidAsins` | ASINs that are not in the shops of the target lines' catalog, or that you have no permission for; the two cannot be told apart. They are judged for the whole call, not per line |
| `expandedChildAsinCount` | `PARENT` only: how many child ASINs the parent ASINs expanded to; the ASIN lists then hold child ASINs |
| `failCode`, `failReason` | why a line gained nothing, see below |

Why a line fails:

| `failCode` | Meaning |
|---|---|
| 180102 | a top-level line with children: add to one of its children |
| 180105 | ASIN permissions are enabled for you and you have none |
| 180106 | every submitted ASIN is invalid or without permission (`invalidAsins` lists them all) |
| 180108 | nothing was added and at least one ASIN would pass 50 lines |
| 180109 | `PARENT` only: the parent ASINs expand to no child ASIN in the target shops |

The product center also reports 180107 (every valid ASIN is already in the line). The tool does
not treat it as a failure: that line comes back with `success: true`, an empty `addedAsins`, the
ASINs in `existingAsins` and no `failCode`. Say "already there, nothing changed" for it, and do not
retry it.

The status of each ASIN is the answer: report added, existing, over-limit and invalid ASINs
separately and name the lines. Never say "added" for a call that only skipped. After a
`partial_success`, retry only the failed lines and read the current ASINs with
`query_product_lines` `action=asins` first. If a user who only has restricted ASIN permissions
sees ASINs they own reported invalid, say so; do not retry in a loop.

## `remove` - take ASINs out of lines

```json
{"action":"remove","productLineIds":["68506","68507"],"asins":["B00000000A"]}
```

Every listed ASIN is removed from every listed line (all combinations, not pairs); a combination
that is not bound is ignored. With ASIN permissions enabled, only ASINs you have permission for **and** that exist in the shops'
catalog are removed; the other bindings are kept and counted in `noPermissionRelationCount`.

```json
{"status":"success","asinType":"CHILD","removedRelationCount":3,"notBoundRelationCount":1,"noPermissionRelationCount":0,"hint":"..."}
```

`removedRelationCount` counts (ASIN, line) bindings. `status: partial_success` means some bindings were kept for lack of
ASIN permission: say so, do not call it done. `status: no_change` means nothing was removed (nothing
bound, or no permission; the `hint` says which): tell the user so, it is neither a success nor an error. With `PARENT`,
pass `profileIds` (1-200 authorized shops, decimal strings) to choose the shops in which the parent ASINs expand;
otherwise the product center uses the default scope (your authorized shops that have SP-API
authorized). `profileIds` with child ASINs is refused: it would be ignored.

## `replace` - make a line hold exactly this set

```json
{"action":"replace","productLineId":"68506","asins":["B00000000A","B00000000C"]}
```

Takes one line (a line without children) and the **complete** ASIN set. Among the ASINs you may
see, it adds the missing ones, keeps the matching ones and **deletes the others**. ASINs bound to
the line that you cannot see (no permission, or not in the shops' catalog) are left alone.
`asins=[]` is valid and **empties the line**; send it only when the user asked to empty the line.

```json
{"productLineId":"68506","addedAsinCount":1,"keptAsinCount":1,"removedAsinCount":2,"clearedAll":false}
```

The call is refused as a whole, and nothing changes, when any submitted ASIN is invalid or without
permission (code 180011, the message gives the count and up to 10 of those ASINs), when an added
ASIN would pass 50 lines (code 180012, the message gives the count and up to 10 ASINs), when the
line has no associated shop (code 154004, the message contains `has no associated profile`),
or when ASIN permissions are enabled for you and you have none (code 180105). Two replaces on the
same line at once return code 1553002: wait and read the state before retrying. To change a line by a few ASINs, `add` and
`remove` are safer than `replace`.

## `clear` - empty lines

```json
{"action":"clear","productLineIds":["68505"]}
```

Takes 1-1000 line ids, top-level or child. **A top-level line's children are cleared with it.**
The lines themselves stay; only their ASIN bindings go. Ids that do not exist are ignored and
listed in `missingIds`.

```json
{"status":"partial_success","clearedAsinCount":5,"notClearedAsinCount":2,"missingIds":["99999"],"hint":"..."}
```

Counts are distinct ASINs. Without ASIN permissions enabled, every bound ASIN is cleared. With
them enabled, only ASINs you have permission for **and** that exist in the shops' catalog are
cleared; the rest stay and are counted in `notClearedAsinCount`. `status: no_change` means nothing
was cleared (no ASIN permission, or the line holds no ASIN): say so, do not call it done. A
line that still has ASINs you cannot manage still blocks `delete_product_lines`.

## Errors worth knowing

| Code | Meaning | What to do |
|---|---|---|
| 154001 | a parameter was rejected (format, count, `asinType`), the reason is quoted | fix it |
| 154004 | a line's shops are not all in your scope, or a `profileIds` shop is not | pick lines and shops you may use |
| 154004 with "has no associated profile" and the line id | a product line with no associated shop cannot be changed through MCP; a batch with one such line is refused whole | nothing changed; tell the user this line cannot be modified through MCP |
| 180004 | the parent of a child line cannot be found | read the line with `query_product_lines` |
| 180006 | no such product line in this tenant | find ids with `query_product_lines` |
| 180009 | the top-level line has children and holds no ASIN | use one of its children |
| 180011 / 180012 | `replace` refused: invalid ASIN / an ASIN would pass 50 lines; the message names up to 10 ASINs | fix those ASINs in the list, nothing changed |
| 180105 | `replace` refused: no ASIN permission | nothing changed |
| 1553002 | another replace on the line is running | wait, read the state, then decide |

A timeout, a connection drop or a 5xx is **`ambiguous_write`**: the change may have been applied.
Read the current state with `query_product_lines` before any retry.
