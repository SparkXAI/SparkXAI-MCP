# Output: Four Modes, One Data Source

## The four modes

Every mode reads the **same** `scored.json`. Nothing downstream re-queries MCP or re-grades, so two
deliverables produced from one audit can never disagree with each other.

| Mode | Trigger | Produces | Reads |
|---|---|---|---|
| **Default** | any audit request | the chat answer below | `scored.json` |
| **Mode A** | 出 Excel / 要表格 / export | the workbook (sheets 1-3, plus sheet 4 when non-empty), **nothing else** | `scored.json` |
| **Mode B** | 出复盘文档 / 分析共性问题 | the recap document, **nothing else** | `scored.json` |
| **Mode C** | 出 HTML / 要一份能直接发给客户的报告 | one self-contained `.html` page, **nothing else** | `scored.json` |

**Default is a chat answer.** Do not produce files unless asked. Most audits end here — the operator
wants to know which groups are broken and what to change, not to open a spreadsheet. Offer files in
one line at the end; never generate one speculatively.

**Mode A, Mode B and Mode C are separate deliverables, not parts of one run.** Asking for the
Excel does not also produce the recap or the page, and so on for each pair. This is what keeps a single request cheap.

**Define 不符合AI托管逻辑 wherever it is counted.** It is not a bad grade: it means both periods'
ACOS were unavailable, so no judgement is possible. A reader who meets the label without the
definition will read it as a worse version of 差. One clause is enough — 「两期 ACOS 都算不出来，
属于无法判断，不是表现差」.

**Both modes require `scored.json`.** If it is not available in the session:

1. Re-run the grading (steps 1-4) to regenerate it, then produce the file.
2. **Never reconstruct numbers from the earlier chat answer.** That answer was abridged by the
   sizing rules below; rebuilding a workbook from it silently drops rows and invents totals.

State in the file which `scored.json` it came from — the criteria name, version and the audit period
are already in that file's `meta`.

### `scored.json` keeps the names

`scored.json` is a **session artifact**, not something that ships. It is written to a working
directory, never into this package and never into version control. So it keeps every field a later
deliverable might need — including group names, campaign names and profile ids.

Do not de-identify it. De-identification applies to what goes *into the skill* (templates, examples,
fixtures, anything under `references/`), which is a different act at a different moment.

The failure this prevents: grading a period, redacting names out of the persisted result to keep the
repository clean, and then being asked for the Excel a day later. The grades survive, the names do
not, and the only way back is to re-query MCP — which needs that account still connected. If it
isn't, the deliverable is a list of ids.

A run that cannot re-query is the normal case, not the edge case.

## The grade is on a campaign, not on a group

**The grade is on a campaign. A managed group never receives one.** Every rated campaign gets one
band; a group gets a *distribution* of its campaigns' bands (`grade_mix`, `poor_count`) and, on top
of that, a `disposition` and a configuration recommendation. There is no group grade anywhere in
`scored.json` and none may be invented in an answer. Say "this group has 26 campaigns graded 差",
never "this group is graded 差" -- the second reads as a verdict on the group's AI and is the
sentence that gets a customer to switch AI off.

## Conversation template

The examples are Chinese because that matches this product's primary customer base. They are
**structural illustrations, not literal text** — produce the answer in whatever language the user
asked in.

