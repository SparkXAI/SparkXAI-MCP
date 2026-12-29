---
name: sparkx-category-scorecard
description: >-
  Compare advertising performance and available brand peer ranges for one specified
  Amazon category or a confirmed set of ASINs. For a broad store request, start with
  the advertised products and propose a scope. Use when the user asks
  "我们这个类目跟同行比怎么样", "保健品的 ROAS 算好吗",
  "Collagen 的 ACOS 目标设多少合理", "这个类目表现到底好不好".
  Read-only; no whole-store category ranking, budget allocation, or advertising edit -
  不出预算清单，也不改账户。
metadata:
  version: 1.1.0
---

# Category Scorecard

Use existing read-only MCP tools only. No scripts, local execution, or spreadsheet imports.
Use [the MCP data contract](references/data-contract.md) for scoped query shapes and fallbacks.
If the reference is missing, report the incomplete installation and ask for the full Skill
directory instead of fetching files one by one or improvising category scores.
Default to a short Markdown report in the user's language.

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

<!-- shared:run-cost -->
## Before a wide run: say what it costs, and ask for the scope

This skill can read a whole store, which on a large account is the difference between an answer
and a run that burns the user's model budget. **How big the run is, is the user's call - never a
default this skill picks.**

**Ask once, with the other opening questions, before the first bulk pull.** Rank candidates by
spend first so the options carry real numbers, then ask in one line:

> {N} campaigns / {M} ASINs are in scope - all of it is roughly {K} tool calls. The top {n}
> carry {p}% of the spend, the top {n2} carry {p2}%. Run all of it, one of those, or a set
> you name?

Show the shape of the spend rather than a threshold of your own: the user picks the line, and
no cut-off is invented here.

**Get the denominator right, or say you could not.** A page is at most 500 rows, so on a large
store the first page is not the store. Take the total for the same scope and period from one
aggregate call and use that as the denominator, then page the ranking in a stable order until
the coverage you are quoting is actually reached. If you cannot get there, quote the coverage
you did reach over the rows you saw - never present 80% of one page as 80% of the store.

**Nobody to answer** - a scheduled or unattended run - is not permission to read everything, and
it is the one place this skill does pick a line, because no one can be asked. Take the entities
that carry the **first 80% of spend**, and say so in the **first lines** of the output: scope not
confirmed, this run covers X% of spend over N of M entities, these parts were not looked at.
An unconfirmed scope must never read as a complete picture. 80% is a convention, not a measured
optimum - it is registered as an unvalidated threshold.

**It is also the lowest-priority rule here.** A scope the user gave wins; so does a scope already
confirmed in a hand-over file - a prep change log, a restore plan - which is reused as it stands and
**never narrowed on this skill's own initiative**. The 80% fallback is for read-only analysis with no
scope of its own. It never trims a restore list, never decides which writes happen, and never
shrinks a set someone already confirmed.

**Totals are not what gets narrowed.** Store and account totals stay store-wide, from one
aggregate call; a report whose totals move with the scope is wrong. The scope decides only which
entities get examined one by one. Either way, the report says what the run covered and what it left out.

**A step this skill says must see every row still sees every row.** Where its own rules reject a
pre-screen - a ranking that filters nothing in practice, a count, a total - that step is outside
the scope question; narrow the rest around it.

Four habits that cost nothing:

- **Pull once per question, reuse it** - **within one analysis pass**, for history that cannot have
  changed since you read it. Never reuse a snapshot where the point is what is true *now*:
  monitoring the live window, the stale check before a write, the read-back after one, a resumed
  step and an undo all re-read, every time, however recently the same window was pulled.
- **Never loop a tool that takes a list.** One call with 200 ids, not 200 calls.
- **Say each thing once.** Advice that is identical for every campaign in a group belongs to the
  group, said once - repeating it per entity is the largest avoidable part of the output.
- **Going past the agreed scope means coming back.** Say what is missing and what it would take;
  never quietly widen it.
<!-- /shared:run-cost -->

## Not this skill? Go here

| The user asks | Go to |
|---|---|
| Raw SQP / ABA rows or brand peer benchmarks | `sparkx-query-market-data` |
| Which products have a problem across the catalogue | `sparkx-product-diagnosis` |
| Why one ASIN or parent ASIN underperforms | `sparkx-asin-deep-dive` |
| SQP demand and share for one term or ASIN | `sparkx-sqp-insight` |

## Start with what can be verified

