# Recommendations: Per Group, Mostly Templated

## Two rules that govern the whole file

**1. Generate per managed group, never per campaign.** Every 差 campaign in a group gets the *same*
recommendation, because the thing being recommended is a change to the **group's** configuration —
objective, target ACOS, personality, action space — and those are group-level settings. Writing the
same advice N times once per campaign is the single largest source of wasted output in this skill.
A group with 30 差 campaigns produces **one** recommendation.

**2. Only two of the six sections are written by the model.** The other four are template fills
driven by the decision tables below. Do not free-write them, and do not "improve" the templated
wording run to run — a customer comparing this month's audit to last month's needs the unchanged
parts to actually be unchanged.

| Section | Source | Budget |
|---|---|---|
| 【问题】 | **model-written** from the group rollup | ~60 字 |
| 【拆组】 | **model-written**, gated by the split rule | ~40 字, or one templated line when not splitting |
| 【目标】 | template | — |
| 【AI人格】 | template | — |
| 【行动空间】 | decision table, one line per switch | — |
| 【复盘】 | template | — |

---

## 【问题】 — model-written

State what is wrong, with numbers, in about two sentences. Required elements:

- group name, `rated_count` campaigns in scope, `poor_count` of them graded 差
- `group_acos_pp` vs `targetAcos`
- the one metric that most explains the grade — `group_sales_growth` on the growth line,
  `order_spend_delta` on the efficiency line
- when `acos_spread_pp >= split_acos_spread_pp`, say the spread and name the mixed targeting types

Do not recommend anything here. Do not speculate about causes the data does not show — "listing
quality may have declined" is not supportable from ad metrics and does not belong in an audit.

## 【拆组】 — gated

A group is a candidate for splitting when it is **eligible** and **internally inconsistent in at
least one way**. Eligibility only buys the group a hearing; an inconsistency signal is what actually
justifies the split, and that requirement is never relaxed.

```
eligible:      rated_count >= 2                       ← hard floor, no exceptions
               AND ANY of:
                   rated_count >= recommendations.split_min_campaigns
                   poor_count == rated_count            (every rated campaign graded 差)
                   acos_spread_pp >= 2 x recommendations.split_acos_spread_pp
inconsistency: ANY of the three signals below
```

**Why eligibility is three-way and not just size.** Size alone was the original gate. On a live
account whose groups mostly hold 1-4 campaigns it suppressed *every* split recommendation: 114
groups, 10 of them with 差 campaigns, signals firing, zero recommendations — including a group whose
in-group ACOS spread was **158 percentage points**. Size is a good proxy for "worth the effort" and
a bad proxy for "has a structural problem", so two other ways in were added:

- **Every rated campaign is 差.** A 3-campaign group where all three failed is not a small problem.
- **The spread is twice the threshold.** A spread that extreme does not need a large group to be
  worth acting on.

Across the two live accounts this moved split recommendations from 3 to 7 and from 0 to 10, and
`spread>=2x` was the route in for 7 of the 11 new ones — the size gate was missing exactly the cases
it was least suited to judge.

**A one-campaign group can never be split**, whatever its spread or poor rate. That floor is
unconditional.

`scored.json` records which route admitted the group in `split_eligibility`, so the recommendation
can state it (`因为组内 ACOS 跨度达 158pp`) rather than asserting a bare "建议拆组".

### The three inconsistency signals

| # | Signal | Test | Available |
|---:|---|---|---|
| S1 | **实际 ACOS 跨度** | `acos_spread_pp >= recommendations.split_acos_spread_pp` | always |
| S2 | **投放职能混装** | see below | always (coarse) / with config (fine) |
| S3 | **生命周期混装** | rated campaigns' AI-on durations span more than one review cycle | when campaign-level AI dates resolved at B3 tier 1/2 |

**S3 fires less often than it looks like it should, and that is correct.** It is computed over
*rated* campaigns only, and a campaign newer than `min_ai_on_days` is already **excluded** by B3 —
so the newest members of a group, the very ones that create lifecycle mixing, are usually not there
to be measured. S3 therefore catches "this group was assembled in two waves months apart", not "a
campaign joined last week". For the latter, the exclusion report is the signal: a group with several
B3-excluded campaigns is being actively rebuilt, which is worth saying in 【问题】 even though it
does not trigger a split.

S3 also cannot fire at all when B3 fell through to tier 3/4 (group-level dates), because every
campaign then carries the same number. Do not read a zero spread as "uniform lifecycle" in that
case — read it as "not measured", and say so.

