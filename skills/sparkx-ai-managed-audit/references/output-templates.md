# Output: Three Modes, One Data Source

## The three modes

Every mode reads the **same** `scored.json`. Nothing downstream re-queries MCP or re-grades, so two
deliverables produced from one audit can never disagree with each other.

| Mode | Trigger | Produces | Reads |
|---|---|---|---|
| **Default** | any audit request | the chat answer below | `scored.json` |
| **Mode A** | 出 Excel / 要表格 / export | the three-sheet workbook, **nothing else** | `scored.json` |
| **Mode B** | 出复盘文档 / 分析共性问题 | the recap document, **nothing else** | `scored.json` |

**Default is a chat answer.** Do not produce files unless asked. Most audits end here — the operator
wants to know which groups are broken and what to change, not to open a spreadsheet. Offer files in
one line at the end; never generate one speculatively.

**Mode A and Mode B are separate deliverables, not two halves of one run.** Asking for the Excel
does not also produce the recap, and vice versa. This is what keeps a single request cheap.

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

| 托管组 | 差级/参评 | 组 ACOS | 目标 | 销售额环比 | 首要问题 |
|---|---:|---:|---:|---:|---|
| … | 12/30 | 40.5% | 26% | -11.8% | 目标严重超标，组内 ACOS 跨度 32pp |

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
  `summary.grade_mix_by_line` is already shaped this way.
- Never compute an account-level "达标率" as `评级>=4` across both lines. If the user asks for one
  number, give two — one per line — and say in one sentence why a single number would be misleading.
- The same applies to any ranking or sorting that mixes objectives: say which line each row is on.

This holds even when the criteria file in use has matching band counts on both lines. The bands mean
different things on each line regardless.

### Disclosures that are not optional

State these inline whenever they apply — they change how the numbers should be read:

- AI-on duration judged at group level rather than campaign level (exclusion B3 degradation)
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

## Footer

```
_生成时间：{timestamp} · 数据源：SparkX AI MCP · 评级标准：{criteria_name} v{criteria_version} · Skill: sparkx-ai-managed-audit v{version}_
```