1. Resolve one authorized store with `get_user_authorized_context`. Reuse any confirmed
   category or ASIN scope. If the request is broad ("look at this store", "show all ASINs"),
   start with [store discovery](references/data-contract.md#store-discovery-before-category-selection):
   show spend-ranked products and candidate product groups, then ask at most one question
   if choosing a group would help. If the user explicitly requests a catalog inventory, follow
   the separate catalog path in the reference; do not substitute the paid-ASIN overview.
   Do not call either overview a category scorecard until the category scope is verified.
2. If the ASIN scope is confirmed, query aggregate ad performance for it with `get_ads_perf`;
   use the requested dates within the tool limit, or the last 14 complete store-local days
   if none were given. For a request over 90 days, report a dated, clearly partial subperiod
   as described in the reference. Show spend, ad sales, and ACOS where
   available, with period and currency. If only part is confirmed, show that subset as such.
   If no scope can be confirmed, show what was verifiable (for example, matching peer data
   or which ASINs need confirmation), then ask one targeted question. Never label store
   or campaign totals as category performance. Do not start with a budget questionnaire.
3. Get a matching brand peer row with `get_peer_benchmark` when a browse node can be verified.
   Give P25/P50/P75 with the node/level, brand, ad type, goal, and latest complete returned
   period. Show the brand's own benchmark value next to its matched peer range; keep local
   ASIN-scope ad metrics separate when their coverage differs. No valid match: finish the
   self-performance report and explain the gap. If useful, a default-node row may be shown
   separately as brand peer background, using the row's own brand value and peer range.
   Show which complete weeks were expected, which were returned and usable, and which are
   missing. Do not treat background data or an available subperiod as full-period evidence.
4. Only if relevant, check a few named campaigns for budget usage or recent budget changes,
   or check inventory signals for named products. Their evidence is separate from the
   category totals. Report data gaps and suggest what a human should verify next.

## Quadrant placement, only when both axes are verified

Offer the 2-by-2 only when **both** coordinates rest on verified data, and only when the
request is about what to do rather than what the numbers are. Otherwise name the axis that is
missing and stop there. An unverified placement is the failure this gate exists for: a
confident-looking verdict resting on an Unknown bucket or an account-level peer row.

The quadrant is the only part that needs `sqp:read` and the `MCP_tool_SQP_ABA` permission.
**Missing it skips the quadrant and nothing else** - own performance and any usable peer range
are delivered as normal, and the report says the market axis was not accessible, which is a
permission gap rather than a finding about demand. The same applies where SQP has no coverage:
Vendor profiles and marketplaces outside US, CA, UK, DE, FR, IT, ES and JP have no market axis
at all.

- **x - shoppers buy vs market:** own purchases per click over the market's, from a
  `marketAsinQuery` pull for the confirmed ASINs over the same complete weeks (see the
  reference). Needs the confirmed ASIN scope; a category guess does not qualify. Line at 0.80x.
- **y - ads vs peers:** the brand's value against the peers' median within one matched row,
  from a peer benchmark on a **verified** browse node. Account-level rows, default-node rows,
  and nodes inferred from a BSR label or a product title do not qualify. **The goal picks the
  metric** - conversion reads ROAS, consideration reads cost per click, awareness reads CPM -
  so the comparison is decided before the row is read, never chosen from whichever number in
  that row favours a conclusion. **Each metric has its own direction, and the axis is "at or
  better than the median" either way:** ROAS at or above the peers' median qualifies, cost per
  click and CPM at or below it qualify. Say which metric and which direction is being read,
  and never let a cost metric's "lower" be read as the losing side.

|  | Ads at or better than peers' median | Ads worse than peers' median |
|---|---|---|
| **Buy >= 0.80x the market** | Scale | Fix ad cost |
| **Buy < 0.80x the market** | Fix listing | Fix first |

**The two axes must describe the same thing before they can be combined.** Align them first:
the same complete weeks, and the same brand and node as the confirmed ASIN scope. Two axes that
each have data are not a quadrant - an x built on four weeks of two products against a y built
on one week of the brand's whole category would still land on `Scale` while describing two
different businesses. **When they cannot be aligned, show the two readings side by side with
their own periods and scopes, and attach no quadrant label.** There is no indicative placement.

Give both coordinates, the weeks each covers, and the node the peer row came from. One scope is
one point: say which quadrant it sits in and why; do not draw a chart of a single bubble. The
placement reads two numbers - it is not an instruction and never authorizes a budget change,
a bid change or any edit.

## Report

- **Category and scope:** store, dates, confirmed ASINs or count, and mapping gaps.
  In discovery mode, label store totals, sampled products, and candidate groups separately;
  use "read N unique ASINs" unless catalog completeness is established.
- **Own performance:** returned metrics and optional leading ASINs within that scope.
- **Peer comparison:** matched range and own benchmark metric, or why peers are not comparable.
  Label default-node comparisons as brand background with their own scope and dates.
- **Quadrant:** only if both axes were verified - the quadrant, both coordinates and their
  weeks. Otherwise one line naming the axis that could not be verified.
- **Next check:** up to three evidence-backed observations or follow-ups. A brand peer gap
  is not a diagnosis of one campaign; a low product ACOS is not a reason on its own to raise
  budget. Check the relevant ad setup, sales sample, stock, or scope before recommending
  further investigation. Ask no question if the available evidence answers the request.

Do not provide a whole-store ranking, inferred category map, an unverified or multi-category
2-by-2, budget allocation, projected TACOS, proposed execution amounts, or a write-ready
change list. This Skill never writes and does not request confirmation to execute. Use the owning edit Skill only for a
separate, explicitly specified edit request.