```
## AI 托管审核 · {date_start} ~ {date_end}

评级标准：{criteria_label} v{criteria_version}（{criteria_source_note}）
数据来源：{MCP | 客户导出文件}　评级活动 {rated} 条，剔除 {excluded} 条

### 评级分布（按托管目标分开）

| 托管目标 | 卓越 | 优秀 | 良好 | 一般 | 差 | 参评 |
|---|---:|---:|---:|---:|---:|---:|
| 保持订单稳定 | … | … | … | … | … | … |
| 推动增长 / 活动冲量 | … | … | … | … | … | … |

剔除原因：{reason: count, …}
{degradation_notes}

### 低花费活动（{low_spend_total} 条）

| 分类 | 条数 | 成因 |
|---|---:|---|
| 预算封顶 | … | 预算上限过低，钱花得完但放不开 |
| 花不出去 | … | {cause: count, …} |

### 需要处理的托管组（{groups_with_poor} 个）

| 托管组 | 差级活动/参评活动 | 组 ACOS | 目标 | 销售额环比 | 首要问题 |
|---|---:|---:|---:|---:|---|
| … | 12 条 / 30 条 | 40.5% | 26% | -11.8% | 目标严重超标，组内 ACOS 跨度 32pp |

**The two numbers in that column are campaign counts, not a score.** `12/30` means 12 of the group's 30 rated campaigns were graded 差. Written bare as `12/30` it reads as a score out of 30, so the header must carry the unit.

**Every column here is either an identifier or a grading input.** If a column is neither — CPC is the
one that keeps getting added — it must carry its purpose in the text, or a reader will take it for a
grading input. CPC is **not** used by any condition in `scoring.md`; it appears only as evidence for
the bid-range branch in `recommendation-rules.md`, and nowhere else.

### {group_name}

【问题】…
【拆组】…
【目标】…
【AI人格】…
【行动空间】
  按表现调价：…
  添加否定定向 / 定向暂停：…
  …
【复盘】…

（repeat per group, worst first）

### 共性问题

1. …（每条必须给出覆盖的组数和证据数字）

---
需要 Excel 明细表或 Markdown 复盘文档的话告诉我。
```

### Sizing

| Scope | What to show |
|---|---|
| ≤ 5 groups with 差 | full recommendation for every one |
| 6-15 | full recommendation for the worst 5 by `poor_count`, then a one-line summary row for the rest |
| > 15 | the table plus the worst 5, and say how many were summarised and on what ordering |

**Which groups get a full recommendation, by `scope`:**

| Group | default (`poorOnly`) | `scope=all` |
|---|---|---|
| has a 差 campaign | full six-section recommendation | full six-section recommendation |
| no 差 campaign, but `disposition.action` is 停投 or 收紧目标 | **full six-section recommendation** | full six-section recommendation |
| no 差 campaign, and `disposition.action` is **null** (not measurable) | **one line saying so** | one line saying so |
| everything else | not shown | **one line**: 处置 / 组ACOS vs 目标 / 首要问题 |

A group whose disposition could not be computed is not a group that passed. It appears with the
reason from `disposition.why` — N 条活动的花费或销售额缺值 — and gets neither 停投 nor 收紧目标,
because neither is supported.

**When `group_roas` and `group_roas_all` differ, print both and label them**: 全组 ROAS (every
campaign, the basis for 处置) and 参评活动 ROAS (the rated campaigns, the figure the grade table
reconciles with). `disposition.basis` says which population the verdict used. Printing one number
unlabelled leaves a reader checking the prescription against the grade table with two figures that
disagree and no way to tell why.

The middle row is not a `scope` option. **Disposition and grade answer different questions** -- one
asks whether the group earned its spend back, the other whether it hit its target -- and a slack
target lets a group attain its target while losing money. On one live account 12 groups with
ordinary grades, $60,320 between them, returned under a dollar per dollar. A group that is not
earning its spend back gets the full prescription under every scope.

Never truncate silently. If the answer is abridged, the sentence saying so is mandatory.

### Mandatory disclosure — comparison-period gaps

Two counts, whenever either is non-zero:

> N 条活动因对比期无匹配记录被剔除（通常是本期新建）；M 条活动的「ACOS 是否下降」或
> 「销量是否增长」因对比期缺值未计入评级。

The second is the one a reader cannot infer. Those campaigns **were** graded, with one or two terms
unassessable, so their band rests on fewer satisfied conditions than a fully compared campaign's --
without the count that reads as underperformance.

### Never merge the grade distribution across objective lines

The two objective lines do not share a band structure — their conditions differ, and a criteria file
may give them different numbers of bands (the source customer standard has no 4 on the growth line
at all). A combined figure like "优秀占比 12%" therefore measures **the account's mix of objectives**,
not its performance, and moves when someone reassigns a group's objective without anything actually
improving.

So:

