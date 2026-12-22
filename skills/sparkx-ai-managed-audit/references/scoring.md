# Scoring: The Normative Algorithm

This file is **normative**. [`reference-implementation.py`](reference-implementation.py) carries the
same rules as code; where the two disagree, this file wins and the code is the bug. Apply the rules
as code — port the reference implementation, or write your own against it — and check the result
against the case table at the end of this file before reporting anything.

The whole grading pass is **deterministic** — every input is a number or an enum, every output is
fully determined by the criteria file. **Do not reason your way to a grade campaign by campaign.**
Either run the script, or apply the decision tables below mechanically. A grade produced by
"judgement" is a defect: the same campaign must get the same grade on every run.

## Pipeline

```
raw rows -> A. normalize -> B. exclude -> C. atomic conditions -> D. grade -> E. roll up to group
```

Steps A-D run per campaign. Step E aggregates to the managed group, which is the unit the
recommendations in [`recommendation-rules.md`](recommendation-rules.md) are written for.

---

## A. Normalize

Two scale traps, both of which silently produce wrong grades rather than errors.

**ACOS and target ACOS must be on the same scale before you subtract them.**

| Source | Field | Scale as returned | Normalize to |
|---|---|---|---|
| `get_ads_perf` | `acos` | percentage (`40.55` = 40.55%) | percentage points (pp) |
| `get_entity_metadata` `aiGroup` | `targetAcos` | percentage (`26` = 26%) | percentage points (pp) |
| Excel fallback | `ACOS(当前周期)`, `目标ACOS` | **decimal** (`0.4055`, `0.26`) | multiply by 100 |

So `ai_target_gap = acos_current_pp - target_acos_pp`. For the row above: `40.55 - 26 = 14.55` pp.
The workbook's `ACOS差值` column holds exactly this number, which is a useful cross-check when a
customer hands you both a file and MCP access.

**Growth rates do not exist as fields — you compute them.** `get_ads_perf` returns **no**
period-comparison or growth-rate field of any kind. You make two calls, one per period, join on the
entity id, and derive every rate yourself. The full procedure, including entity-set alignment, is in
`sparkx-query-ads-performance`'s
[`example-period-comparison-top-movers.md`](../../sparkx-query-ads-performance/references/example-period-comparison-top-movers.md)
— read it before writing the two calls.

```
growth_rate(current, compare) =
    MISSING                      if compare is MISSING or compare == 0
    (current - compare) / compare    otherwise, treating a MISSING current as 0
```

Two consequences that decide grades:

- **A zero denominator yields MISSING, never 0 and never infinity.** An entity that had no spend
  last period and spends this period has no valid growth rate — it is "new", not "+∞%". Forcing a
  number here is the single most common way a period comparison goes wrong.
- **Current 0 against a nonzero compare is `-1.0`** (a real -100%), not MISSING. The entity did not
  disappear from the data; it went to zero, and that is a meaningful value.

Rates are on the **decimal** scale: `0.0088` means +0.88%. The `order_spend_delta` thresholds in the
criteria files (`0.2`, `0.1`) are on this same scale. Do not mix them with the pp-scale ACOS numbers.

The Excel fallback is the one path where these rates arrive pre-computed (`订单数(环比增长率)` and
friends). Use them as given there, but do not assume the same fields exist on the MCP path.

**Never average a ratio across the two periods.** ACOS, CTR, CVR, CPC and ROAS must each be computed
from that period's own sums. A blended third figure is meaningless — the same rule as the group
rollup in step E.

### Missing values

`--`, empty, `null` and `0` are **not** interchangeable. Treat them as:

| Raw | Meaning | Handling |
|---|---|---|
| `--`, empty, `null` | no data for that period | `MISSING` |
| `0` | real zero | `MISSING` **for the growth conditions only** — see Step C |

The second row is deliberate and comes from the source rules: for "did sales grow", "did ACOS
fall" and the order-vs-spend check, a zero is treated the same as no data. It is *not* treated
that way for spend (Step B), where `0` and `--` both simply fail the minimum.

