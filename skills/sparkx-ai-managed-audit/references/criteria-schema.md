# Criteria File: Schema and Selection

An audit is only meaningful against a stated standard. This skill never grades against an implicit
one — it always resolves a criteria file first, names it in the output, and refuses to proceed if
resolution fails.

## Resolution order

1. **A file the customer supplied this session** (their own YAML, or a standard extracted from a
   workbook / screenshot — see "Extracting a customer standard" below). Always wins.
2. **A stored file for this customer**, passed by path from wherever that customer's standards are
   kept — **outside this skill**, see "Where customer standards live" below.
3. **A built-in template the user picked by name**, from [`criteria/`](criteria/).
4. **Nothing resolved** -> do not grade. Show the three templates with a one-line summary each and
   ask which to use, or offer to convert the customer's own standard. Never silently fall back to
   `default-balanced`.

**Never reuse one customer's saved standard for another customer.** Every company has its own way
of judging success, so a standard is meaningful only for the account it was elicited from.

Two things enforce this, and only the second is a mechanism:

1. A slug match authorises step 2; a near-miss (`acme` vs `acme-us`) is not a match — ask.
2. **`applies_to.profile_ids` binds the file to its account.** The scorer refuses to grade when the
   input contains a profile outside that list, and refuses when rows carry no `profile_id` at all.
   Filename discipline is not a safeguard — the filename is whatever the caller typed.

Set `applies_to` on every customer-derived file at onboarding. Built-in templates deliberately
leave it out: they are generic starting points, not anyone's standard.

Whatever resolves, **name it in every output**: `评级标准：default-balanced v1 (内置模板)` or
`评级标准：<客户标识> v2（客户提供）`. A grade without a named standard is unfalsifiable.

## Built-in templates

| File | Tolerance | Min spend | Min AI days | Shape |
|---|---:|---:|---:|---|
| [`criteria/default-balanced.yaml`](criteria/default-balanced.yaml) | 5 pp | 10 | 7 | The generic starting standard; both lines have all five bands |
| [`criteria/profit-strict.yaml`](criteria/profit-strict.yaml) | 2 pp | 20 | 7 | Cost control: tighter target tolerance, ACOS decline required on the growth line |
| [`criteria/growth-aggressive.yaml`](criteria/growth-aggressive.yaml) | 8 pp | 5 | 14 | Volume first: wider tolerance, sales growth carries the most weight |

> **All three are parameter variants of one real standard, not researched industry benchmarks.**
> They have not been validated against outcome data for any customer. Present them as starting
> points to adjust, never as "the industry standard for your category". If a customer asks which one
> fits them, ask about their gross-margin ceiling and whether the account is in a growth or harvest
> phase, and offer to tune the numbers rather than guessing.

### Where customer standards live

**Never write a customer's standard into this skill's `references/criteria/` directory.** That
directory ships with the skill and is published to a public repository; a file named after a
customer, or carrying their profile ids, store names or product names, leaks them the moment the
skill is released.

Keep customer standards in a location the customer's own team controls — a working directory next
to the audit data, an internal repo, wherever their account config already lives — and read it from
there. A customer standard lives wherever the customer keeps it, so nothing needs to be copied
in. The same rule covers everything else the audit touches: **no customer name, store name, brand,
product name, campaign name or profile id belongs in a file under this skill** — including in code
comments, examples and test fixtures.

The one sample under `criteria/samples/` is de-identified and bound to a placeholder profile id
precisely so it cannot grade a live account.

### Tuning a template: `extends`, not copy-paste

A customer almost never needs a standard built from nothing — they need one of the three with two or
three numbers moved. **Do not copy a template and edit it.** A copied file is 80-110 lines, of which
maybe three differ, and the other hundred silently stop tracking the template when it improves.

Write only the deltas:

```yaml
name: acme-2026
label: ACME 控本（自定）
version: "1"
source: customer
extends: profit-strict          # inherit everything below, then override

applies_to:                     # required on a customer file; never inherited from the parent
  label: ACME / US
  profile_ids: ["<profile id>"]

conditions:
  tolerance_pp: 3               # 毛利上限 32%，比模板的 2pp 略松

recommendations:
  split_min_campaigns: 4
```

**Merge rules:**

- Mappings merge key by key, so untouched settings keep tracking the parent.
- **Lists replace wholesale.** A `rules` list is one ordered decision table evaluated top-down;
  half-overriding it would produce a table whose bands no longer line up. Changing one band means
  restating that line's whole `rules` list — deliberately awkward, because it is the one edit that
  deserves a second look.