- Report the distribution **per line**, as in the table above. `scored.json`'s
  `summary.grade_mix_by_line` is already shaped this way, and each band in it carries
  `campaigns`, `spend`, `sales`, `roas` and `covered` - so C3's money comes from the same object
  as the count and nothing is recomputed in the page. `roas` is the band's summed sales over its
  summed spend, never the mean of the rows' own ratios; `covered` is how many of `campaigns` had
  both figures, and it is what the ROAS is computed over - state it when the two differ.
- Never compute an account-level "达标率" as `评级>=4` across both lines. If the user asks for one
  number, give two — one per line — and say in one sentence why a single number would be misleading.
- The same applies to any ranking or sorting that mixes objectives: say which line each row is on.

This holds even when the criteria file in use has matching band counts on both lines. The bands mean
different things on each line regardless.

### Never report a pass rate, on either line

A single "达标率" -- whatever cut defines it -- is the number that gets AI switched off, and on a
real account it is not even true.

Measured on one live store (2026-12-02, 2,585 rated campaigns): the 保持订单稳定 line reads 19%
graded 差, which alarms nobody, but **34% at or above 良好** and **23% at or above 优秀**. A CSM
reporting "34% 达标" would be describing an account whose **一般 band alone holds 1,196 campaigns,
EUR 914,515 of spend, ROAS 11.19, with 99% of them earning their spend back.** The band labels on
that account do not track profitability at all, so any cut through them produces a verdict the money
contradicts. A second account reached a 20% pass rate the same way and the response was to go change
the thresholds -- which destroys the instrument, because the next period's number is then not
comparable to this one's.

So:

- **Do not compute or print a pass rate.** Not across lines, not within a line, not as
  `评级>=4`, `评级>=3`, "达标率", "优秀占比" or "健康度". If the user asks for one, give the band
  distribution and say in one sentence why a single number would misdescribe the account.
- **Thresholds are calibrated against the customer's verdict on named campaigns, never against a
  target pass rate.** `criteria-schema.md` has the procedure. Moving a threshold because the
  percentage looks bad is not calibration.

### Every band count carries its money

A band count alone is a judgement with no magnitude. Print spend and ROAS beside each one, from the
same `scored.json`:

> 一般 1,196 条｜花费 EUR 914,515｜ROAS 11.19｜其中 99% 的条目 ROAS ≥ 1

The two renderings below come from identical data. The first is the one that ends AI management;
the second is the one a customer can act on, and it is the more accurate of the two.

| | |
|---|---|
| ✗ | 达标率 34% |
| ✓ | 一般 1,196 条，ROAS 11.19，99% 的条目 ROAS ≥ 1；差 480 条，ROAS 4.96，75% 的条目 ROAS ≥ 1 |

The same applies to the 差 list specifically: **state its ROAS and the share of it at or above
ROAS 1, in the same breath as its count.** On that store the 差 band returned 4.96 and 75% of it sat
at ROAS >= 1 -- 差 meant "missed a tight target", not "the ad spend came back short", and saying so
is what keeps the finding usable instead of frightening.

**Do not call ROAS >= 1 profitable, to the customer or in the page.** It says the attributed sales
covered the ad spend; the cost of the goods and of fulfilling them is not in the ratio, and neither
is anything the ad influenced but did not get attributed. Write "ROAS >= 1" or "the ad spend came
back in attributed sales", and leave profit to the customer, who is the only one holding the other
costs.

### Disclosures that are not optional

State these inline whenever they apply — they change how the numbers should be read:

- AI-on duration judged at group level rather than campaign level (exclusion B3 degradation)
- **when the 差 share is high, whether the targets are the cause.** Report the median
  `acos_current_pp - target_acos_pp` across 差 campaigns before anything else. A median of 1-2pp
  means the band is an artefact of targets set just out of reach and the finding is about the
  targets, not the campaigns; a median in the double digits means the gap is real. On one live
  store it was **12.2pp (P25 7.3, P75 28.1)**, with only 4 of 480 campaigns within 5pp -- genuinely
  short, and the report said so. Never print a 差 share without this number beside it.