One target ACOS cannot fit campaigns that differ on any of these. S1 is the symptom; S2 and S3 are
often the cause, which is why naming which signal fired matters more than the split itself.

### S2 — targeting-function mixing, two tiers

There is **no** targeting-function field in the platform. Resolve it in this order:

**Tier 1 — coarse, always available, zero config.** Mix of `targetingType` values inside one group:

```
S2 fires when the group holds both `auto` and `manual` campaigns
```

Automatic targeting explores; manual targeting harvests what exploration found. They have
structurally different ACOS expectations, so one target ACOS is wrong for at least one of them.
This catches the coarsest and most common mixing with no customer setup.

**Tier 2 — fine, opt-in via the criteria file.** When the customer's campaign names follow a
convention, `recommendations.function_markers` maps name fragments to functions:

```yaml
recommendations:
  function_markers:                  # optional; omit to use tier 1 only
    品牌防御: ["品牌词", "brand"]
    核心精准: ["精准", "大词", "核心", "exact"]
    竞品防御: ["竞品", "定点ASIN", "asin"]
    自动探索: ["自动", "宽泛", "捡漏", "auto", "broad"]
```

Match case-insensitively against `campaign_name`; a campaign matching no marker is `未分类`.
**S2 then fires when the group holds two or more distinct functions**, counting `未分类` as its own
bucket only if it is the majority (otherwise ignore it rather than manufacturing a split).

Two rules on tier 2:

- **Never invent markers.** They come from the customer's own naming convention, elicited at
  onboarding (see [`criteria-schema.md`](criteria-schema.md)). Guessing that "大词" means 核心精准
  for a customer who does not use that word produces confident nonsense.
- **When `function_markers` is absent, fall back to tier 1 silently** — that is the designed default,
  not a degradation, and does not need disclosing.

### Naming the shape of the split

Listing raw signal codes group by group tells a reader nothing they can act on. The signals combine
into a small number of recognisable shapes, and `scored.json` carries the matched one in
`split_category`. Say the shape, then the numbers behind it.

| Signals present | Shape | Standard handling |
|---|---|---|
| S1 + S2 | 目标与投放方式双重错配 | Split by targeting function first (auto-exploration / manual-precision), each with its own target; the spread usually collapses with it |
| S1 + S3 | 新老活动混装 | Group campaigns with similar AI-on dates; newly launched ones get their own, looser target |
| S2 + S3 | 结构混装但表现一致 | Low priority. Check the target first — a spread that has not opened up means the current target still fits |
| S1 only | 单纯的表现离散 | Segment by actual-ACOS band, high and low ends as separate groups |
| S2 only | 自动与手动混装 | Auto-exploration and manual-precision carry different reasonable ACOS; one target cannot serve both |
| S3 only | 生命周期跨度过大 | Mature and ramping campaigns are mixed; split by AI-on date |

Matching is most-specific-first, so a group carrying all three signals is named by the richest
matching pair rather than listing three codes. **The shape is a label, not a verdict** — it says what
kind of inconsistency was measured, not that splitting will help.

### What to write

When the group is eligible and at least one signal fired, name the proposed sub-group, **say which
signal(s) fired, with what numbers, and which route admitted the group**, and give its membership
rule: campaigns sharing a targeting function, sitting in a similar actual-ACOS band, and carrying the
same margin requirement. One sub-group per recommendation — do not design a full re-org.

When the group is not eligible, or no signal fired, emit the single templated line and move on:

> 【拆组】暂不拆分原托管组；以下建议对该托管组内所有差级活动统一执行。

**A group can be eligible with zero 差 campaigns** — a wide ACOS spread is a structural problem
whether or not it has surfaced as a poor grade yet. Under the default `scope: poorOnly` such a group
never reaches the output; under `scope: all` it does, and the recommendation should say plainly that
the split is pre-emptive, not remedial.

## 【第零步】 — is the AI even running

Report `summary.ai_state_mix` **before any configuration or performance analysis**. `aiStatus` has
three states and only one is working, named as the platform's 托管组AI状态 filter names them:
`0` 未开启 / AI never turned on, `1` 已开启 / AI currently running, `2` 已取消 / AI turned off.
**`2` is not "paused"** — it ran and someone turned it off, so `lastStatusOffDate` carries a date
and the report should ask when and why rather than treating it as a lull.

