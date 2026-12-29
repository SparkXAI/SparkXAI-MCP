# Product line writes - `save_product_lines`, `delete_product_lines`

Both tools use the label scope `amazon_sa_label:write` and act on the shops and product lines
your token covers. The product center checks every rule below; the tool does not repeat them, so
a refusal quotes the product center's reason. Neither tool attaches a `readBack` action to
`meta.actions` - read the result back yourself with `query_product_lines`. The ASINs of a line are
managed with `manage_product_line_asins`, see [`asins.md`](asins.md).

**Ids** are decimal strings in every response and as input, for example `"68505"`.
**Shop ids** (`profileIds`) are decimal strings too, as input and in every response.

## Everything runs at once

There is no preview and no confirmation token. The call you make is the change, and it cannot be
undone. The tools do not ask for a second step, and neither should you: the user's request is the
instruction. Check the lines, shops and ids against what was asked before you call:

| Tool and case | Loses data |
|---|---|
| `save_product_lines` `action=create` | no |
| `save_product_lines` `action=update` that only renames, or adds shops | no |
| `save_product_lines` `action=update` that **drops shops** or **moves a child** to a parent lacking its shops | yes: the ASINs bound under those shops are deleted too |
| `delete_product_lines` | yes: the lines, their children and their ASIN bindings |

After a call that loses data, say what happened (which lines, which shops, that the ASIN bindings
under them went too).

## `save_product_lines` - create

| Line | Request |
|---|---|
| Top-level | `action=create`, `name`, `profileIds` (1-200 of your authorized shops) |
| Child | `action=create`, `name`, `parentId` = the top-level line's id. **No `profileIds`**: a child follows its parent's shops |

```json
{"action":"create","name":"Shoes","profileIds":["900001","900002"]}
```

```json
{"action":"create","name":"Running","parentId":"68505"}
```

The result is `{id, name, parentId, level, profileIds}` - `id` is the new line (`profileIds` only
for a top-level line). `parentId` of `"0"` means top-level, and is the same as leaving it out.

Rules the product center enforces: a name is 1-150 characters after trimming, and a top-level
line cannot be named "其他", "other" or "その他"; a name is unique among top-level lines of the
tenant, and among the children of one parent; a tenant holds at most 40000 top-level lines and a
parent at most 1000 children; a top-level line needs at least one shop; shops must be authorized
for SP-API (Sponsored); **a top-level line that already has ASINs attached cannot get a child** -
clear its ASINs first.

If a create fails with the shop relation already existing (code 180013), the product center rolls
the save back, so the line should not exist. Read with `query_product_lines` to confirm before
you create it again.

## `save_product_lines` - update

Always send `productLineId`, `name` and `parentId`, even when only one of them changes:

| Line | `parentId` | Can change |
|---|---|---|
| Top-level | `0` | `name`, and the shop set through `profileIds` |
| Child | the parent's id (same as now unless moving it) | `name`, and which top-level line it sits under |

- **The level never changes.** A top-level line cannot become a child, nor the reverse (code
  180007). Read the line with `query_product_lines` first if you do not know its level or parent.
- `profileIds` is **the complete new shop set** of a top-level line, not an addition. Omit it to
  leave the shops alone. An empty list is refused. A child takes none.
- A child's shops always follow its parent. Moving a child to another parent can therefore change
  which shops it covers.
- Renaming a child also runs the "new child" checks: it fails when its parent already holds 1000
  children, or when the parent itself has ASINs attached.

### When an update deletes ASINs

The product center removes the ASIN bindings that no longer fit, and the result reports how many.
That happens when:

- a top-level line **loses shops**: ASINs of the line and its children that no longer exist in the
  remaining shops are removed;
- a child **moves to another top-level line** whose shops do not fully include the old parent's
  shops: its ASINs missing from the new parent's shops are removed.

```json
{"action":"update","productLineId":"68505","name":"Shoes","parentId":"0","profileIds":["900001"]}
```

You cannot see the number beforehand. Compare the line's current shops and ASIN counts with
`query_product_lines` to see which shops the update would drop.

The result is `{id, name, parentId, level, profileIds, removedAsinCount}`. `removedAsinCount` is
the number of ASIN bindings the update removed (one ASIN in two lines counts twice) - report it.

## `delete_product_lines`

`productLineIds`: 1-1000 ids, top-level or child, mixed is fine. **Deleting a top-level line also
deletes all of its children.** More than 1000 ids are refused as a whole, never cut. Ids that do
not exist are ignored, not an error.

```json
{"productLineIds":["68505","68600"]}
```

Before you call it, read the lines with `query_product_lines` to check which lines go, children
included, and how many ASINs they hold (`boundAsinCount`, `validAsinCount`).

### Lines that still have valid ASINs cannot be deleted

The product center refuses the delete (code 180008) when any affected line, children included,
still has valid ASINs, and nothing is deleted. "Valid" means the ASIN still exists in the line's
shops, and it is **not limited to the ASINs you may manage**. So:

1. Tell the user which lines hold valid ASINs (`validAsinCount` per line from
   `query_product_lines`).
2. Clear those ASINs first with `manage_product_line_asins` `action=clear` (it clears the ASINs you
   have permission for), or ask someone who has permission for the rest.
3. Run `delete_product_lines` again. If it is still refused, the remaining ASINs are ones the user
   has no permission to manage - say so, do not loop.

### Result

```json
{"status":"success","deletedIds":["68505","68600"]}
```

`deletedIds` lists the lines you named that were deleted, **not** the children that went with
them. `status: partial_success` with `missingIds` means some ids did not exist and were ignored;
if none of the ids exists the call fails with nothing deleted. A delete is irreversible. The
product center runs it in three steps without one transaction, so after an `ambiguous_write` or a
failure, read the lines again with `query_product_lines` before deciding whether to retry.

## Errors worth knowing

| Code | Meaning | What to do |
|---|---|---|
| 154004 | a shop is outside the scope, or a line's shops are not all in your scope | pick shops that are authorized and SP-API authorized; nothing is cut down silently |
| 154004 with "has no associated profile" and the line id | a product line with no associated shop cannot be changed through MCP (edit, delete, clear, add, remove, replace, creating a child under it, moving a child to it); a batch is refused whole | nothing changed; tell the user this line cannot be modified through MCP |
| 180001 | name already used | choose another name |
| 180003 | the parent already has 1000 children | also hit when renaming one of them |
| 180004 / 180005 | the parent does not exist, or is itself a child | use a top-level line as the parent |
| 180006 | no such product line in this tenant | find ids with `query_product_lines` |
| 180007 | the level would change | not possible |
| 180008 | delete refused, valid ASINs remain | see above |
| 180009 | the parent has ASINs attached, so it cannot get children | clear its ASINs first |
| 154001 | a parameter was rejected, the reason is quoted | fix it |

A timeout, a connection drop or a 5xx on a write is **`ambiguous_write`**: the change may have been
applied. Read the current state with `query_product_lines` before any retry.