---

## B. Exclude

A campaign that hits any exclusion is **removed from the rated population entirely** — it is not
graded 差, it has no grade. Report the excluded count and the reason breakdown; never let an
exclusion silently shrink the denominator without saying so.

| # | Exclusion | Test | Source |
|---|---|---|---|
| B1 | AI not running | `aiStatus == 0` (未开启) **or** `aiStatus == 2` (已取消) | `aiGroup.aiStatus` |
| B2 | Spend too low to judge | `spend_current < min_spend` **or** `spend_current is MISSING` | `get_ads_perf.cost` |
| B3 | AI on for too short a time | `ai_on_days < min_ai_on_days` | see note below |
| B4 | No matching comparison-period record | every one of `spend_compare`, `sales_compare`, `orders_compare`, `units_compare`, `acos_compare_pp` is MISSING | the two-period join |

`min_spend` and `min_ai_on_days` come from the criteria file (defaults 10 and 7).

**B2 is currency-sensitive.** `min_spend` is denominated in the criteria file's `currency`. If the
profile's currency differs, convert before comparing, or state in the output that the threshold
was applied in the profile's own currency without conversion. Never compare a JPY spend against a
USD-denominated `10` and call the campaign low-spend.

**B4 exists because every grade on both lines is a period-over-period judgement.** A campaign with
no comparison record has nothing to be judged against -- usually one launched inside the window.
Grading it anyway is how a missing baseline turns into a verdict: before this exclusion, a campaign
absent from the compare period was credited with `acos_down` and `sales_growth`, and on one live
store 203 of 2,613 graded campaigns (EUR 17,906) were in that state, 164 of them credited with a
falling ACOS and 5 reaching the top band on it.

**Only a wholly absent row qualifies.** A campaign that *was* there and sold nothing has real
zeros; it stays graded, and a `units_compare` of 0 against a positive current period is growth, not
a missing baseline. The distinction is in the data and always was -- an absent row leaves the field
unset, a reported zero is `0`. B4 is tested before C's conditions, so it also outranks `logic_na`:
"no comparison record" is the sharper answer, and an exclusion is the honest home for a row that
was never comparable.

**B3 resolves at campaign level, with two fallbacks.** The exclusion is about *this campaign*, not
its group: a campaign added to a long-running group last week has been under AI for a week, not for
the group's `lastOnDays`. Work down this order and record which tier was used:

| Tier | Source | Caveat |
|---|---|---|
| 1 | `campaign.campaignAiFirstOnDate_` as a `get_ads_perf` **dimension** | Arrives with the metrics; no extra call |
| 2 | `campaign.campaignAiFirstOnDate` from `get_entity_metadata` | Same value, but documented as a placeholder — **never filter on it** |
| 3 | `get_operation_log`, `aiGroup` entity | Costs a call and has a lookback ceiling |
| 4 | Group first-on date: `aiGroup.aiGroupStatusOnDate_` (`get_ads_perf`) / `aiGroup.statusOnDate` (`get_entity_metadata`), group level | Wrong for campaigns added after the group was turned on — **must be disclosed** |

**Tier 1 is the default and is free.** `campaign.campaignAiFirstOnDate_` is a selectable dimension on
`get_ads_perf`, alongside `campaignAiLastOnDate_`, `campaignAiLastOffDate_` and
`campaignAiStudyDate_`. Since the audit already calls `get_ads_perf` for the metrics, adding this
dimension costs nothing. Request it there rather than going to metadata.

**Parse it with the mixed-shape rule below** — the same caveat applies on this side. Turn the date
into `ai_on_days` yourself: **`ai_on_days = period_end - ai_first_on_date`**, in days.