- `budget_constrained` inferred from delivery status rather than budget-active ratio
- a criteria file whose `source` is `derived` (the two non-default built-ins) — say it is a
  starting point, not a validated benchmark
- groups skipped for `targetType=4`
- `group_acos_pp` reported as `--` because group sales were zero
- any profile whose currency differs from the criteria file's `currency`

## Mode A — the Excel workbook

### Field policy

**Every column must earn its place.** The source export carried 104 columns; the audit uses 20.
A column belongs in the workbook only if it satisfies one of:

1. it identifies the row (campaign, group, store),
2. it is an **input** to the grade, so a reader can recompute that grade, or
3. it **is** the grade.

Everything else stays out. In particular: no comparison-period impressions / clicks / CTR / CPC, no
create timestamps, no creator, no tags, no portfolio. If someone needs those, they need a different
report, not a wider sheet. **Do not widen these back out** — a 104-column sheet is what made the
original workflow unusable.

### Sheet 1 — 全量评级

One row per **rated** campaign, 20 columns:

`广告活动` · `广告活动ID` · `投放状态` · `国家` · `店铺` · `托管组名称` · `托管组ID` · `托管目标` ·
`目标ACOS` · `ACOS(当前)` · `ACOS(对比)` · `ACOS差值` · `花费(当前)` · `订单数(当前)` ·
`订单数(对比)` · `订单环比-花费环比` · `销量(当前)` · `销量(对比)` · `AI成功得分` · `AI成功评级`

### Sheet 2 — 评级标准

The resolved criteria file rendered as a readable table: exclusion rules, tolerance, and both grade
tables with their thresholds. **Never a screenshot.**

### Sheet 3 — 差级活动及建议

Sheet 1's 差 rows plus the group's six-section recommendation. The recommendation repeats per
campaign within a group **by design** — the sheet is meant to be filtered and sorted. That
repetition is cheap in a file and expensive in a prompt, which is exactly why the recommendation is
generated once per group and expanded only at write time.

### Sheet 4 — 剔除与未评级 (when non-empty)

Excluded, unmanaged, ungradable and 不符合AI托管逻辑 rows, each with its reason. They must **never**
sit unmarked next to graded rows in sheet 1, and they must not simply vanish either — a reader
comparing the workbook to the platform's campaign count needs to find them.

### Acceptance checks — run these before handing the file over

| # | Check | Why |
|---|---|---|
| A1 | `rows(sheet1) == summary.rated` | Catches a partial write or a stray filter |
| A2 | `rows(sheet1) + rows(sheet4) == summary.total_rows` | Nothing silently disappeared |
| A3 | `rows(sheet3) == sum(poor_count)` over all groups | Sheet 3 is exactly sheet 1's 差 rows |
| A4 | Every `广告活动ID` is stored as **text** | Long numeric ids otherwise render in scientific notation or lose trailing digits; Excel-path ids must also have `​` stripped |
| A5 | Pick 3 rows at random and recompute their grade using **sheet 2 only** | This is the whole point of sheet 2; if it cannot be done, the sheet is wrong |
| A6 | `ACOS差值 == ACOS(当前) - 目标ACOS`, both in pp | Catches the decimal-vs-percentage scale trap |
| A7 | Ratio columns are values, not formulas referencing other sheets | The file must survive being re-saved, filtered and mailed |
| A8 | Sheet 1 carries no row whose 评级 is blank | A blank grade means an ungradable row leaked out of sheet 4 |

Report which checks ran. If one fails, fix the file — do not ship it with a caveat.

## Mode B — the recap document

Reads `scored.json`. Does **not** re-query MCP and does **not** re-grade.

Sections, in order:

| Section | Content |
|---|---|
| 托管效果复盘 | Grade distribution **per objective line**, exclusion summary, the mandatory disclosures |
| 共性问题 | Ranked by how many groups each affects, with the group count and a number per item |
| 优秀案例 | 卓越/优秀 groups, and specifically **what was done right** — this is the section customers quote back |
| 调整优先级 | P0/P1/P2, each item stating 做什么 / 为什么 / 看什么指标验证 |