- `applies_to` is **never** inherited. A parent's account binding must not silently authorise a
  child on that account.

### The knobs worth turning

Roughly in the order customers actually ask for them:

| Knob | What it does | Sane range |
|---|---|---|
| `conditions.tolerance_pp` | How far over target ACOS still counts as attained | 2-8 pp |
| `exclusions.min_spend` | Below this, there is not enough data to judge | 5-50, in `currency` |
| `exclusions.min_ai_on_days` | Below this, AI has not had time to act | 7-14 |
| `recommendations.split_*` | How mixed a group must be before a split is suggested | 3-8 campaigns / 10-20 pp |
| `recommendations.review_days_*` | Review cadence | matches how often they actually look |
| `recommendations.personality_stretch` | Set equal to `personality_default` to forbid the 4 recommendation | — |
| `recommendations.function_markers` | Their campaign-naming convention, if they have one | optional |
| a band's thresholds | Only when the distribution is visibly wrong for them | last resort |

**Record why in a comment next to each override.** "毛利上限 32%，所以容差收到 3pp" is what makes the
file maintainable when someone asks six months later whether it can be loosened.

### Check it before it grades anything

Split by who checks what. **`audit()` in [`reference-implementation.md`](reference-implementation.md)
enforces the first group and raises** — it will not grade at all when one of these fails:

**账户绑定与输入契约（代码强制，`audit()` 抛错）**

- 绑定账户的标准：本账户放行；拒绝用到别的账户
- 缺 `profile_id` 时拒绝而非放行（但未托管行没有 profile 不算违规，托管行缺 profile 仍要报）
- 内置模板不绑定账户，任何账户可用
- 零宽空格不影响账户比对
- 输入契约缺字段时拒绝评级；未托管活动不要求组字段，托管活动仍要求

**结构与发布（没有代码在管，必须自己走一遍）**

- `extends`：覆盖值生效；未覆盖的继承自模板；整张档位表继承
- `extends`：父模板的账户绑定**不下传**——子文件必须自己声明 `applies_to`
- 档位分数必须自上而下递减
- 最后一条必须是无条件兜底
- 拒绝未知指标（新指标要同时改 `scoring.md` 和参考实现）
- 客户标准必须绑定账户
- 发布前：skill 包内不含绑定真实账户的标准；`references/criteria/` 下无账户绑定文件

The account binding is the one that matters most: it is what stops one customer's standard from
being applied to another customer's account. A standard that names a `profile_id` grades only that
account, and `audit()` raises rather than warning — a mismatch noted at the bottom of a report has
already been read by then. **A built-in template inherited via `extends` passes its bands down but
not its binding**, so a customer file must declare `applies_to` itself; that one is on you.

Then resolve `extends`, read the effective band structure per objective line, and refuse the file on:

incoherent band ordering (scores must fall top to bottom, since first match wins), a missing
unconditional final rule, unknown metrics in a condition term, a missing currency, and a
`source: customer` file with no `applies_to`. It needs no data, so it can run the moment the file
is written.

The same validation runs automatically before any real grading — a file that cannot pass it never
produces a grade.

### Samples are not templates

[`criteria/samples/`](criteria/samples/) holds verbatim ports of specific customers' standards. They
exist as **regression fixtures** — rows those customers already graded themselves are the only
labelled test data this skill has — and as worked examples of what a converted standard looks like.

A sample is **never** offered as a template and **never** applied to a live account. It carries
`source: customer` and the original's own quirks: `source-standard-v1.yaml`, for instance, has no
score-4 band on the growth line, which `default-balanced` deliberately fixes. Copying it onto an
account would import a defect along with the thresholds — and its `applies_to` placeholder makes the
scorer refuse anyway.

## Schema

