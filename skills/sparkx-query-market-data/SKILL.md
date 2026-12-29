---
name: sparkx-query-market-data
description: >-
  Query Amazon SQP / ABA market search-term demand, own-store share and top-3 clicked ASINs via
  get_market_search_perf, ABA rank and top-3 clicked ASINs of named terms without SQP access via
  get_aba_search_term_rank, or Sponsored Ads brand peer benchmarks (P25 / P50 / P75) via
  get_peer_benchmark. Use for named-term search volume and share, competitor click candidates,
  or whether ACOS / ROAS differs from peers. SQP is weekly; benchmarks are weekly or monthly.
  One authorized store per call. Use when the user asks for a single figure, such as
  "这个词搜索量多大", "上周的购买份额是多少",
  "同行 ROAS 中位数是多少", "这个词是谁在点".
  This skill evaluates supplied terms; it cannot discover unnamed market terms -
  必须点名词或类目，不能自己找词。 For the store's own ad metrics use sparkx-query-ads-performance;
  for campaign settings use sparkx-query-entity-metadata.
  For targeted SQP diagnosis use sparkx-sqp-insight;
  for performance and peer ranges in a specified category use sparkx-category-scorecard.
metadata:
  version: 1.1.1
---

# Query Market and Peer Data

Three read tools answering two kinds of questions. All are **single-store and outside your own
ad data** - none joins to campaigns, and **none has a daily grain**.
`get_market_search_perf` and `get_aba_search_term_rank` are weekly only; `get_peer_benchmark`
takes `WEEK` (default) or `MONTH`.

| Tool | Answers | Reference |
|---|---|---|
| `get_market_search_perf` | How big is the demand for a term, how much of it do we get, who else is taking it | [`references/sqp-aba.md`](references/sqp-aba.md) |
| `get_aba_search_term_rank` | What is the ABA rank of named terms and which three ASINs get the clicks, without SQP permission or for a Vendor profile | [`references/sqp-aba.md`](references/sqp-aba.md), "ABA without SQP" |
| `get_peer_benchmark` | Are our numbers good or bad compared with similar brands | [`references/peer-benchmark.md`](references/peer-benchmark.md) |

Call `get_user_authorized_context` first. All three tools take **exactly one** authorized profile. Its response also lists `capabilities` - the tools **this connection can actually see**; a tool missing from that list is unavailable here, so say so instead of calling it and relaying the error. Its `intentRoutes` entries are templates with `<...>` placeholders, not calls to submit as they are - unlike `meta.actions`.
For Benchmark, pass `profileId` as a decimal string (`"4404871489220462"`; a JSON number is rejected). An array of strings is accepted when every entry
is that same authorized ID. Start at `page: 1` with `pageSize` from 1 to 10,000 (default 1,000).
While `meta.hasNextPage` is true, increment only `page` to read the remaining rows.

`get_market_search_perf` and `get_aba_search_term_rank` page differently: each call returns at
most **1,000 rows** (`limit` 1 to 1,000, default 1,000; `offset`, default 0). **The first page is
not the answer.** When `data.hasNextPage` is true - `meta.truncated` is then true as well, and a
note starting with `INCOMPLETE RESULT` sits near the top of the notes - repeat the same call with
`offset` set to `data.nextOffset`, and keep going until `hasNextPage` is false, before you quote a
total, a ranking, a trend or a "top" term. Or narrow the terms and the dates so the result fits
one page. Only `offset` changes between calls. If the note says the query also hit its row cap,
even the last page is not the full result. Details in
[`references/sqp-aba.md`](references/sqp-aba.md), "Paging".

**`get_market_search_perf` and `get_peer_benchmark` sit behind their own permissions, and
neither is the ads-performance one.** A token that reads ad performance cannot necessarily read
either of these, so a permission failure here is an authorization gap, not a bad query - name the
missing one instead of retrying. A `service_unavailable` error whose text says to retry the same
request is not a permission failure: repeat the call with the same `offset`. `get_aba_search_term_rank` is the exception: it uses the
ads-performance scope and has no menu permission.