共性问题 is the section most likely to drift into unfounded claims. Each item needs a count ("7 个组
的目标 ACOS 低于上期实际达成") — an item that cannot be counted is an impression, not a finding.

## Mode C — the HTML report

Reads `scored.json`. Does **not** re-query MCP and does **not** re-grade. One self-contained
`.html` file.

**Why it exists.** Mode B writes Markdown, which nobody forwards to a customer. Without a defined
mode the page gets hand-rendered each time and comes out different every time -- which undoes the point
of making the grade deterministic. The content layer is settled; only the carrier is new.

### Audience — pick one before writing, and say which

| | 内部版 | 客户版 |
|---|---|---|
| Reader | CSM / ads ops | the advertiser |
| Keeps | everything below | everything below |
| Drops | nothing | **only what is about us**: which mode produced it, how a metric was computed, method trade-offs, corrections to an earlier draft |

**Build the customer version by removing what is about us, never by removing what is about their
account.** Simplifying by complexity is the wrong cut and produces a thinner, less useful page:
a comparison table of findings is not "too technical" for someone running 400 managed groups,
while an argument about group-mean versus campaign-level CPC is noise to them at any level of
detail.

### Sections, in order

| Section | Content |
|---|---|
| 结论 | One sentence stating the finding, not a reassurance. The account's spend, sales and ROAS beside it |
| 最硬的三条 | The three largest findings as bare numbers with their denominators. A reader must get the point here without scrolling |
| 评级结果 | Distribution **per objective line**, each band with its spend and ROAS; exclusions with reasons |
| 标准校准 | Which criteria file was used, that a built-in template is a starting point, and the request to mark the band entries they disagree with |
| 处置 | Stop / tighten / keep with group counts and spend, and the `roas_stop` question put to the customer in their terms |
| 共性问题 | A table, ranked by groups affected, each row carrying the group count, the spend and the evidence number |
| 优秀案例 | What the standout groups did right, plus any group that is simultaneously a standout and a finding -- that contradiction is the most instructive thing on the page |
| 要动的几件事 | Ordered by what can be done and verified, not by problem size. Each item states 怎么做 and 怎么验证 |
| 重点组 | The six-section recommendation per group, worst first, sized as above |
| 报告的边界 | Every disclosure below, in full. **Never trimmed for the customer version** |
| 下一步 | What the customer does, in order, with who owns each step |

### Mandatory, and checked before the file is handed over

| # | Check |
|---|---|
| C1 | Every number traces to `scored.json`. Nothing is recomputed in the page, and nothing is carried over from an earlier draft |
| C2 | **Every `N / M` states what M counts.** An action-space switch absent on an ad type is not a denominator member — Sponsored Display has two of the spaces, so "405 / 405 关闭" and "315 / 315 关闭" have different denominators and both must say so |
| C3 | No pass rate anywhere, per the rule above. Every band count carries its spend and ROAS, read from `summary.grade_mix_by_line[<line>][<band>]` - not recomputed, and not called "profitable" |
| C4 | The comparison-period gap counts, the B3 degradation count, and the "attainment is measured against the current target" line are all present |
| C5 | No sentence grades a group. Campaign counts only |
| C6 | Self-contained: no external stylesheet, font or script. The customer may open it offline, and a page that depends on a CDN is a page that breaks |
| C7 | Dark mode and a print stylesheet both render. Customers print these to PDF before forwarding |
| C8 | Opened and read end to end before sending. Layout bugs do not announce themselves — a CSS grid row whose text sits outside an element becomes its own grid item and renders one character per line |

C2 is the one that fails silently. It cost a live draft the claim "95 个组没设竞价上限" when 90 of
those 90+5 were Sponsored Display groups that have no such setting at all — absent in the response,
not off in the account.

### Not a substitute

Mode C does not replace Mode A. The page carries the argument; the workbook carries the rows a
customer acts on. A target re-anchoring list of 123 groups belongs in the workbook, and the page
says so rather than reproducing it.

## Footer

```
_生成时间：{timestamp} · 数据源：SparkX AI MCP · 评级标准：{criteria_name} v{criteria_version} · Skill: sparkx-ai-managed-audit v{version}_
```
