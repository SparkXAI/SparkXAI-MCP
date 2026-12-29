---
name: sparkx-sqp-insight
description: >-
  Diagnose Amazon Search Query Performance (SQP) for selected search terms or ASINs.
  Compare own and market demand, purchase share, conversion, and weekly ABA evidence;
  use ad performance and change history as context when asked. Use for SQP, market share,
  search-term drops, and launch traction, or when the user asks
  "这几个词上我拿到多少份额", "这个月销售为什么下滑",
  "订单丢在哪一步", "品牌词和通用词差多少", "新品起量了吗".
  Read-only, no execution or budget plan - 只给诊断，不出改动清单。
metadata:
  version: 1.1.0
---

# SQP Insight

Use existing read-only MCP tools only. No local execution, spreadsheet imports, or scripts.
Read [MCP queries and evidence rules](references/data-sources.md) for the request shapes.
If the reference is missing, report the incomplete installation and ask for the full Skill
directory instead of fetching files one by one or improvising the workflow.
Report in the user's language; keep tool labels, search terms, and ASINs intact.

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
| Ad spend, sales, ACOS for the same terms or ASINs | `sparkx-query-ads-performance` |
| Why one ASIN or parent ASIN underperforms | `sparkx-asin-deep-dive` |
| Search-term negatives and harvesting from ad data | `sparkx-search-term-diagnosis` |

## Start with an answer

1. Resolve one authorized store with `get_user_authorized_context`. Use the store and scope
   already provided; only ask if several authorized stores match or none can be resolved.
   SQP covers Seller profiles in US, CA, UK, DE, FR, IT, ES and JP, subject to data coverage.
2. Honor user-specified windows. Work with complete Sunday-Saturday weeks contained in
   the request; if it contains no complete week, show covering-week context only and make
   no period-change claim. Default to the last four complete weeks when no current window
   is given. Respect the 90-day cap in the reference.
3. Use the user's terms or ASINs first. For a broad audit, choose 8-10 shopper queries
   from spend-ranked ad rows; stop when the sample is sufficient. Follow the reference
   for ASIN-like values, at most three pages, and the recent-spend check.
4. **Read the current period first.** Reuse that result for coverage; do not make a separate
   routine probe. Pull a baseline only for a change question. Preserve a user-specified
   baseline; otherwise anchor the baseline on the first complete week actually included
   in the comparable current block. A missing trailing week can shorten that block;
   counts alone cannot identify weeks, and a gap in the middle is not a shorter continuous
   window. Use the reference to verify the week sets before making change claims. Show the
   requested, aligned, and usable periods when they differ.
5. Lead with a finding, then a short table of the returned metrics, an evidence-backed next
   check, and data gaps. Give a partial result first if it is useful. Ask a single focused
   follow-up only when missing scope or evidence would change the answer.

## Choose the evidence

- **Term or store sample:** `marketSearchQuery` for own vs market counts, shares and rates.
  Compare like metrics on matched coverage; flagged low-sample rates are not evidence.
- **Product on a term:** `marketAsinQuery` for the requested ASINs. Compare returned rows;
  repeated market counts across ASINs are not additive.
- **ABA:** a separate weekly `marketSearchQuery` pull for the same terms when needed. Show rank
  and concentration, not search volume inferred from rank. Top-three ASINs are most clicked,
  not necessarily competitors.
- **Change or launch:** optionally confirm timing with `get_operation_log` and read matching
  scoped ad metrics with `get_ads_perf`. Report patterns, not causality. SQP includes organic
  and paid activity with a different attribution window from ads. Do not subtract ad orders
  from SQP purchases or infer revenue from SQP.

## Limits

No exhaustive store audit, merged cross-ASIN market totals, modeled lost orders, automated
opportunity ranking, or bid/budget sizing. Give human follow-up recommendations only, not
write-ready rows, executable plans or files. A separate request for a specific edit belongs to
the owning edit Skill and its own confirmation workflow. Default to a Markdown chat report.