"Every switch is on" and "the group is stopped" look identical in a configuration dump. Reading them
in that order turns a dead group into a performance verdict — the most expensive wrong answer this
skill can produce, because the customer acts on a tuning recommendation for something that was never
running. B1 excludes `0` and `2` with separate reasons so the two stay distinguishable.

## 【组颗粒度】 — thin groups, and a structure that cannot use its own switches

Two different things, and conflating them produces noise:

| Signal | Scope | What it means |
|---|---|---|
| `thin_traffic` | **per group** | Fewer than `thin_min_clicks` clicks in the period. The group's own numbers cannot carry a judgement; merge it with a like one |
| `single_campaign` | **account level** | The group holds one campaign, so 预算重新分配 is a no-op — it redistributes *between* campaigns of one group |

`single_campaign` fired for **100 of 101 groups** on a live account. Repeating it per group would
bury the 33 that were genuinely too thin. Report it once, as a fact about how the account is
organised, and let it gate any 预算重新分配 recommendation.

## 【处置】 — what to do, before any per-switch advice

Grading says a group is doing badly. It does not say what to do, and two live accounts produced
recommendations that read 确认 / 复核 / 评估 — questions handed back to the customer. `scored.json`
now carries `disposition`, computed from **`group_roas_all`** (period ad sales ÷ period ad spend,
over **every** campaign in the group):

| `group_roas_all` | `disposition.action` | What it means |
|---|---|---|
| `< roas_stop` (default 0.5) | **停投** | The group loses money outright. No target is worth retuning |
| `< roas_tighten` (default 1.0) | **收紧目标** | Below break-even on ad-attributed revenue. One cycle with a tighter target, then stop |
| otherwise | **保留** | Earns its spend back; the per-switch advice below applies |
| any campaign missing spend or sales | **`action: null`** | Not measurable. Say so; give neither 停投 nor 收紧目标 |

**Two ROAS figures, and they are not interchangeable.** `group_roas_all` covers every campaign of
the group and answers "did this group earn its spend back" — a question about money, which excluded
campaigns also spend. `group_roas` covers the rated campaigns only and is the figure printed beside
the grades, so it reconciles with them. `disposition.basis` names which population was used
(`all_campaigns`, `rated_only`, `insufficient_data`). **When the two differ, print both and label
them** — 全组 ROAS and 参评活动 ROAS — or a reader reconciling the prescription against the grade
table finds two numbers that disagree and no way to tell why.

**A missing figure is not a zero.** `action: null` exists because summing MISSING as zero would
hand a group the harshest verdict the audit has, in the same words as a group that genuinely sold
nothing.

**Lead the prescription with this line.** A 停投 group does not need a bid-range discussion.

`roas_tighten: 1.0` is the break-even line on ad-attributed revenue, not a style choice. `roas_stop`
is, so it moves per customer.

## 【目标】 — template

```
【目标】托管目标：{objective_label}；{objective_applicability}；
目标ACOS：{recommended_target_acos}%，作为阶段目标，且不得高于毛利允许上限。{tightening_clause}
```

| Slot | Value |
|---|---|
| `objective_label` | from `targetType` via the objective table in `sparkx-query-entity-metadata`'s [`managed-group-display.md`](../../sparkx-query-entity-metadata/references/managed-group-display.md) |
| `objective_applicability` | `targetType=2`: 适用于成熟品、淡季或控ACOS阶段 · `targetType=1`: 确认产品仍属于新品或有明确增长需求；若阶段结束，改为保持订单稳定 · `targetType=3`: 确认活动期仍在进行；活动结束后改为保持订单稳定 |
| `recommended_target_acos` | **Do not derive this by hand — read `recommended_target` from `scored.json`.** It re-anchors on `acos_compare_pp` only when that period was itself viable; see below |
| `tightening_clause` | only when re-anchoring: 连续稳定一个复盘周期后再收紧 1-2 个百分点。 |

**Re-anchoring has a ceiling, and it is not optional.** Re-anchoring exists to loosen a target the
account can never hit — a group at 9.4% against a 3.1% target. Applied without a ceiling it does the
reverse: on a live account the unguarded rule proposed targets of **478%, 359% and 263%** for groups
that had already lost money two periods running, writing the failure into the target. Seven of ten
cases were wrong.

