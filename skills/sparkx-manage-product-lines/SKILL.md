---
name: sparkx-manage-product-lines
description: >-
  Read, create, edit and delete Amazon SA product lines - the two-level tree on the Product Lines
  page - and manage the ASINs on them. query_product_lines: list lines with children, ASIN counts,
  creator and updater; page the children; list a line's ASINs; find the lines of given ASINs.
  save_product_lines: create a top-level or child line, rename, change shops, move a child.
  delete_product_lines: children go with their parent. manage_product_line_asins: add, remove,
  replace or clear the ASINs of a line. Writes run at once and cannot be undone. Use when the user asks which product lines exist, what is in one, who
  changed it, which lines an ASIN is in, or wants to create, rename, move, delete or fill one -
  “有哪些产品线”, “这个产品线下面有哪些 ASIN”, “谁创建 / 修改了这个产品线”, “新建 / 重命名 /
  删除产品线”, “往产品线加 / 移除 / 替换 / 清空 ASIN”. A product line is not a label (use
  sparkx-manage-sa-labels) and performance by product line is read with get_ads_perf
  (sparkx-query-ads-performance), not here.
metadata:
  version: 1.0.1
---

# Product Lines

A product line groups ASINs under a name. It has **two levels only**: a top-level (parent) line
and its child lines. **ASINs hang on a line that has no children** - a child line, or a top-level
line that has no child yet. A top-level line that has children holds no ASINs itself.

Four tools, all behind the **`amazon_sa_label:write`** scope - the label scope, **even for
reading**: `query_product_lines` reads, `save_product_lines` creates and edits,
`delete_product_lines` deletes, `manage_product_line_asins` adds, removes, replaces and clears the
ASINs of a line. There is no read-only product line scope, so "I cannot find the
tool" usually means the token lacks that scope rather than the feature being off.

Call `get_user_authorized_context` first. Its `capabilities` lists the tools **this connection
can actually see**; if the tool you need is not in it, say so instead of calling it.

## Which shops are covered

Product lines belong to shops, and the page only shows shops that have **SP-API authorized**
(Sponsored). The tool follows the same rule:

- **Without `profileIds`**, the **product center** picks the default scope: the shops in your
  token's authorization that are also in your Sponsored shop list and have SP-API authorized. There
  is no cap on how many shops that is; the 200-shop limit applies only to an explicit
  `profileIds`. On `query_product_lines` `action=list` and `children`,
  `meta.effectiveProfileIds` tells you which shops were actually used - quote it when you say "all
  product lines". The other reads do not return the shops they used.
- **With `profileIds`** (1-200 authorized shop ids, each a decimal string), exactly those shops are used. A shop outside
  your token's authorization, or one without SP-API authorization, is refused as
  `profile_out_of_range`. Nothing is **silently dropped**, so a refusal is never "this shop has no
  product lines".