| Tool | Token scope | Menu permission |
|---|---|---|
| `get_market_search_perf` | `sqp:read` | `MCP_tool_SQP_ABA` |
| `get_aba_search_term_rank` | `amazon_sa_performance_data:read` | none |
| `get_peer_benchmark` | `benchmark:read` | `MCP_tool_benchmark` |

Each of the `sqp:read` and `benchmark:read` scopes unlocks only its own tool, and a token issued
before these scopes existed has neither - it has to be re-authorized.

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

## Pick the tool from the question, not from the data source

- "How many people search X" / "what share do we have" / "which terms should we add" /
  "who is taking the clicks" -> `get_market_search_perf`
- "What is the ABA rank of these terms" / "which ASINs get the clicks on this term", and the
  user has no SQP permission, the profile is a Vendor profile, or the terms are not in the
  store's SQP rows -> `get_aba_search_term_rank`
- "Is 30% ACOS high" / "what target should I set" / "how do we compare with the industry" /
  "did peers move too" -> `get_peer_benchmark`
- "Why did spend drop" -> usually **both**: the account tells you what changed, the market
  tells you whether it changed for everyone.

Many real questions need the account first. Find the terms, campaigns or categories worth
asking about with `get_ads_perf` / `get_entity_metadata`, then bring only those here. Pulling
the whole market and filtering afterwards is slow and runs to many pages.

## What both tools share

**Weeks run Sunday to Saturday.** On `get_market_search_perf`, `dateStart` is aligned **back**
to its Sunday and `dateEnd` **forward** to its Saturday, so the window you get is wider than the
one you asked for; `get_peer_benchmark` expands the dates to covering periods the same way, in
weeks or months depending on `timeUnit`. Say the actual window in the answer. Requested span is
at most 90 days on both.

**`get_market_search_perf` covers Seller profiles in US, CA, UK, DE, FR, IT, ES and JP only.**
Anywhere else, or a Vendor profile, has no SQP / ABA data from this tool - that is a coverage
gap, not a finding about the store. A Seller profile without a valid SP-API authorization
(not authorized, or expired) is also not supported by this tool: the first note says so, so
tell the user to authorize SP-API or pick another store instead of suggesting a different term
or date range. `get_aba_search_term_rank` covers the same eight marketplaces, accepts Seller
and Vendor profiles and needs no SP-API authorization, so use it when only ABA rank is needed.
**Coverage also depends on the tenant being onboarded for this data**:
a Seller profile in a covered marketplace with ad spend can still return zero rows. An empty
result on its own does not prove which of the two it is - the weeks, the terms or the ASINs asked
for can also come back empty - so report it as "no data returned; tenant onboarding status to be
confirmed" and name what would settle it, rather than asserting either "not onboarded" or "no
demand" (`references/sqp-aba.md`, "Coverage limits").

**ABA columns come only from weekly rows** (`aggregate: false`), on both grains; aggregated rows
carry none. On `marketAsinQuery` the same term and week repeats on every ASIN row, so its ABA
values repeat too: read them once per term and week and never sum them. The field names and the
`abaStatus` flag are in `references/sqp-aba.md`. For ABA on named
terms without SQP, use `get_aba_search_term_rank`; it returns ABA columns only, and its
`termsWithoutData` (terms ABA does not list) and `missingWeekEnds` (weeks with no ABA data) must be
relayed as "no ABA rank" and "data unavailable", never as a low rank or zero.

**There is no daily grain.** If the user asks about one day, or compares two days, say so and
answer with the week containing that day as background - do not silently present a week as if
it were the day.

**Missing periods are not filled and are not zero**, but "missing" and "filtered out" are two
different things and only one of them is worth telling the user about:

- A week genuinely absent from the data is a gap. For a market-only query the response
  **names the missing weeks for you** - read them out of the response rather than deriving
  them from the rows you got back.