> **The basis is the period END, on every tier and every fallback.** It asks how long the AI has
> been running in total as of the end of the measured window.
>
> **Not from period_start.** That was tried and measured on a live account: a campaign whose AI came
> on two days before the window began has AI running for the *entire* window, yet
> `period_start - first_on` is 2 and it would be excluded. 14 campaigns carrying $14,257 were
> dropped that way across 30 profiles. Measuring to the period end never wrongly excludes.
>
> **Known weakness, not yet closed.** A campaign switched on *inside* the window can still clear
> `min_ai_on_days` while part of the window was not AI-managed — AI on 16 days of a 30-day window
> passes a 7-day threshold. The exclusion checks AI *duration*, not AI *coverage of the window*.
> Until a coverage rule exists, **disclose any graded campaign whose `ai_first_on_date` falls inside
> the window, with the number of days covered**, so the reader knows the period is mixed.

`parse_campaign_date()` in [`reference-implementation.py`](reference-implementation.py) handles
every shape observed so far; copy it rather than writing a new parser.

> `campaignAiStudyDate_` is listed only as an "AI managed lifecycle date" with no further definition
> anywhere in the base skills. If it marks an AI **learning period**, a campaign still inside that
> window arguably should not be graded at all — a materially different exclusion from B3. **Do not
> guess and do not use it**; ask the MCP owner what it means before building on it.

**Tier 2 — same field on the metadata side, with a warning attached.** `sparkx-query-entity-metadata`
marks `campaignAiFirstOnDate` / `campaignAiLastOnDate` / `campaignAiLastOffDate` as **placeholder
fields with no settled type** and says explicitly not to filter on them. So if you read it here:

- Apply B3 **in post-processing**, never as a `filters` clause. A filter on an unsettled-type field
  returns an empty result that looks like "no campaigns matched" rather than an error. Across
  campaigns there is **no safe server-side date filter** on these fields at all.
- **Parse every row independently.** Campaign date fields come back as **strings**, and a live
  sample contained **both** `"20260101"` and `"2026-01-01"` — the shapes can be **mixed inside one
  result set**, and an empty string also occurs. Sampling one row and assuming its shape applies to
  the rest is the specific mistake to avoid here.
- **Never normalise by stripping the dashes.** Accept both shapes per value; treat empty string as
  MISSING, which sends the row to the next tier rather than grading it.

Portfolio dates behave differently (numbers, `YYYYMMDD`, `0` when unset) — do not carry a rule
across from one entity to the other.

**Tier 3 — a group-level date from the operation log, disclosed like tier 4.** `get_operation_log`
on the `aiGroup` entity carries `Turn on Managed group AI`. Use the group's **first** turn-on. That
is all this tier yields, so it ranks with tier 4, not above it.

**It cannot produce a campaign-level date, and an earlier draft of this document said it could.**
The formula was `max(group turn-on, that campaign's "Added campaigns to the managed group")`, which
needs the membership event attributed to a campaign — and it cannot be, because
`addCampaigns` rows carry `previousValue` and `newValue` as empty strings
(see [`data-sources.md`](data-sources.md)). When a campaign joined its group is recoverable only by
diffing `campaign.aiGroupId_` across days, which is a different query path and not worth B3's budget.

**An empty result is not evidence.** A removed shortcut asked "was there a turn-on or campaign-added
event in the window before the period start? If none, the campaign has been under AI for longer than
the threshold." Three measured behaviours make that unsound, all of them in `data-sources.md`: the
`operationType` filter is silently ignored on `aiGroup` queries, results cap at 10000 rows and
truncate after 9-11 days on a busy account, and the window reaches back at most 90 days per call and
15 months in total. "No event found" supports "unknown", never "threshold met".

So tier 3 yields a group date or nothing, and **nothing means carry on to tier 4**, not stop:
the log and the group's own configuration are two independent sources for the same group-level
date, and the configuration one needs no query budget at all. The order is: log date if the log
gave one, else the group first-on date (`aiGroup.aiGroupStatusOnDate_` on `get_ads_perf`,
`aiGroup.statusOnDate` on `get_entity_metadata`), else the row is excluded with
"AI开启时长不可得，无法判断". Only after **both** have failed is exclusion the answer, and at no
point does an empty log result mean the campaign qualifies.