So when `acos_compare_pp >= target_anchor_ceiling_pp` (default 100), `recommended_target.target_acos_pp`
is **`null`** and `basis` is `anchor_not_viable`. Render the reason, not a number: that group needs
contraction or a stop, which `disposition` will already have said.

| `basis` | Meaning | What to render |
|---|---|---|
| `target_too_slack` | The group clears its target by more than `target_slack_max` | Tighten to the achieved level, **and mark the grade as inflated** |
| `attained` / `improving` | Target met, or ACOS already falling | Current target, unchanged |
| `reanchor_to_last_achieved` | Target unreachable, last period was viable | The anchored number + the tightening clause |
| `anchor_not_viable` | Last period lost money too | **No number.** Render `why`, and follow `disposition` |
| `no_anchor` | No comparison period | Current target, unchanged |

**A target the group cannot miss inflates its grade, and the grade cannot show it.** When the
target sits more than `target_slack_max` (default 1.15) above the achieved ACOS, `ai_target_met` is
trivially true and the grade rides on the growth conditions alone. These groups all *attain* their
target — which is why this has to be checked before attainment, and why it is invisible from the
grade. On a live account it caught 17 groups carrying $50,789, including the store's largest group
and two graded 卓越 against targets 1.6× looser than what they achieved.

`scored.json` carries `grade_inflated` on the group. **Never quote such a group's grade without it.**
A 卓越 earned against a target that permits anything is not evidence about the group.

**The margin clause is not decoration.** This skill has no visibility into gross margin, so it can
never assert that a target ACOS is affordable — it can only recommend a number and require the
owner to check it against margin. Keep the clause in every rendering.

## 【AI人格】 — template

Recommend `personality_default` (3) unless **all** stretch preconditions hold, in which case
recommend `personality_stretch`:

```
targetType in (1, 3)                       # growth or promotion objective only
AND ai_target_gap <= tolerance_pp          # ACOS already inside target + tolerance
AND budget_constrained == false            # not already capped by budget
AND recommendations.personality_stretch > recommendations.personality_default
```

The last term matters: `profit-strict` sets stretch equal to default precisely so this branch can
never fire under a cost-control standard.

```
【AI人格】建议 {recommended} 档（当前 {current} 档）；{stretch_note}
```

`stretch_note` when recommending the default while the objective is growth: 增长/冲量组只有在预算充
足且 ACOS 进入目标+{tolerance_pp} 个百分点内时再测试 {personality_stretch} 档。
Otherwise omit.

**Check the per-space values before calling an account's personality a default.** `personality_spread` in `scored.json` reports how many `<space>AiPersonality` values the group carries, whether they are all equal, and whether they match the group-level number. `uniform: true` with `matches_group: true` across the account means **every per-space value that can be read right now equals the group's** — say it that way, not as "nobody has ever used the per-space layer". The tools return the current configuration, and a value set to the group's number by hand, or changed and changed back, leaves exactly the same snapshot. The reading is still stronger than "every group is on the default" and is the one worth putting in front of a customer; it just cannot carry a claim about history. `values: 0` means the ad type exposes no per-space personality (every Sponsored Display group), which is not evidence of anything and must not be counted as agreement.

Render personality as the bare integer. Do not append a descriptive label like 激进 / Aggressive —
the platform's customer-facing value for this setting is the number.

---

## 【行动空间】 — evidence first, then the defaults

### First: no evidence, no recommendation

**Read this before the tables below.** They are defaults, not a checklist to work through.

**An action space is not better for being on.** Every row that says 建议开启 names the evidence
justifying it; a row without evidence says 维持现状 instead. This holds uniformly:

- **"这个组评级为差" is not evidence for any specific switch.** It is the reason to look, not the
  reason to act. A group can be poor because its target ACOS is unreachable, in which case turning
  on more automation changes nothing.
- **Only recommend changes that plausibly address the diagnosed problem.** If the attribution
  landed on 分组错了, the primary recommendation is the split — not a list of switches. Do not pad.
- **Dayparting and placement switches** need hour-level or placement-level data showing a stable
  difference. Without it the recommendation is unfounded: "the group is doing badly" is not
  evidence that its bids vary by hour.
- **An audit whose 【行动空间】 section is full of 建议开启 lines is worse than one with three
  维持现状 lines**, because the customer will act on it.

**The test before writing any 建议开启: can you state the number that justifies it?** If not, it
does not belong in the output. When a default row below would fire but the supporting number is
absent, downgrade it to 维持现状 and say what evidence would change the answer.

