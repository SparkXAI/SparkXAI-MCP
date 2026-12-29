---
name: sparkx-manage-sa-labels
description: >-
  Create, read, edit and delete Amazon SA labels, and manage what they are attached to. Covers
  query_labels, query_label_resources, save_labels, delete_labels and manage_label_resources:
  browse or search labels, find one by name, read its permissions, rules and schedule, create
  manual / rule / automatic labels, rename them, change shops, visibility or owner, move child
  labels, and add, remove or replace campaign, keyword and ASIN associations. Use when the user
  wants to organise campaigns, keywords or products under a label, asks which labels exist or
  what is in one, or asks which labels a campaign, keyword or ASIN carries - “给这批活动打个标”,
  “有哪些标签”, “这个标签下面都有什么”, “这个活动被打了哪些标签”,
  “按活动名自动生成标签”. A label is not a
  keyword list - a list is a bag of words a campaign references by id (use
  sparkx-manage-keyword-list). Labels cannot be a grouping dimension in performance queries;
  reading a label's results goes through sparkx-query-entity-metadata first.
metadata:
  version: 1.0.3
---

# Manage Amazon SA Labels

A label is a named tag bound to one or more shops. It can be attached to three kinds of thing -
**campaigns, keywords and products (ASINs)** - and labels nest **two levels only**: a root and
its direct children.

Five tools, all behind the **`amazon_sa_label:write`** scope, **including the two read ones**.
There is no read-only label scope, so "I cannot find the label tools" usually means the token
lacks that scope rather than the feature being off.

**The scope is not permission on a label.** It only decides whether the tools can be called.
Each label is checked again on its own, and the read and write gates differ:

| | Read, through the label tools | Write |
|---|---|---|
| the label's own permission | must be readable | must be **writable** - otherwise `403 Write permission is required for label <id>` |
| the label's shops | **any** of them within your authorized shops is enough | **every** shop the label belongs to must be covered |

So a label you can see through one shop is not necessarily one you can edit: pass all of its
shops, and expect a refusal when the label's own permission does not grant you write. Writable
means `ADMIN_PERMISSION` or `WRITE_PERMISSION` on that label, which a collaborative label can
perfectly well give you - "someone else created it" is not the test. Listing a label never
implies you may delete it.

**A label you cannot reach at all comes back as `403` with `errorCode: LABEL_NOT_VISIBLE`**, and
a fixed message: `Label is unavailable in the requested scope. Use query_labels with action=search
to find a label you can access in the selected shops.` Do what it says - search within the shops
the user actually selected - rather than retrying the same id. It is a scope answer, not proof
the label was deleted.

**On a write, the same 403 can also mean the label is visible but not fully in scope.** If a
write returns `LABEL_NOT_VISIBLE` for a label you just read, resend it once with all of the
user's authorized `profileIds` from `get_user_authorized_context`. If it is still refused, the
label also belongs to a shop this token cannot reach, and it cannot be changed through MCP:
tell the user to re-authorize with that shop or make the change in the platform. Do not keep
retrying.

**The `campaignLabel` / `keywordLabel` filter on `get_entity_metadata` uses the stricter rule.**
It is a read, but it checks the label the way a write does: **every** shop the label belongs to
must be inside your authorized shops, or the call is refused. A label you can list through the
label tools can still be unusable as a metadata filter.

| Tool | Does | Writes |
|---|---|---|
| `query_labels` | `search` (default), `find_by_name`, `detail`, `auto_names` | no |
| `query_label_resources` | what is attached to a label (`items` / `count`), or which labels a resource carries | no |
| `save_labels` | `create`, `update`, `move` | yes |
| `manage_label_resources` | `add`, `remove`, `update` associations | yes |
| `delete_labels` | delete 1-20 labels with their children and associations | yes |

Call `get_user_authorized_context` first. Its response also lists `capabilities` - the tools **this connection can actually see**; a tool missing from that list is unavailable here, so say so instead of calling it and relaying the error. Its `intentRoutes` entries are templates with `<...>` placeholders, not calls to submit as they are - unlike `meta.actions`. `profileIds` is 1-200 positive authorized ids on every
tool; an unauthorized id is rejected (`profileIds must contain 1 to 200 positive authorized
profile IDs`).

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

## What this skill does not do

- **No performance by label.** `get_ads_perf` has no label dimension at all - you cannot
  `select` or group by one. "How did the campaigns under this label do" is three steps:

  1. `query_labels` for the label id.
  2. `get_entity_metadata`, `entity: campaign`, `filters.campaignLabel`, and a `select` that
     **includes `amazonCampaignId`**. That call has its own limits - page size 200, a two-key
     ordering whitelist, and a skipped metadata lookup - see
     [sparkx-query-entity-metadata](../sparkx-query-entity-metadata/SKILL.md).
  3. `get_ads_perf` filtered to those campaigns.

  **Step 3 needs the other id.** Metadata rows carry the internal `campaignId`; `get_ads_perf`'s
  `campaign.campaignId_` is the **Amazon** id. Passing the internal one is a valid filter that
  matches nothing, so you get **0 rows and no error** - which reads like "the label has no
  campaigns". Take `amazonCampaignId` from step 2. The reverse direction wants the opposite:
  `query_label_resources` `campaigns` takes the **internal** id, so when the user only has an
  Amazon id, filter metadata on `amazonCampaignId` and read the internal one off the row.

  **If step 2 returns no campaigns, stop and say so.** Never drop the label filter and report
  whole-store performance as if it were the label's.