**Tier 4 — group level, disclosed.** Use the group first-on date (`aiGroup.aiGroupStatusOnDate_` as a
`get_ads_perf` dimension, `aiGroup.statusOnDate` from `get_entity_metadata`), which is the **group's first AI
turn-on** (`lastStatusOnDate` is the most recent turn-on and `lastStatusOffDate` the most recent
turn-off — three different dates, do not substitute one for another). Since B3 is about *first*
turn-on, `statusOnDate` is the right group-level analogue; `lastOnDays` answers a different question.
Say so in the output: "AI 开启时长按托管组口径判断，组内活动可能有先后加入的差异". Never silently
substitute the group value for the campaign value.

Tiers 3 and 4 produce the same kind of answer — a group date standing in for a campaign date — so
they carry the same disclosure. Which of the two supplied it does not change what the reader needs
to know.

---

## C. Atomic conditions

Every grading table is built from these five, and only these five. A criteria file may change the
thresholds and which combinations map to which grade; it may not invent a new condition without a
matching change here and in the script.

### C0. `logic_na` — outside AI-managed logic

```
acos_current is MISSING AND acos_compare is MISSING
```

If true, the campaign is graded **`不符合AI托管逻辑`** (score `0`) and C1-C4 are skipped. This is a
distinct outcome from 差 — it means the data cannot support a judgement, not that the managed group
performed badly. Keep it out of the 差 list and out of the recommendations.

### C1. `ai_target_met` — AI objective attained

```
ai_target_met = (acos_current_pp - target_acos_pp) <= tolerance_pp
```

`tolerance_pp` from the criteria file (default `5`). If either side is MISSING, `ai_target_met` is
**false** — a target that cannot be measured cannot be attained. Note this is `<=`, not `<`: a
campaign exactly `tolerance_pp` over target counts as attained.

### C2. `sales_growth` — sales grew after handover

| `units_current` | `units_compare` | `sales_growth` |
|---|---|---|
| any | **MISSING** | **MISSING** |
| present & > 0 | present & > 0 | `units_current > units_compare` |
| present & > 0 | **0** | **true** — selling after selling nothing is growth |
| 0 | present | **false** |

**MISSING and 0 are different here, and only here did collapsing them change a grade.** A reported
zero is a baseline; an absent comparison row is not. A MISSING flag is never satisfied by any rule
(step D evaluates it as false), which is the same direction `ai_target_met` already takes when
either side is unavailable — but it is *reported* as MISSING, so the output can say the term was
not assessable rather than imply it was assessed and failed.

### C3. `acos_down` — ACOS fell after handover

Same four-row shape as C2, on `acos_current` vs `acos_compare`, except the comparison is
**inverted** (lower is better):

| `acos_current` | `acos_compare` | `acos_down` |
|---|---|---|
| any | **MISSING** | **MISSING** |
| present & > 0 | present & > 0 | `acos_current < acos_compare` |
| anything else | present | **false** |

Unlike C2 there is no "grew from zero" row: an ACOS of `0` on the comparison side means the period
produced no cost or no sales, and reading a rise from it as an improvement is the error C2's third
row avoids in the other direction. Rows where **both** sides are MISSING never reach here — C0 takes
them, and a row with no comparison record at all is excluded by B4 before any condition runs.

### C4. `order_spend_delta` — order efficiency

```
order_spend_delta = orders_growth_rate - spend_growth_rate
```

Both on the decimal scale from Step A. **Before computing it, check the order-count override** —
it short-circuits the grade and does not go through the Step D table:

| `orders_current` | `orders_compare` | Outcome |
|---|---|---|
| any | **MISSING** | **no override** — fall through to Step D; the delta is MISSING and fails every threshold |
| MISSING or 0 | present & > 0 | grade **差** (score `1`), stop |
| present & > 0 | **0** | grade **一般** (score `2`), stop |
| present & > 0 | present & > 0 | compute `order_spend_delta`, continue to Step D |