The tables that follow encode this test for the common cases. They do not replace it — a situation
the tables do not cover is resolved by applying the test, not by picking the nearest row.

### Reading the current state

Each switch resolves to one of three modes. **Read the switch first, then the rule entry** — never
infer the mode from `aiAutomation` alone, and never infer a switch from a sibling field.

| Switch value | `aiAutomation[ruleType]` | Mode |
|---|---|---|
| `0` or field absent | — | **N** (off) |
| `1` or `2` | absent | **AI** |
| `1` or `2` | present, `status == 0` | **AI** |
| `1` or `2` | present, `status == 1` | **RULE** |

> **⚠️ `aiAutomation` was not obtainable on a live endpoint.** Requesting it in `select` came back
> with `Unknown select fields ignored: [aiAutomation]`, and a full-field read (no `select` at all)
> returned no such key either. On that endpoint the mode table above **cannot be evaluated**: the
> only thing resolvable is on/off from `aiActionSettings`.
>
> When the mode cannot be resolved, **report the switch as on or off and say the operating mode is
> unavailable**. Do not infer "AI mode" from the absence of `aiAutomation` — the base skill's rule
> that AI-mode rules are omitted applies to an *empty object*, not to the object being missing
> entirely, and the two are indistinguishable from the outside. A recommendation that says
> "保留当前 AI 模式" when the mode was never readable is an invented fact.
>
> Recommendations that only depend on on/off (rows 1-8 below) are unaffected. Only the wording that
> distinguishes AI from 规则 is.

**Two switches are three-valued.** `targetHarvestStatus` and `targetPausedAddStatus` take `0`/`1`/`2`;
everything else is `0`/`1`. Both `1` and `2` mean on, but they are **different configurations** and
the distinction must survive into the output:

| Field | `1` | `2` |
|---|---|---|
| `targetHarvestStatus` | 开启定向收割 | 开启定向收割，且在来源广告添加精准否定 |
| `targetPausedAddStatus` | 定向暂停开启，不勾选定向补充 | 定向暂停开启，勾选定向补充 |

Never collapse `2` to "on" in a recommendation that tells someone to keep the current setting — they
need to know which of the two they have.

`aiActionSettings` and `aiAutomation` are a projection of what is **currently effective**. An absent
field means "not in effect" — it does **not** mean unset, and it does **not** mean a write failed.
Do not report an absent switch as a configuration error.

### Switch reference — and which ad types support each one

**A managed group holds exactly one ad type**, so this gating is per group, not per campaign. The
support matrix is not cosmetic: recommending an action space the group's ad type does not have
produces advice nobody can execute, which is worse than saying nothing.

| 中文 | Backend field | ruleType | SP | SB | SD |
|---|---|---:|:-:|:-:|:-:|
| 按表现调价 | `bidPerformanceStatus` | 181 | Y | Y | **N** |
| ACOS 优先模式 | `bidPerformanceStrictAcosStatus` | — *(subordinate)* | Y | **N** | **N** |
| 广告位调价 | `bidAdPlaceStatus` | 19 | Y | **N** | **N** |
| 竞价范围 | `bidRangeStatus` (+ `bidRangeType` / `bidRange`) | — | Y | Y | **N** |
| B2B 调价 | `bidAmazonBusinessStatus` | — *(no rule)* | Y | **N** | **N** |
| B2B 竞价范围 | `btbRangeStatus` (+ `btbMin` / `btbMax`) | — *(subordinate to B2B)* | Y | **N** | **N** |
| 分时调价 | `bidDaypartStatus` | 2 | Y | Y *(Rule only, no AI)* | **N** |
| 按表现调预算 | `budgetDynamicStatus` | 17 | Y | Y | **N** |
| 预算重新分配 | `budgetRedistributeStatus` | — | Y | Y | **Y** |
| 分时预算 | `budgetDaypartStatus` | 13 | Y | Y | **N** |
| 添加否定定向 | `negativeTargetStatus` | 5 | Y | Y | **N** |
| 定向收割 | `targetHarvestStatus` | 4 | Y | Y | **Y** |
| 定向暂停 | `targetPausedAddStatus` | 182 | Y | **N** | **N** |
| 暂停商品 | `structPauseProductStatus` | — | Y | **N** | **N** |
| 暂停广告活动和广告组 | `structPauseCampaignStatus` | 20 | Y | **N** | **N** |