- **Not a keyword list.** A keyword list is a reusable bag of words referenced by id from a
  campaign or managed group; a label is a tag attached to objects that already exist. "Build me
  a list of these words" is [sparkx-manage-keyword-list](../sparkx-manage-keyword-list/SKILL.md).
- **Not a product line.** A product line is a named, two-level group of ASINs with its own tree
  and shop binding (the Product Lines page); a label is a tag. Listing, creating, editing or
  deleting product lines, and managing the ASINs on them, is
  [sparkx-manage-product-lines](../sparkx-manage-product-lines/SKILL.md). Those tools use the same
  `amazon_sa_label:write` scope as the label tools.
- **No editing of the labelled object.** Attaching a label never changes a campaign, keyword or
  ASIN. Bids, budgets and states stay with [sparkx-edit-ads](../sparkx-edit-ads/SKILL.md).

## Three kinds of label

| `labelType` | What attaches resources | Created with |
|---|---|---|
| `MANUAL` | you do, by calling `manage_label_resources` | `create.labelType` omitted or `MANUAL` |
| `RULE` | a saved rule re-evaluated by the platform | `create.labelType=RULE` + `create.rules` |
| `AUTO` | the platform extracts names out of campaign names on a schedule | `create.labelType=AUTO` + `create.autoAssociation` + `explicitAutomaticRequest=true` |

**Default to `MANUAL`.** Choose `RULE` or `AUTO` only when the user asks for it in so many
words - both keep changing the label's contents after you walk away.

A fourth value, `NORMAL_RULE`, is not something you create: it describes a label that ended up
with **both** manual associations and an enabled rule. It matters only when filtering, and the
filter is not a partition - see `references/queries.md`.

## Permissions

`PRIVATE`, `PUBLIC_READ`, `PUBLIC_COLLABORATIVE`, set on create and changeable on update.
Changing permission or ownership needs administrator rights on the **root** label and **affects
its children**. So does changing a root's shops, and moving a child can change what it is
attached to.

## Resolve shops and targets before anything else

- Labels are named, the tools take **ids**. Resolve a name with `query_labels`
  `action=find_by_name` (`filters.name`, the full name - it matches roots and children together
  and returns each child's parent name).
- **Same name in more than one place is normal.** Show the parent, the shops and the id, and ask
  which one before acting.
- A campaign reverse lookup needs the **internal** campaign id, the ad type and the authorized
  shop. Given only an Amazon campaign id or a campaign name, and ads-configuration read access,
  resolve it yourself: `get_entity_metadata`, `entity: campaign`, filtered on
  `amazonCampaignId` or `campaignName`, and take the internal `campaignId` off the matched row.
  Ask the user only when that resolves to more than one campaign, to none, or when you cannot
  read metadata at all - the rest of this skill never needs that permission.
- Read [`references/queries.md`](references/queries.md) for filters, paging and the two lookup
  directions.

## Writing

Read [`references/writes.md`](references/writes.md) before any write. The rules that bite:

- **No preview, no confirmation token.** Unlike `batch_update_ads`, these tools validate and
  then execute. Confirm with the user in conversation before calling, especially for
  `delete_labels`, which also removes direct children, their associations, and disables related
  automatic schedules.
- **An operation that would touch more than 200 labels is refused outright** - `Operation
  affects more than 200 labels; narrow the selection` / `Too many affected children; narrow the
  operation to at most 200 labels`. Nothing is written. This is a hard limit, not a warning, and
  it counts affected descendants, not the ids you passed.
- **An `AUTO` label can never be a parent** - `Cannot create or move a child under an AUTO
  label, even when it is disabled.` Turning its schedule off does not make it a valid
  destination, so check the intended parent's `labelType` with `query_labels` `action=detail`
  before creating a child or moving one.
- **Manual creation returns no ids.** Look the label up by name, parent and shops before you act
  on it.
- **`AUTO` and `RULE` submission is not completion.** The scheduled or background association
  work finishes later; do not report the label as populated.
- **Read back after a partial or unknown result.** Report done, rejected and unverified
  separately, keep the returned reason and request id, and answer in the user's language.

## Not verified against a live server

This skill was written from the server source on `pre`; the label tools are not on the released
server yet and none of the behaviour below was exercised against a live tenant. Every limit and
message quoted here comes from the code. Where the code and the tool description disagree, this
skill follows the code and says so.