The first row is the guard: both overrides need a comparison period that actually reported a
number. "We never got the figure" and "they sold nothing" are different statements, and only the
second one earns 一般. B4 removes the common case (no comparison record at all) before this point;
this row covers the partial one, where some comparison fields arrived and `orders_compare` did not.

This override applies **only on the efficiency line** (objective `保持订单稳定`), because that is the
only line whose tables consume `order_spend_delta`.

---

## D. Grade

**The unit graded is a campaign.** Everything in this section runs per campaign row. The
group rollup in section E counts those bands; it never assigns a band to the group, and
no field in `scored.json` carries one.

Branch on the managed group's objective (`aiGroup.targetType`):

| `targetType` | Objective | Table |
|---:|---|---|
| `2` | 保持订单稳定 / Optimize ROAS | **D1 — efficiency line** |
| `1` | 推动增长 / Drive growth | **D2 — growth line** |
| `3` | 活动冲量 / Promotion sales boost | **D2 — growth line** |
| `4` | legacy value, no current UI option | **cannot grade** — see below |

`targetType=4` predates the current objective UI. Do not guess which line it belongs to and do not
render a customer-facing objective name for it. Exclude those groups, list them separately, and say
they need an objective reselected (`1`-`3`) before they can be audited.

Evaluate each table **top down and stop at the first match**. The order matters — the rows are not
mutually exclusive.

### D1 — efficiency line (`保持订单稳定`)

| Score | Grade | Condition |
|---:|---|---|
| 5 | 卓越 | `ai_target_met` AND `order_spend_delta >= excellent_delta` AND `orders_growth_rate > 0` |
| 4 | 优秀 | `ai_target_met` AND `good_delta < order_spend_delta < excellent_delta` |
| 3 | 良好 | `ai_target_met` AND `order_spend_delta > 0` |
| 2 | 一般 | `ai_target_met` OR `order_spend_delta > 0` |
| 1 | 差 | everything else |

Defaults: `excellent_delta = 0.2`, `good_delta = 0.1`.

The score-4 row is a **strict open interval on both ends** and carries no `orders_growth_rate` test.
A campaign with `order_spend_delta = 0.25` but `orders_growth_rate <= 0` fails row 5, fails row 4
(0.25 is not `< 0.2`), and lands on row 3. That asymmetry is in the source rules; it is reproduced
intentionally, not a transcription slip.

### D2 — growth line (`推动增长` / `活动冲量`)

| Score | Grade | Condition |
|---:|---|---|
| 5 | 卓越 | `sales_growth` AND `ai_target_met` AND `acos_down` |
| 4 | 优秀 | `sales_growth` AND `units_growth_rate >= 0.2` AND (`ai_target_met` OR `acos_down`) |
| 3 | 良好 | `sales_growth` AND (`ai_target_met` OR `acos_down`) |
| 2 | 一般 | `sales_growth` OR `acos_down` |
| 1 | 差 | everything else |

**The score-4 row is this skill's addition, not the source standard's.** The growth line's three
judgements are booleans, and three booleans yield only four natural tiers; the original standard
mapped those onto 5/3/2/1, leaving 优秀 unreachable for any growth or promotion objective. That makes
the two lines' distributions non-comparable and silently breaks any "评级>=4" KPI. `default-balanced`
closes the gap by splitting the old 良好 tier on a continuous quantity — the **size** of the sales
increase — rather than inventing a new condition. The 5 band and the 1 band are untouched, so 卓越
verdicts do not move and 差 stays reachable, which keeps the "pull out the poor campaigns" workflow
intact.

The original 5 -> 3 behaviour is preserved verbatim in
[`criteria/samples/source-standard-v1.yaml`](criteria/samples/source-standard-v1.yaml) and is what the
case table grades against, so the two can be compared at any time — run the same rows through both
criteria files and exactly the rows the case table names should move.