**SD groups have exactly two action spaces**: 预算重新分配 and 定向收割. For an SD group, the
【行动空间】section contains at most two lines. Do not emit a "维持现状" line for a switch that does
not exist on SD — omit it entirely, and say the group is SD so the short section is not read as an
oversight.

**SB has no 定向暂停, 暂停商品, 暂停广告活动和广告组, 广告位调价, or ACOS 优先模式**, and its 分时调价
runs in Rule mode only. Skip those rows for an SB group.

Source: `sparkx-edit-ai-group`'s
[`action-space-matrix.md`](../../sparkx-edit-ai-group/references/action-space-matrix.md). That file is
about the *write* path; this table reuses its UI/platform-level support column, which is what an
audit recommendation needs. Re-check it if the matrix changes.

Use the 中文/English product label in output, never the backend key or the rule number. Those belong
in a technical appendix only if the user asks for one.

### Default rows

One output line per switch, in this order — **skipping every switch the group's ad type does not
support**, and downgrading any 建议开启 whose supporting number is missing. `over_target` means `ai_target_gap > tolerance_pp`.

| # | Switch | Current | Extra condition | Recommendation |
|---:|---|---|---|---|
| 1 | 按表现调价 | N | `over_target` **且** 组 CPC 高于对比期 | **建议开启**；证据：ACOS 超目标 {gap}pp 且点击成本在上升，需要按转化表现收紧高成本流量 |
| 1 | 按表现调价 | N | `over_target`，无 CPC 上升证据 | 可考虑开启，但先确认高成本流量确实存在；仅凭评级为差不足以支持 |
| 1 | 按表现调价 | N | not `over_target` | 维持现状；ACOS 已在目标内，无证据表明需要收紧 |
| 1 | 按表现调价 | AI / RULE | — | 保留当前设置 |
| 2a | 添加否定定向 | N | `over_target` 且组内存在高花费零转化的活动 | **建议开启**；证据：{n} 条活动花费 {x} 无转化 |
| 2a | 添加否定定向 | N | 其他 | 保留现状 |
| 2a | 添加否定定向 | AI / RULE | — | 保留现状（注明当前是 AI 还是规则模式） |
| 2b | 定向暂停 | — | **SD / SB 组跳过此行** | — |
| 2b | 定向暂停 | N | 同 2a 的证据条件 | **建议开启**；并说明 `1`（不补充定向）与 `2`（暂停后立即补充同数量定向）的区别 |
| 2b | 定向暂停 | N | 其他 | 保留现状 |
| 2b | 定向暂停 | 1 / 2 | — | 保留现状，注明是哪一种 |
| 3 | 定向收割 | any | group is precision / brand-defence (see below) | **关闭或保留关闭**；精准与品牌防御活动不以收割为主要目的 |
| 3 | 定向收割 | **N** | `harvest_gap == true` (exploration group, harvesting off) | **建议开启**；证据：本组为探索型投放且收割关闭，找到的词无法沉淀为精准定向，探索花费不产生任何资产 |
| 3 | 定向收割 | AI / RULE | group is auto / broad exploration | 保留开启 |
| 4 | 按表现调预算 | N | `over_target` | 关闭或暂不新增；待 ACOS 进入目标+{tolerance_pp} 个百分点内且确有放量需求后再开 |
| 4 | 按表现调预算 | N | not `over_target` AND `budget_constrained` | **可开启**，但须设置账户/产品预算上限 |
| 4 | 按表现调预算 | N | not `over_target` AND not `budget_constrained` | 暂不新增 |
| 4 | 按表现调预算 | AI / RULE | — | 保留当前设置 |
| 5 | 预算重新分配 | any | `rated_count == 1` | 单活动组无须强制开启 |
| 5 | 预算重新分配 | any | `rated_count > 1` | 可保留；仅在同组活动目标一致时使用 |
| 6 | 广告位调价 / 分时调价 / 分时预算 | any | — | 维持现状；只有广告位或时段数据证明存在稳定差异时再调整 |
| 7 | 暂停商品 / 暂停广告活动和广告组 | any | — | 不是本次必改项 |
| 8 | 竞价范围 | off / absent | — | 未设竞价范围限制，无需处理 |
| 8 | 竞价范围 | on, `bidRangeType=2` (固定值) | `group_cpc` 不可得 | 固定值区间 [{min}, {max}]；**本期 CPC 不可得，无法核验上限是否低于成交价**，请在系统内核对 |
| 8 | 竞价范围 | on, `bidRangeType=2` (固定值) | `bid_cap_shortfall.not_comparable` | 固定值区间 [{min}, {max}] ({cap_currency})；**上限与本期 CPC ({cpc_currency}) 不同币种，无法核验**，请在该店铺单独核对 |
| 8 | 竞价范围 | on, `bidRangeType=2` (固定值) | `bid_cap_shortfall` carries a `gap` | **上限 {max} 低于本期实际 CPC {cpc}，差 {gap}**；基础出价已顶格，只能靠广告位加价够到成交价位。放宽上限或清除限制 |
| 8b | 竞价范围 | on, `bidRangeType=2` (固定值) | `bid_cap_campaigns` 非空 | **组内 {campaigns} 条活动的 CPC 高于上限 {max}**（最高 {worst_cpc}，涉及花费 {spend}）；即使整组均值未超，这几条已被压住。与上一行并列给出，不替代 |
| 8 | 竞价范围 | on, `bidRangeType=2` (固定值) | otherwise | 固定值区间 [{min}, {max}]；确认 {min} 不低于该站点最小竞价，且区间宽度足以让 AI 探索 |
| 8 | 竞价范围 | on, `bidRangeType=1` (百分比) | `max < 100` | 百分比上限 {max}% 封在基准之下，AI 只能降价不能提价；确认这是有意为之 |
| 8 | 竞价范围 | on, `bidRangeType=1` (百分比) | otherwise | 百分比区间 [{min}%, {max}%]；核对区间是否过窄 |