- **Every call is bound to your token's shops.** Product lines are looked up by id, but a line
  whose shops (a child uses its parent's) are not all inside your token's authorization and
  SP-API authorized shops is refused as `profile_out_of_range`, whatever id you pass. A token with
  no authorized shop cannot use these tools.
- **`action=list` shows only lines you may see in full.** A top-level line that is also bound to
  a shop outside your token's authorization (or without SP-API authorization) is left out, as in
  `by_asins`; `meta.total`, the paging and each line's `profileIds` count only the lines shown.
  A line you cannot see here cannot be read, edited or deleted by its id either.
- A product line can span several shops, and counts are computed for the shops of **this call**:
  the same line can report different counts under a different `profileIds`.
- **`save_product_lines` never defaults the shops.** It takes `profileIds` only for a top-level
  line, and a shop outside your token's authorization is refused, not dropped.
  `manage_product_line_asins` takes `profileIds` only with `asinType=parent` on `remove`, to choose
  the shops in which parent ASINs expand; without it that expansion uses the default scope above.
  With child ASINs `profileIds` is refused.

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

## The four read actions

| Need | Request |
|---|---|
| List top-level product lines, each with up to 200 children | `action=list` (the default); optional `name` (contains), `sortKey`, `orderBy`, `page`, `pageSize` |
| Page the children of one top-level line | `action=children` with `productLineId` = the top-level line's id |
| ASINs under a product line | `action=asins` with `productLineId` = a line with no children |
| Which product lines hold given ASINs | `action=by_asins` with `asins`; `asinType` is `child` (default) or `parent` |

Details, response shape and examples are in [`references/queries.md`](references/queries.md).

**Ids.** Every product line id and every user id in a response is a **decimal string**, even
though `get_entity_metadata` prints product line ids as JSON numbers. As input, every product
line id (`productLineId`, `productLineIds`, `parentId`) is a **decimal string**, so write an id read
from the `productLines` of an ASIN row as a string, for example `"68505"`. Shop ids (`profileIds`) are decimal strings too, as input and in every
response, for example `"1234567890123456789"`; a JSON number is refused.

**Counts mean two different things.** `boundAsinCount` is every ASIN bound to the line, whether
or not it is still a valid product. `validAsinCount` keeps only ASINs that exist in the shops of
this call **and** that you may see under ASIN permissions. They differ often, so never present
one as "the ASIN count" without naming which. A top-level line's `validAsinCount` de-duplicates
across its children, so it is **not** the sum of the children's.

**Creator and updater** come as `{id, name}`. `name` is `email(display name)` and is left out when
the user service cannot resolve it - report the id then, never an invented name. A line with no
recorded creator or updater simply has no such object.

## Writing product lines

| Need | Tool and request |
|---|---|
| New top-level line | `save_product_lines` `action=create`, `name`, `profileIds` (1-200 authorized shops) |
| New child line | `save_product_lines` `action=create`, `name`, `parentId` = the top-level line. No `profileIds`: a child follows its parent's shops |
| Rename, change shops, move a child | `save_product_lines` `action=update`, `productLineId`, `name`, `parentId` (`"0"` for a top-level line), optional `profileIds` = the full new shop set of a top-level line |
| Delete | `delete_product_lines` with `productLineIds` (1-1000); a top-level line takes its children with it |
| Add, remove, replace or clear the ASINs of a line | `manage_product_line_asins`, see the next section |

**Writes run at once and cannot be undone.** There is no preview and no confirmation token: the
call you make is the change, and the user's request is the instruction, so do not ask for a second
confirmation. Check the ids, shops and ASINs against what was asked before you call, and read them
with `query_product_lines` when unsure. Data is lost by an update that drops shops from a top-level
line or moves a child to a parent lacking its shops (the ASINs bound under those shops are deleted
too), every delete, and `remove`, `replace` and `clear` of ASINs. Creating a line and `add` lose
nothing. After the call, report exactly what changed.

**A delete is refused while a line still has valid ASINs** (code 180008). The call fails with the
reason and nothing is deleted: read which lines hold ASINs with `query_product_lines`, tell the
user, and clear them first with `manage_product_line_asins` `action=clear`.

**Read the result back.** These tools attach no read-back action; confirm the outcome with
`query_product_lines`. A create or update that fails while linking shops (code 180013) is rolled
back by the product center, so nothing should have been saved; read first, then retry. A timeout or a 5xx on a write is `ambiguous_write` - the change may have
happened, so read before retrying.

The rules and the errors are in [`references/writes.md`](references/writes.md).

## Managing the ASINs of a line

| Need | `manage_product_line_asins` request |
|---|---|
| Add ASINs to lines, keeping what is there | `action=add`, `productLineIds` (1-50), `asins` (1-2000), optional `asinType` |
| Take ASINs out of lines | `action=remove`, `productLineIds` (1-50), `asins` (1-2000), optional `asinType`, `profileIds` only with `PARENT` |
| Make a line hold exactly these ASINs | `action=replace`, `productLineId`, `asins` (the full set; `[]` empties it) |
| Empty lines of their ASINs | `action=clear`, `productLineIds` (1-1000) |

- **Only a line without children holds ASINs.** For `add` (per line, `failCode` 180102), `replace`
  and `query_product_lines` `action=asins`, a top-level line that has children is refused (code
  180009 for the last two); use one of its children. `query_product_lines` `action=children`
  lists them. `remove` has no such check, and `clear` empties a top-level line together with its
  children.
- **ASINs are case-insensitive** and the product center upper-cases and de-duplicates them. A
  malformed ASIN rejects the whole call.
- **`add` never removes anything and reports per ASIN.** For each line the result lists
  `addedAsins`, `existingAsins` (already there) and `exceedLimitAsins` (an ASIN can belong to at
  most 50 lines); `invalidAsins` are ASINs not in the lines' shops or without permission. A line
  that failed is `success: false` with a `failCode`. A line that already held every valid ASIN is
  not a failure: it shows `success: true` with an empty `addedAsins`, and when every line is like
  that `status` is `no_change`. `status: partial_success` means some lines really failed: retry only
  those. If every line fails the call errors. Quote these lists; never summarise them as "done".
- **`remove`, `replace` and `clear` differ.** `remove` deletes the listed ASINs from every listed
  line, but only those you have permission for; the rest are kept and counted in
  `noPermissionRelationCount` (`status: partial_success`, or `no_change` when none was removed). `replace` makes the line hold exactly the submitted set
  among the ASINs you may see: it adds the missing ones and **deletes the rest**, and `asins=[]`
  **empties the line**. `clear` empties whole lines, children of a top-level line included, but
  only the ASINs you have permission for.
- **`replace` is all or nothing.** One invalid ASIN, or one that would pass 50 lines, refuses the
  whole call. Submit the complete set you intend: everything not listed is removed.
- **Say when nothing happened.** `status: no_change` means no binding was added, removed or
  cleared: for `add`, every line already held the ASINs.

Details, result shapes and errors are in [`references/asins.md`](references/asins.md).

## What this skill does not do

- **No performance by product line.** `get_ads_perf` filters and groups on `productLine.*`
  fields; start from [sparkx-query-ads-performance](../sparkx-query-ads-performance/SKILL.md).
  One ASIN in several product lines appears once per line when grouped by product line.
- **Not a label.** A label is a tag attached to campaigns, keywords or ASINs
  ([sparkx-manage-sa-labels](../sparkx-manage-sa-labels/SKILL.md)); a product line is a named
  group of ASINs with its own tree and shop binding.
- **No "other" bucket.** The page can show a virtual "Other" node; this tool never returns it.
  ASINs that sit in no product line are simply absent (`by_asins` lists them as `unmatchedAsins`).
- **No per-shop lookup for a child ASIN.** `by_asins` with child ASINs takes no `profileIds` and
  answers across every shop in your scope. "Which product line is this ASIN in, in shop X" is
  `get_entity_metadata` `entity: asin` with that shop
  ([sparkx-query-entity-metadata](../sparkx-query-entity-metadata/SKILL.md)); that tool needs
  `amazon_sa_ads_configuration:read`, not the label scope.
- **`by_asins` can omit lines you may not see.** Lines whose shops are not all in your authorization
  scope are left out, counted in `filteredOutLineCount` and explained in `meta.hint`. Say that the
  result is incomplete when the count is above zero.

## Reading answers correctly

- **Always report the scope.** An answer is "in these shops" (`meta.effectiveProfileIds`), not
  "in the account".
- **Do not present a page as the whole.** `meta.hasNextPage` and `meta.total` say whether more
  exist; `meta.actions` carries a ready-made next-page call. Follow it, or say the list is partial.
- **An empty `asins` list is not an empty product line** when `boundAsinCount` is above zero: the
  bound ASINs may be missing from the shops of this call or hidden by ASIN permission.
- **A refusal is an answer.** Quote it; do not retry the same call with the shop or id changed
  until it passes.