> **The `0.2` threshold still needs business sign-off.** It mirrors the efficiency line's
> `excellent_delta` so that a 4 on either line means "met the bar, and by a material margin" — an
> internal-consistency argument, not evidence from outcome data. Changing it is one number in the
> criteria file; removing the score-4 rule entirely restores the source behaviour.

**Note the asymmetry between the lines.** On the efficiency line, `ai_target_met` alone can reach 2.
On the growth line, attaining the target while sales did not grow and ACOS did not fall lands on
**1 差** — under a growth objective, holding ACOS without producing growth is not partial credit.
That is deliberate in the source standard and is preserved here.

### Score to grade label

| Score | 中文 | English |
|---:|---|---|
| 5 | 卓越 | Excellent |
| 4 | 优秀 | Very good |
| 3 | 良好 | Good |
| 2 | 一般 | Fair |
| 1 | 差 | Poor |
| 0 | 不符合AI托管逻辑 | Not gradable |

---

## E. Roll up to the managed group

Recommendations are written per **group**, not per campaign (see
[`recommendation-rules.md`](recommendation-rules.md)). For each group with at least one 差 campaign,
compute:

| Field | Definition |
|---|---|
| `rated_count` | campaigns in this group that survived Step B |
| `poor_count` | of those, campaigns graded 差 |
| `group_acos_pp` | **spend-weighted**: `sum(spend) / sum(sales) * 100` over rated campaigns — *not* the mean of the campaigns' ACOS values |
| `group_sales_growth` | `sum(sales_current) / sum(sales_compare) - 1` |
| `acos_spread_pp` | `max(acos_current_pp) - min(acos_current_pp)` across rated campaigns |
| `budget_constrained` | any rated campaign with delivery status `Out Of Budget` / `Portfolio Out Of Budget`. Optional second signal when campaign budget usage was pulled: `out_of_budget_minutes > 0` |
| `total_orders` | `sum(orders_current)` over rated campaigns — drives the review-cadence rule |

`group_acos_pp` being a weighted ratio and not an average is the single most common way this rollup
goes wrong. Averaging campaign ACOS values over-weights tiny campaigns and will contradict the
platform's own group-level number. The same rule applies to any other ratio metric (CTR, CVR, CPC,
ROAS): recompute from summed numerator and denominator.

If `sum(sales) == 0` for a group, `group_acos_pp` is undefined — report it as `--`, never as `0` or
infinity.

## 判例表

Every line is a behaviour the grading logic must show. **An output that contradicts one of these is
wrong, whoever produced it.**

Two kinds, and the difference matters:

- **13 executable cases** live in [`reference-implementation.py`](reference-implementation.py) as
  the `cases` list. `run_cases(crit)` re-runs them against
  `criteria/samples/source-standard-v1.yaml` and raises on any mismatch. Six are real rows from the
  source workbook, checked against the grade that workbook computed for itself.
- **The list below** states the remaining behaviours as assertions. They carry no fixtures, so they
  are checked by reading, not by running. Treat an unchecked one as unverified, not as passing.

Re-check both after any change to this file, to `recommendation-rules.md`, or to a criteria file.

### 排除与契约

- 未托管活动被排除且不入组
- AI开启时长缺失 → 排除而非默认通过
- 币种不一致 → 排除而非按标准币种硬比
- 未托管活动不生成 null 托管组
- AI状态：未开启被剔除
- AI状态：已取消被剔除，且理由与未开启区分
- AI状态：已开启不因状态被剔除
- AI状态：三种状态各自计数

### 汇总

- rollup 只统计真正有评级的行
- 无点击量时 group_cpc 为 None 而非 0
- 推荐所需的组级字段已汇总
- 评级分布与参评数一致
- 剔除/未评级/参评三者相加等于总数

### 拆组信号与分类