**Row 3's classification.** Decide precision/brand-defence vs auto/broad from the campaign's
targeting type and name markers: `targetingType = manual` with keyword targeting, or a brand or
defence marker in the campaign name, reads as precision; `targetingType = auto`, or a broad or
exploration marker, reads as exploration. When a group holds both kinds, that is itself a split
signal — say so in 【问题】 rather than picking one branch for the whole group.

**Row 8 has two readings and both must be printed.** `bid_cap_shortfall` compares the ceiling against the group's spend-weighted CPC — the right headline, because the question is whether *this group* is capped. But a mean is a poor detector: one capped campaign among cheap ones vanishes into it. `bid_cap_campaigns` scans the campaigns and is reported **beside** the group verdict, never instead of it — swapping them silently makes two runs incomparable. On a live store (2026-12-02, 405 groups) the group mean found 1 group / EUR 1,706 and the campaign scan found 3 / EUR 4,005. No spend floor is applied to the scan; the spend is printed so the reader can size it.

**Row 8 is now computed, not noticed.** `bid_cap_shortfall` in `scored.json` carries `{max, cpc,
gap}` whenever a fixed ceiling sits below the period's weighted CPC. This rule shipped in the first
draft and nothing ever evaluated it — it waited on the model happening to compare two numbers. On a
live account it fired for **33 of 101 groups**, none of which the hand-written report mentioned.

State it as a constraint, not a verdict: placement multipliers can still clear above the base-bid
ceiling, so a shortfall means the base bid is pinned, not that nothing can win.

**The two numbers are not always in the same currency, and nothing errors when they are not.**
The ceiling comes from `get_entity_metadata`, whose configuration amounts are never FX-converted;
the CPC comes from `get_ads_perf`, which **auto-converts to USD as soon as the query covers more
than one profile**. A EUR store audited inside a multi-store run therefore compares a EUR ceiling
with a USD CPC — inventing a shortfall at one exchange rate and hiding a real one at another.
`bid_cap_shortfall` now requires both currencies and returns `not_comparable` unless they match,
which row 8 reports as a check to do by hand. **Never resolve it by converting**: audit that
store on its own instead.

**Row 8's structure, exactly.** Bid range is three fields, and reading them wrong is easy:

- `bidRangeStatus` — the switch. **When it is `0`, `bidRangeType` and `bidRange` do not appear in the
  response at all** — omitted, not `null`. An absent `bidRangeType` therefore means "no bid range
  set", never "unknown type".
- `bidRangeType` — `1` = 竞价系数 (bid coefficient: a multiplier of the base bid, `[0.5, 1.2]` =
  0.5x-1.2x; **not** a percentage), `2` = 固定值 (fixed bid in the store currency). It is **not** the
  enum of `numType` (按表现调预算的幅度, `1` = percentage / `2` = fixed amount; schedules use the same
  `numType` / `num` names). Do not carry a value across them.