- A week whose rows your own `filters` removed is **not** reported as missing, and should not
  be described as one. The data was there; your threshold excluded it.

Either way a gap is not zero demand and not zero spend, and you should not average across it.

**A result can hold three kinds of row, and they do not mean the same thing.** Say which one a
number came from rather than calling the whole response "market data":

| Row | Source | Has own-store columns |
|---|---|---|
| Main | the store's own SQP table. Market `total_*` repeats on every ASIN row, so the tool de-duplicates it **within the store** per term and week - it is not summed across your ASINs | yes |
| Main, market columns widened | a main-table row kept whole, with only its **market** columns recomputed from the cross-store table over weeks the store itself has no row for | yes - but they cover fewer weeks than the market columns beside them |
| Supplemented | the **cross-store** market table, filling terms the store's table has no row for at all | no - they stay empty, never `0` |
| `marketOnly: true` | the cross-store market table for the whole query | none are returned |

Supplementing happens on an ordinary query too, not only under `marketOnly` - but only when you
gave exact terms, did not pass `asins`, are not querying by ASIN, and every metric filter is a
market metric. With an own-brand or share filter in play it is skipped on purpose: a missing
main-table row might just mean your filter excluded it, and filling it would read as "the store
never ran this term". The response reports how many rows were filled and how many had weeks
extended - relay that instead of presenting the set as uniform.

Widening the market columns of a main row happens only on `aggregate: true`, and only when no
metric filter is set. On such a row `marketWeekCount` is larger than `weekCount`, so the
own-over-market ratio is **not** a share for one period and understates the real share - check
the two before quoting one. Details in [`references/sqp-aba.md`](references/sqp-aba.md).

**Nothing here joins to your ad data.** Pull each side separately and put them together in the
answer. Two traps that follow:

- SQP purchases and ad orders use **different attribution** (24 hours vs 7 / 14 days). Never
  subtract one from the other to derive organic sales.
- Market click-through rate, the store's own ASIN click-through rate and the ad click-through
  rate have **three different denominators**. Never compare them as if they were the same
  number. Details in [`references/sqp-aba.md`](references/sqp-aba.md).

## What the tools already do for you

Do not redo these in post-processing - doing them twice is the failure mode.

| Already done | So |
|---|---|
| ABA click / conversion share is converted to 0-100 | Do not multiply by 100 again |
| ACOS percentiles are derived from reversed ROAS percentiles | Do not invert them yourself; P25 is already the good end |
| Week alignment, de-duplication of market totals, rate recomputation when aggregating | Just read the numbers - but know which de-duplication you got, see below |
| Low-sample flagging | Read the `*LowSample` flags instead of applying your own thresholds |

Both tools return a `meta.hint` carrying the rules that apply to that specific response. Read
it and carry its restrictions into the answer.

## Say what the numbers cannot support

These are the claims that go wrong most often:

1. **"No data" is not "no demand" and not "zero".** Market rows can be missing because the
   term is not in the table, the brand has no peer group, the period has no default category
   node, or the store never ran that term. The response distinguishes these - relay which one.
2. **A low-sample rate is not a finding.** When `*LowSample` is true the rate is still
   returned, but do not rank by it, pick terms with it, or call performance good or bad on it.
3. **Peer benchmarks are per brand, not per category**, and there is no campaign-level
   benchmark. See the Benchmark reference before judging a single campaign - the default
   answer there is "do not use it".
4. **Share here is share of a search term**, not share of voice on a placement. If the user
   asked about share of voice, say which one you are giving them.
5. **The term list is capped.** SQP keeps at most 100 search terms per ASIN per week, so any
   "all our terms" list is really "the top 100 per ASIN" - say so when listing.

## Before answering

1. State the actual aligned week window and any missing weeks.
2. Say which rows are market-only, which carry own-store data, and which are low-sample.
3. When you used peer data, say the brand, the category level, the ad product and the goal -
   those four decide which peer group the numbers came from.
4. Keep ad data and market data visibly separate in the answer; do not present a combined
   figure that no single source produced.