- 够大但无不一致 → 不拆
- 小组但差级率 100% → 可拆
- 小组但跨度达两倍阈值 → 可拆
- 单活动组永不拆，无论跨度或差级率
- 小组、跨度不足、非全差 → 仍不拆
- S1 实际 ACOS 跨度触发
- S2 tier1 自动/手动混装触发（零配置）
- S2 tier2 命名映射区分职能
- S2 tier2 同职能不误触发
- S3 生命周期混装触发
- S3 不把被剔除的新活动算进跨度
- 拆组分类：三信号归到最具体的一类
- 拆组分类：单信号各自成类
- 拆组分类：无信号不给分类
- 拆组分类：每类都带处置动作

### AI 与人工对比

- AI对比：AI 侧样本不足时拒绝下结论
- AI对比：人工侧样本不足时同样拒绝（实测 99.6% AI 占比）
- AI对比：四档判定
- AI对比：一侧无销售额时不编造比值

### 目标过松与重锚

- 目标过松：比值超阈值时收到实际水平
- 目标过松：理由点明评级偏高
- 目标过松：优先于达标判定（这类组恰恰都是达标的）
- 目标过松：比值在阈值内不误报
- 目标过松：亏钱线判定仍然优先
- 目标过松：实际为 0 时不做除法
- 目标重锚：够不着的紧目标锚到上期实际
- 目标重锚：上期本身在亏钱时拒绝给数
- 目标重锚：拒绝时必须说明理由并指向收缩
- 目标重锚：目标本身在亏钱线以上时，达标也要重设
- 目标重锚：达标则不动目标
- 目标重锚：ACOS 在下降则不动目标

### 处置

- 处置：亏本组判停投
- 处置：未到盈亏平衡判收紧
- 处置：回本组保留
- 处置：边界 0.5 不算停投
- 处置：ROAS 不可得时不编造

### 探索与竞价上限

- 探索判定：auto 投放即探索
- 探索判定：名称标记命中
- 探索判定：品牌精准不算探索
- 竞价上限：低于实际 CPC 时报出差额
- 竞价上限：高于 CPC 时不报
- 竞价上限：百分比型不参与该比较
- 竞价上限：未设范围或 CPC 不可得时不报
- 竞价上限：组均值未超但组内有单条活动超限时，另行报出（与组级结论并列，不替代）
- 竞价上限：活动级扫描不设花费下限——花费随结果报出，由读者判断量级
- 竞价上限：币种不可比时，活动级扫描同样静默（与组级同一套前置条件）

### AI 人格的逐项取值

- 人格逐项：读组的 `action_space`，不读组内各活动行——行动空间是组的属性、复制在每行上，按行统计会翻倍
- 人格逐项：`<space>AiPersonality` 缺失表示该广告类型没有这个行动空间，不是取值，不计入
- 人格逐项：全部相同且等于组级人格 → `uniform=true, matches_group=true`，可据此说「逐项这层从未被动过」
- 人格逐项：一个取值都没有时 `uniform=None`，不得读成「一致」

### B3 开启时长回落

- B3 回落：已有值时不改动
- B3 回落：活动级日期推算，不需披露
- B3 回落：组级日期兜底，必须披露
- B3 回落：活动级优先于组级
- B3 回落：全无来源仍判不可得
- B3 回落：没有周期末则不猜

### 低花费归因

- 低花费：预算封顶不算花不出去
- 低花费：利用率 97% 也算封顶
- 低花费：花不出去时枚举成因
- 低花费：成因里点名竞价上限
- 低花费：规则模式不可得只能提示人工核对
- 低花费：有具体成因时不提目标保守
- 低花费：没有具体成因才退到目标保守
- 低花费：无已知成因时不编造

### 日期与预算受限解析

- 日期解析：YYYYMMDD 形状
- 日期解析：YYYY-MM-DD 形状
- 日期解析：空串/无效 → MISSING
- 日期解析：同一批里混合形状各自解析
- 日期解析：ISO datetime（实测 MCP 返回）
- 日期解析：带空格的日期时间（导出）
- 预算受限：MCP 原始枚举
- 预算受限：组合层枚举
- 预算受限：导出显示串
- 预算受限：正常投放不误判
- 预算受限：活跃度兜底仍生效
- 日期解析：不靠剥横杠归一化
- 天数差计算