- `bidRange` — an array of **exactly two** elements, `[min, max]`, with `min` strictly `< max`.
  Constraints per type: `1` requires each end in `0.01`-`100`; `2` requires each end `> 0` (the
  site's bid limits are checked downstream).

`bidRange` is **shared between 分时调价 (bid dayparting) and 按表现调价 (bid by performance)** — if
both are on, the one range constrains both. So a too-narrow range is not a problem of one action
space; say which of the two are actually on when recommending a change.

**`group_cpc` must actually be present for the `max < CPC` test to mean anything.** It is derived
from `sum(spend) / sum(clicks)` over rated campaigns, so a run whose input carries no clicks yields
`None` — and the rule must then say the check could not run, never silently fall through to the
generic "核对上限" line as though it had passed. Clicks are pulled on the MCP path and are easy to
omit on the Excel path; see [`data-sources.md`](data-sources.md).

The `max < CPC` test in the table is the one genuinely evidence-backed check here: a fixed-value
ceiling below the period's realised CPC means the AI is structurally unable to win the traffic it is
being judged on. Everything else on this row is "verify in the console", because the audit cannot see
the site minimum bid or the account's bid history.

**The Excel path renders this differently.** A workbook export shows a single `竞价范围` cell holding
something like `110` or `COEFFICIENT:~1.2`. That is a display string, not the API structure — you
cannot reliably recover `bidRangeType` and `[min, max]` from it. On the Excel path, echo the cell
verbatim, say it could not be decomposed, and ask for verification in the console.

---

## 【复盘】 — template

```
【复盘】{cadence_clause}。重点看目标达成、销量是否增长或订单效率是否改善，不因单周波动频繁改目标。{escalation_clause}
```

| Slot | Rule |
|---|---|
| `cadence_clause` | `total_orders >= review_orders_floor` -> 按 {review_days_normal[0]}-{review_days_normal[1]} 天复盘 · otherwise -> 订单量不足 {review_orders_floor} 单，延长到 {review_days_low_volume[0]}-{review_days_low_volume[1]} 天复盘 |
| `escalation_clause` | when 【拆组】 did **not** recommend a split: 若连续两个完整周期仍为"差"，再按投放类型和 ACOS 区间拆组。 · when it did: omit |

---

## Low-spend campaigns are diagnosable, not disposable

B2 excludes campaigns below `min_spend` because their metrics cannot carry a grade. That is correct
for grading and wrong as a place to stop: across the two live accounts low spend accounted for 69%
and 41% of all managed campaigns. Reporting "320 campaigns spent too little to judge" and moving on
discards the largest part of the account.

`scored.json` carries a per-group rollup in `low_spend_count`, `low_spend_classes` and
`low_spend_causes`. The first split is the one that matters:

| Class | Test | What it means |
|---|---|---|
| **预算封顶** | serving status is out-of-budget, or `out_of_budget_minutes > 0` | The money *was* spendable; the budget is the ceiling. Raise the budget, do not touch bids |
| **花不出去** | anything else | The budget was there and went unspent. Look at what is stopping delivery |

For 花不出去, the group's own configuration supplies the candidate causes, in this order:

1. `bid_range` carries a `max` — the cap may sit below the clearing price
2. `budgetRedistributeStatus` is off — budget cannot flow to the campaigns that have demand
3. 分时预算 / 按表现调预算 are on — **worth opening, not a finding.** The platform does not return
   whether an automation runs in AI or rule mode, so a badly written rule cannot be diagnosed here
4. Only when none of the above matched: the objective is 保持订单稳定, which is conservative by
   design. This one keys off `target_type` alone and fires on every such campaign, so it is a
   fallback explanation and must never crowd out a concrete cause

**Report causes with counts, never as prose.** "193 条未发现具体配置成因" is honest; turning the same
tautology into 193 individual findings is not.

## What this skill must not do

- **Never apply anything.** This is a read-only audit. Every output is a recommendation for a human
  to execute. If the user wants a change applied, hand off to `sparkx-edit-ai-group` (group config)
  or `sparkx-edit-ads` (campaign-level), which carry their own confirmation flows.
- **Never recommend keyword- or bid-level actions.** The unit of this audit is the managed group's
  configuration. "Lower the bid on keyword X" is a different skill's job, and an audit that drifts
  into it stops being reproducible.
- **Never grade a group whose objective is `targetType=4`.** List it as needing an objective
  reselected.