```yaml
# Identity — appears verbatim in output, so make it recognisable
name: default-balanced          # required, slug
label: 通用均衡版                 # required, human-readable
version: "1"                    # required, string
source: built-in                # built-in | customer | derived
currency: USD                   # currency that min_spend is denominated in

# applies_to — OMIT on built-in templates; REQUIRED on anything derived from a customer.
# Binds this standard to the account it was elicited for. The scorer refuses to grade when the
# input contains a profile outside the list, which is the only real defence against one
# customer's standard being pointed at another's account.
# applies_to:
#   label: <account this standard was elicited from>
#   profile_ids: ["<profile id>"]

# Step B — exclusions
exclusions:
  require_ai_on: true           # B1: drop aiStatus == 0 (未开启) and == 2 (已取消)
  min_spend: 10                 # B2: drop spend_current < this (in `currency`)
  min_ai_on_days: 7             # B3: drop ai_on_days < this

# Step C — atomic condition thresholds
conditions:
  tolerance_pp: 5               # C1: acos_current_pp - target_acos_pp <= this

# Step D — grade tables. Keys are objective lines, values are ordered rules.
# Each rule: {score, grade, all: [...]} or {score, grade, any: [...]}
# `all` = every term must hold; `any` = at least one must hold.
# Rules are evaluated top down; the first match wins. The last rule must be
# unconditional (`always: true`) so every campaign lands somewhere.
lines:
  efficiency:                   # targetType 2 — 保持订单稳定
    order_override: true        # C4 order-count short-circuit (efficiency line only)
    rules:
      - score: 5
        grade: 卓越
        all: [ai_target_met, "order_spend_delta >= 0.2", "orders_growth_rate > 0"]
      - score: 4
        grade: 优秀
        all: [ai_target_met, "order_spend_delta > 0.1", "order_spend_delta < 0.2"]
      - score: 3
        grade: 良好
        all: [ai_target_met, "order_spend_delta > 0"]
      - score: 2
        grade: 一般
        any: [ai_target_met, "order_spend_delta > 0"]
      - score: 1
        grade: 差
        always: true

  growth:                       # targetType 1 and 3 — 推动增长 / 活动冲量
    order_override: false
    rules:
      - score: 5
        grade: 卓越
        all: [sales_growth, ai_target_met, acos_down]
      - score: 3
        grade: 良好
        all: [sales_growth]
        any: [ai_target_met, acos_down]
      - score: 2
        grade: 一般
        any: [sales_growth, acos_down]
      - score: 1
        grade: 差
        always: true

# Recommendation thresholds — consumed by recommendation-rules.md
recommendations:
  split_min_campaigns: 5        # suggest splitting a group only at or above this size
  split_acos_spread_pp: 15      # ...and only when in-group ACOS spread reaches this
  personality_default: 3        # baseline AI personality to recommend
  personality_stretch: 4        # only when the stretch preconditions hold
  review_days_normal: [14, 21]  # cadence when total_orders >= review_orders_floor
  review_days_low_volume: [30, 45]
  review_orders_floor: 5
```

### `labels:` — optional, for scores no rule produces

Every grade label normally comes from the `rules` entry that produced it, so a customer's own names
flow through untouched. Two outcomes have no rule: score `0` (不符合 AI 托管逻辑) and the exclusion
reasons. Name them here if the customer's vocabulary differs:

```yaml
labels:
  0: 不符合AI托管逻辑        # omit and the built-in name is used
```

Leaving it out is normal and never blocks grading. It exists because three early-return branches
used to hard-code their labels, so a customer whose score-2 band is called `CUSTOM-2` saw `Fair` on
the override path and `CUSTOM-2` everywhere else — one report, two naming schemes.

### Allowed condition terms

A rule term is either a bare atomic flag or a `"<metric> <op> <number>"` string. Nothing else is
valid — a criteria file cannot introduce a new metric without a matching change to
[`scoring.md`](scoring.md) and [`reference-implementation.md`](reference-implementation.md).

| Bare flags | Comparable metrics | Operators |
|---|---|---|
| `ai_target_met`, `sales_growth`, `acos_down` | `order_spend_delta`, `orders_growth_rate`, `spend_growth_rate`, `units_growth_rate`, `sales_growth_rate`, `acos_current_pp`, `ai_target_gap` | `>`, `>=`, `<`, `<=`, `==` |

A term whose metric is MISSING evaluates to **false**, never to an error and never to true.

**`sales_growth` and `sales_growth_rate` are different things** and the naming is a trap.
`sales_growth` is the boolean "did **unit** sales grow" (it reads `units_current` vs
`units_compare`, matching the source standard's 销量增长); `sales_growth_rate` is the revenue
growth rate derived from `sales_current` / `sales_compare`. If you want the magnitude behind
`sales_growth`, the matching metric is **`units_growth_rate`**, not `sales_growth_rate`.

## When the customer has no standard

Most customers do not have a written one. That is the normal case, not an obstacle — they almost
always have the *inputs* to a standard, just not in rubric form.

**Never ask a customer to design a scoring rubric.** "怎样算成功，您给个标准" puts the hardest part of
the work on the person least equipped to do it, and what comes back is usually a single ACOS number
with no bands, no exclusions and no objective split. Ask about the business instead, then derive.

### Five questions that produce a standard

| # | Ask | What it sets |
|---|---|---|
| 1 | 这些产品的毛利结构大概什么水平？广告成本占到多少你就不赚钱了？ | The **ceiling**. Target ACOS must sit below it; it also sanity-checks the targets already configured on the groups |
| 2 | 这个账户现在主要是抢份额，还是守利润，还是清库存？ | Which **template** to start from, and whether the growth or efficiency line dominates |
| 3 | 现在托管组上设的目标（推动增长 / 保持订单稳定）和你刚说的阶段对得上吗？ | Whether the objective assignment is itself a finding — often the first real problem found |
| 4 | 一个活动调整之后，你一般会等多久才判断有没有效果？ | `review_days_*` and `review_orders_floor` |
| 5 | 什么情况下你会说"这条活动不行了，得处理"？ | Their implicit 差 threshold, in their own words |
| 6 | 你们的广告活动命名有规律吗？比如从名字能不能看出这条是品牌词、大词还是自动？ | `function_markers` — optional, see below |

Question 6 is worth asking but **never worth pushing**. If the answer is "没什么规律" or the examples
they give are inconsistent, leave `function_markers` out: the split decision falls back to the
coarse `auto` vs `manual` split, which needs no configuration and is never wrong, only less
specific. A half-right marker map is worse than none, because it silently mis-buckets campaigns and
then reports a confident split recommendation built on it.

When they *do* have a convention, collect it as fragments, not as a taxonomy — the fragments are
what actually appear in their campaign names:

```yaml
recommendations:
  function_markers:
    品牌防御: ["品牌词", "brand"]
    核心精准: ["精准", "大词", "核心"]
    竞品防御: ["竞品", "定点ASIN"]
    自动探索: ["自动", "宽泛", "捡漏"]
```

Then verify it the same way as the thresholds: run it and show them which campaigns landed in which
bucket. Mis-bucketed names are obvious to the customer and invisible to you.

Question 5 is the most productive one. Answers like "花了钱一单没出" or "ACOS 比目标高十个点以上" map
directly onto the atomic conditions, and they reveal what the customer actually watches — which may
not be what the default template weights.

### Then calibrate against their own data, not against agreement

Do **not** ask them to approve a YAML file. Do this instead:

1. **Derive a draft** from the five answers: pick the closest template, override the thresholds the
   answers pin down, leave the rest at the template's values.
2. **Run it on a period they already know well** — last month, ideally one they have opinions about.
3. **Show the distribution and the 差 list**, not the rules. Ask one question: 这个"差"的名单，和你自己
   的判断差得多吗？
4. **Work backwards from the disagreements.** A campaign they consider fine but the draft graded 差
   is worth more than an hour of rule discussion — it localises exactly which threshold is wrong.
   Adjust that threshold, re-run, show the delta.
5. **Stop when the 差 list stops surprising them.** Then save it with `source: customer`.

Two iterations is typical. This is faster than designing rules up front and it produces a standard
the customer will defend, because they arrived at it by correcting concrete verdicts rather than by
approving abstractions.

### What to write down alongside the numbers

Record **why** each overridden threshold has its value, in the YAML comments — "毛利上限 32%，所以目标
ACOS 不超过 26%" is what makes the file maintainable six months later when someone asks whether it
can be loosened. A criteria file full of unexplained numbers decays into folklore.

If the customer cannot answer question 1 (margin), say so in the output and keep the margin-ceiling
clause in every 【目标】 recommendation. Do not substitute a guess.

## Extracting a customer standard

Customers usually hand over their standard as a screenshot pasted into a spreadsheet tab, not as
structured data. The source workbook for this skill, for instance, keeps its whole standard in two
PNGs embedded in an `AI成功标准` sheet.

Convert it **once**, at onboarding:

1. Read the image(s) and the grade formulas, if the workbook has a computed grade column.
2. Write a `<customer-slug>.yaml` with `source: customer` and `applies_to`, **outside the skill
   directory** — see "Where customer standards live".
3. **Round-trip check before use**: run the new file against rows the customer already graded
   themselves and confirm every grade matches. If the workbook has its own grade column, that is a
   free labelled test set — use it. Report any mismatches to the customer rather than picking a
   side yourself.
4. Keep the file. Never re-read the images on subsequent runs.

Step 3 is not optional. An OCR slip on a threshold (`>=20%` read as `>20%`) changes grades silently
and will not show up any other way.

If the customer's standard uses a condition this schema cannot express, say so explicitly and name
the gap. Do not approximate it with the nearest available term and grade anyway.
