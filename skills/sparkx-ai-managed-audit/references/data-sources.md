# Data Sources: MCP First, Excel as Fallback

## Which path

**Default to MCP.** It needs no export, no upload, returns only the fields the audit uses, and
cannot drift out of date. Take the Excel path only when one of these is true:

- the user supplied a workbook in this turn and asked for it to be used
- `get_ads_perf` or `get_entity_metadata` returns an auth or permission error for the profiles in scope
- the audit period falls outside the performance tool's lookback window

State which path was used in the output. A mixed run — some groups from MCP, some from a file — is
allowed only if you say so, and never join a metric from one source to a config from the other for
the same campaign.

---

## Path 1: MCP

### The call split that matters

`get_ads_perf` carries most of the managed-group **configuration** as selectable dimensions, not
just metrics. That means **grading needs only `get_ads_perf`** — two calls, one per period — and the
metadata call is needed only for the *recommendation* stage, and only for groups that actually have
a 差 campaign.

| Stage | Call | default (`poorOnly`) | `scope=all` |
|---|---|---|---|
| Grading (steps A-D) | `get_ads_perf` × 2 (current period, compare period) | all campaigns in scope | same |
| Recommendations (step 4) | `get_entity_metadata` `aiGroup` × 1 | groups with a 差 campaign, **plus any group whose `disposition` is 停投 or 收紧目标** | **every group in range** |
| Exclusion B3 fallback | `get_operation_log` | only if the AI-date dimension comes back empty | same |

The disposition clause is not optional and not a `scope` setting: whether a group earned its spend
back is decided before and independently of its grade, and a group that did not needs its bid range
and budget to say anything useful about it. `scope=all` promises a recommendation for every group,
so it must pull metadata for every group — a bid-cap or low-spend finding computed without
`bid_range` is a recommendation with a silent hole in it.

Do not query metadata for every group up front. On a large account most groups have no 差 campaign,
and their configuration is never used.

### `get_operation_log` with `entities: ["aiGroup"]` behaves unlike the rest of that tool

Measured 2026-11-30 across ~200 authorized stores. Read this before using it for anything beyond
B3's fallback:

- **`operationType` and `changeField` filters are silently ignored.** A call passing
  `operationType: {"operator": "IN", "values": [...5 values...]}` returned all 67 operation types,
  with no warning in `meta.hint`. The tool's own description says aiGroup queries "ignore page and
  return limited results"; the filters go the same way. **Filter in post, and never read an absent
  operation type as evidence it did not happen** until you have checked without the filter.
- **Rows carry no `profileId` and an empty `countryCode`.** A multi-store call returns one
  undifferentiated stream, so an event cannot be attributed to a store. Query per store when
  attribution matters.
- **`pageSize` caps at 10000 for aiGroup and truncation is common.** 10000 rows covered only
  **9-11 days** for 100 stores, because `changeField: acos` alone was 3,245-4,487 of them. Check
  the date span of what came back before treating a count as a rate.
- **Membership events carry empty values.** `addCampaigns` / `delCampaigns` tell you *that* a
  group's membership changed and *when*, with `previousValue` and `newValue` both `""`. Which
  campaigns moved has to be reconstructed by diffing `campaign.aiGroupId_` across days.
- **Some no-op writes are logged**, with `previousValue == newValue` (53 of 490 rows on one
  store). Drop them before counting.

The operation types that matter here, and what they are actually called:

| What | `operationType` | `changeField` |
|---|---|---|
| Target ACOS changed | `The target value of managed group AI has been adjusted` / `Set the target value of managed group AI` | `acos` |
| Objective changed | `The objective of managed group AI has been adjusted` / `Set the objective of managed group AI` | `optimizeType` |
| Bid ceiling value changed | **`Set max bid`** | `bidRangeMax` |
| Bid range switched on/off | `Enabled bidding range` / `Disabled bidding range` | `bidRangeStatus` |
| Campaigns joined / left a group | `Added campaigns to the managed group` / `Removed campaigns from the managed group` | `addCampaigns` / `delCampaigns` |

`Set max bid` is **not** in `sparkx-query-operation-log`'s operation-type table, which lists only
the `Enabled`/`Disabled bidding range` pair. It exists and it carries the before/after ceiling
(`'0' -> '5.70'`), so a bid-cap change is recoverable. Treat that table as incomplete rather than
exhaustive.

### Call 1 and 2 — performance, one per period

Two separate calls with identical `metrics` and dimensions, different date ranges. `get_ads_perf`
returns **no growth-rate, delta or period-comparison field of any kind** — every rate is derived,
per step A of [`scoring.md`](scoring.md), which owns those semantics (zero denominators, MISSING vs
zero, why ratios are never averaged). The entity-alignment procedure is in
`sparkx-query-ads-performance`'s
[`example-period-comparison-top-movers.md`](../../sparkx-query-ads-performance/references/example-period-comparison-top-movers.md).

**Metrics:** `Spend`, `Sales`, `Conversions`, `Units`, `Clicks`, `ACOS`, `CPC`.

> **⚠️ There is no metric named `Orders`.** The customer-facing "订单数" maps to **`Conversions`** —
> requesting `Orders` fails the call outright. Rename it to `orders_current` / `orders_compare` only
> when building the standardized input below; never send `Orders` to the API.

`Clicks` and `CPC` are not used by the grade — they are required by the **recommendation** stage for
the bid-range ceiling check (`bidRangeType=2` with `max < CPC`). Pull them in the same call rather
than issuing a third one later.

Request `ACOS` per period rather than deriving it, and never average the two periods' ACOS.

**Campaign dimensions:**

| Audit input | Field | Notes |
|---|---|---|
| campaign id / name | `campaign.campaignId_`, `campaign.campaignName_` | these are **Amazon's** ids on this tool |
| ad type | `campaign.campaignType_` | `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay` — **gates the action-space table**, see recommendation-rules.md |
| targeting mode | `campaign.targetingType_` | `auto` / `manual` — feeds the target-harvest row |
| serving status | `campaign.campaignServingStatus_` | the source for `budget_constrained`. **Raw enum** — a live run returned `CAMPAIGN_STATUS_ENABLED` / `CAMPAIGN_PAUSED` / `CAMPAIGN_OUT_OF_BUDGET`, *not* the Excel export's display text (`Delivering` / `Out Of Budget`). Match on `OUT_OF_BUDGET` after upper-casing, never on one spelling |
| group membership | `campaign.aiGroupId_` | join key |
| campaign AI start | `campaign.campaignAiFirstOnDate_` | exclusion B3 tier 1 — **string, two shapes, mixed in one result set**; see below |

**Managed-group dimensions** (all available on this same call):

| Audit input | Field |
|---|---|
| group id / name | `aiGroup.aiGroupId_`, `aiGroup.aiGroupName_` |
| AI state | `aiGroup.aiStatus_` — `0` 未开启 / AI never turned on, `1` 已开启 / AI currently running, `2` 已取消 / AI turned off. **`2` is not "paused"**: the group ran and was switched off. Use the platform's own wording — these are the three options in its 托管组AI状态 filter |
| objective | `aiGroup.aiTargetType_` — `1` 推动增长 / Drive growth, `2` 保持订单稳定 / Optimize ROAS, `3` 活动冲量 / Promotion sales boost. **The two locales are not translations of each other** — `2` is "保持订单稳定" in Chinese and "Optimize ROAS" in English, confirmed on the platform 2026-11-30. Take the label from the `{field}Text` companion in the language you are answering in; never translate one side into the other, and never carry a remembered label (this file said "Maintain Stable Orders" for `2` until 2026-11-30). The bilingual pairs live in [`scoring.md`](scoring.md) step D |
| target ACOS | `aiGroup.targetAcos_` — **percentage scale**, `26` means 26% |
| AI personality | `aiGroup.aiPersonality_` — 1-5, render as the bare integer |
| group lifecycle dates | `aiGroup.aiGroupStatusOnDate_` (first on), `aiGroup.aiGroupLastStatusOnDate_` (last on), `aiGroup.aiGroupLastStatusOffDate_` (last off) |
| action-space switches | `aiGroup.bidPerformanceStatus_`, `bidAdPlaceStatus_`, `bidDaypartStatus_`, `budgetDynamicStatus_`, `budgetDaypartStatus_`, `budgetRedistributeStatus_`, `negativeTargetStatus_`, `targetHarvestStatus_`, `targetPausedAddStatus_`, `structPauseProductStatus_`, `structPauseCampaignStatus_` |

The list above is what the grade and the recommendations read; **it is not the whole set.** A live
`get_entity_metadata` read (2026-11-30) returned 16 `*Status` fields, including
`bidRangeStatus`, `bidAmazonBusinessStatus`, `bidPerformanceStrictAcosStatus`, `btbRangeStatus`,
`brandedStatus` and `negativeTargetBlackListStatus`, plus an
`actionSpaceIntensitySummary` object (`{"allSame": true, "intensity": 5}`) that no field list here
mentions. Flatten whatever comes back rather than keying off a fixed list, and **which switches
are present depends on the ad type** — on that run the 29 Sponsored Display groups carried only
`budgetRedistributeStatus` and `targetHarvestStatus`, matching the SD column of the action-space
table in `recommendation-rules.md`. An absent switch means "not applicable here", not "off".

Switch values are `0`/`1` except `targetHarvestStatus_` and `targetPausedAddStatus_`, which are
`0`/`1`/`2`. Mode resolution and what the `2` state means are in
[`recommendation-rules.md`](recommendation-rules.md) — this file only says where the values come from.

**Campaign date dimensions need per-value parsing.** `campaignAiFirstOnDate_` and its siblings come
back as **strings** in more than one shape. A live 513-campaign run returned ISO datetimes
(`"2026-04-30T14:47:31"`), the base skill documents `"20260101"` and `"2026-01-01"` mixed inside one
result set, and the Excel export renders `"2025-07-03 00:20:31"`. Empty and `null` also occur — in
that same run **27 of 500 campaigns (5%) had no date at all**, so the B3 fallback tiers are live
code, not dead code. Strip any time part, accept all three date shapes, and treat empty as MISSING. Parse each value on its own, never infer a shape from a
sibling row, and never normalise by stripping dashes. There is **no safe server-side date filter** on
these fields across campaigns — page to the end and compare client-side.
`parse_campaign_date()` in [`reference-implementation.py`](reference-implementation.py) handles
every shape observed so far; convert to `ai_on_days` before grading, since the grading rules take a
number and do not parse dates. (Portfolio dates are different — numbers, `YYYYMMDD`, `0` when unset.)

Pass `language` to match the user.

### Call 3 — managed-group configuration, only for groups with a 差 campaign

`get_entity_metadata`, `entity: aiGroup`, filtered to those group ids. This supplies the four things
the performance dimensions do **not** carry:

| Audit input | Field | Why it is not on the perf side |
|---|---|---|
| AI vs Rule mode | `aiAutomation` | **Returned by `get_entity_metadata`** — 106 of 172 groups carried it on a live run (2026-11-30); the rest were null. It is an object keyed by rule type, e.g. `{"2": {"status": 1, "updateBid": [[0.01, 0.1, …]]}}`, not a flat mode flag. Still **not usable in `select`**. Null means the mode is unavailable for that group, not that it is off |
| group size | `numCampaign`, `numProduct` | — |
| group budget | `totalDailyBudget` | read-only rollup. **Two budget fields exist and their labels are the opposite of what the names suggest**: `totalBudget` is labelled "Daily budget (enabled campaigns)" and `totalDailyBudget` "Daily budget (unarchived campaigns)". Read the label, not the name |
| bid range | `aiActionSettings.bidOptimization.{bidRangeStatus, bidRangeType, bidRange}` — **nested, not top level** | **These three are not top-level keys on the `aiGroup` row.** They sit inside `aiActionSettings.bidOptimization`, beside the action-space switches, and reading them off the row returns `None` on every group — which is indistinguishable from a tool that did not return them. On a live 495-group run (2026-12-02) 377 groups carried a `bidRange` there and 0 carried one at the top level. `bidRange` is an array and **its first element can be `null`** — a live run returned `[null, 5.5]` on all 139 groups that had one, i.e. a ceiling with no floor. Read the max as the **last** element, never assume `bidRange[0]` is a number |

Both objects are a projection of what is currently effective; the bid-range structure and the
absent-means-not-in-effect rule are in [`recommendation-rules.md`](recommendation-rules.md).

**Carry each `aiGroup` row's `currency` onto `bid_range`.** `get_entity_metadata`'s money —
budgets, bid ceilings — is configuration and is **never FX-converted**, so a bid ceiling is always
in that store's own currency while `get_ads_perf`'s CPC may have been normalized to USD. The
ceiling-vs-CPC check refuses to compare the two unless both currencies are present and equal, so
omitting this turns every bid-cap finding into "无法核验". A `USD` in `meta.currency` on this tool
can also mean "could not resolve" — prefer the per-row code.

Filterable fields on `aiGroup` are a **closed whitelist**. A field appearing in the response does not
mean you can filter on it. `get_entity_metadata` has **no** `language` parameter — localize its enums
from the `{field}Text` companions or that skill's own `metadata-enum-i18n.md`.

`aiGroup` returns `meta.currency` as `"USD"` with amounts **not converted**. Never label a
multi-store group budget as USD, and never sum budgets across profiles with different currencies.

---

## Standardized input contract

Everything above converges on **one row per campaign**, with the field names below. This is the only
shape the grading rules read, and it is the same on the MCP path and the Excel path — the two sources differ only in where each value comes from.

Build it explicitly. Do not grade raw MCP responses and hope the names line up.

### Identity and configuration — required

A missing value here is a **broken contract**, not a data condition: the scorer refuses to grade
anything and names the offending rows. Metrics may be MISSING; these may not.

| Field | Type | From (MCP) | From (Excel) |
|---|---|---|---|
| `campaign_id` | string | `campaign.campaignId_` | `广告活动ID` (strip `​`) |
| `campaign_name` | string | `campaign.campaignName_` | `广告活动` |
| `ai_group_id` | number | `campaign.aiGroupId_` | `托管组ID` |
| `ai_status` | 0/1/2 | `aiGroup.aiStatus_` | `托管组开关` (托管中 → 1) |
| `target_type` | 1/2/3/4 | `aiGroup.aiTargetType_` | `托管目标` (text → code) |
| `profile_id` | string | select `profile.profileId_`, read back as `profileId` | `profileId` (strip `​`) |
| `currency` | ISO code | **`meta.currency` of the `get_ads_perf` call** — not the profile's own code | the profile's currency |

`profile_id` is what binds a run to the customer it belongs to. A criteria file derived from a
customer carries `applies_to.profile_ids`, and the scorer **refuses to grade** when the input
contains a profile outside it — see [`criteria-schema.md`](criteria-schema.md). Built-in templates
are unbound and run anywhere.

A bare `profileId` is **not** a selectable field on `get_ads_perf` — it fails with
`unknown field 'profileId'`. Select `profile.profileId_`; the response key comes back as
`profileId`. Verified live 2026-11-30.

`ai_group_id` absent means **unmanaged** — the row is reported under `summary.unmanaged` and never
rolled up under a `null` group. `currency` absent blocks the spend threshold; pass
`--assume-currency` to proceed, which records a disclosure.

**`currency` is the currency the metrics are actually in, which is not always the store's own.**
`get_ads_perf` returns the profile's local code for a single-profile query and **auto-converts
every monetary metric to `USD` the moment the query covers more than one profile** — read it off
`meta.currency` and copy that onto each row, rather than looking the profile's currency up. Set it
from the profile only on the Excel path, where no conversion happens. Getting this backwards does
not raise: it compares a USD spend against a local-currency `min_spend`, and a USD CPC against a
local-currency bid ceiling (see `bid_range` below).

### Configuration — optional, drives recommendations

| Field | Type | From (MCP) | From (Excel) |
|---|---|---|---|
| `ai_group_name` | string | `aiGroup.aiGroupName_` | `托管组名称` |
| `campaign_type` | enum | `campaign.campaignType_` | `广告类型` |
| `targeting_type` | `auto`/`manual` | `campaign.targetingType_` | `投放类型` |
| `target_acos_pp` | pp | `aiGroup.targetAcos_` (already pp) | `目标ACOS` × 100 |
| `ai_personality` | 1-5 | `aiGroup.aiPersonality_` | `AI人格` |
| `ai_on_days` | days | see exclusion B3's four tiers | `AI最近开启时长` |
| `campaign_ai_first_on_date` | date | `campaign.campaignAiFirstOnDate_` | `AI首次开启时间` |
| `ai_group_status_on_date` | date | `aiGroup.aiGroupStatusOnDate_` (`get_ads_perf` dimension) or `aiGroup.statusOnDate` (`get_entity_metadata`) | *(group level — join it on)* |
| `delivery_status` | string | `campaign.campaignServingStatus_` | `投放状态` |
| `action_space` | object | the 11+ `aiGroup.*Status_` switches **and the `<space>AiPersonality` value beside each one**, paired with `aiAutomation` mode | the 11 `N`/`AI`/`RULE` columns |

**Keep the `<space>AiPersonality` keys, not just the `*Status` ones.** The platform splits AI personality across the action spaces — a group's settings page reads 「AI人格已经拆分到 12 个行动空间，你可以逐项决定」 — so `aiGroup.aiPersonality_` is a default, not the whole setting. Dropping them costs `personality_spread` its evidence and the finding degrades from "no space on any group was ever judged separately" to "every group is on the default", which is a much weaker claim. A live run (2026-12-02) carried 2,958 such values across the 315 groups whose ad type exposes them; the 90 Sponsored Display groups expose none, and absent is not a value.

**`action_space` is a property of the group, replicated onto each of its campaign rows.** Anything that counts settings must read it once per group — counting it per row multiplied those 2,958 values into 34,770 on the first attempt.
| `bid_range` | object | `bidRangeStatus` / `bidRangeType` / `bidRange` from metadata, **plus that row's own `currency`** | `竞价范围` (rendered string, not decomposable) |

`ai_on_days` MISSING is **not** treated as "long enough" — the row is excluded with reason
"AI开启时长不可得，无法判断" so it shows in the exclusion report.

**Carry the two date fields even when `ai_on_days` is present.** Given the period end date, B3's
tiers fill a missing `ai_on_days` from `campaign_ai_first_on_date`, then from
`ai_group_status_on_date`. Omitting them costs real coverage: on a live account 17 campaigns were
excluded as unjudgeable while their group's first-on date sat one join away, and supplying it graded
all 17. The group-level tier is disclosed automatically, because it overstates any campaign that
joined the group late.

### Metrics — two values each, one per period

| Field pair | Metric | Scale |
|---|---|---|
| `spend_current` / `spend_compare` | `Spend` | currency |
| `sales_current` / `sales_compare` | `Sales` | currency |
| `orders_current` / `orders_compare` | **`Conversions`** | count |
| `units_current` / `units_compare` | `Units` | count |
| `clicks_current` / `clicks_compare` | `Clicks` | count |
| `acos_current_pp` / `acos_compare_pp` | `ACOS` | **percentage points** — MCP is already pp; Excel is decimal, × 100 |

**Two optional inputs that are not metrics pairs**, both read by the scorer and neither derivable
from the table above:

| Field | Where it comes from | What goes missing without it |
|---|---|---|
| `cpc_current` | optional. Omit it and the scorer derives the row's CPC from `spend_current` / `clicks_current`, the same way the group's `group_cpc` is derived. Supply it only when you already hold a CPC in the **same currency as `bid_range`** | nothing — but a hand-supplied value in another currency defeats the currency guard, so prefer omitting it |
| `out_of_budget_minutes` | optional. `budgetUsage.outOfBudgetMinutes` from `get_entity_metadata` `entity: campaign` with `budgetUsageDateStart` / `budgetUsageDateEnd` over the audit period (see the retired-metric note below) | the sharper read of `budget_constrained`. The verdict still comes from `campaign.campaignServingStatus_`, so the check does not go silent — it just stays at the coarser signal |

### Growth rates — do not supply on the MCP path

`orders_growth_rate`, `spend_growth_rate`, `units_growth_rate`, `sales_growth_rate`.

**Leave these out when coming from MCP.** The scorer derives each from its `*_current` / `*_compare`
pair with the zero-denominator rules in [`scoring.md`](scoring.md) step A. Supplying a
hand-computed rate overrides that derivation and is how the division-by-zero traps get reintroduced.

Only the Excel path supplies them, because that export already carries them as columns.

### Joining the two periods

Follow the base skill's
[`example-period-comparison-top-movers.md`](../../sparkx-query-ads-performance/references/example-period-comparison-top-movers.md)
for paging, entity alignment and the date-range caps. Two things specific to this audit:

- Join on `campaign.campaignId_`. A campaign present in only one period has no valid growth rate —
  the MISSING case, not zero.
- Attach the managed-group dimensions from the **current** period's row. A campaign that changed
  groups mid-period cannot be attributed cleanly; say so rather than picking one.

### Unmanaged campaigns

If a campaign has no `aiGroupId_`, it is not under AI management — exclude it from the audit and
report the count separately. Unmanaged spend is a real finding, but it is not a grade.

**`get_ads_perf` signals this with the integer `0`, not with null.** A live run returned
`aiGroupId: 0` on all 23 unmanaged campaigns of one profile, together with a null
`profile.profileId_`, `aiStatus` and `aiTargetType`. A test that only looks for null or empty
lets those rows through and the roll-up then invents a group whose id is `0` holding every
unmanaged campaign on the account. Use `is_unmanaged()` from
[`reference-implementation.py`](reference-implementation.py), which treats `0` as the sentinel.
Verified live 2026-11-30.

### What MCP does not give you

| Workbook column | Status |
|---|---|
| `预算活跃时间均值(过去7天)` | **Being retired from the platform**, together with `预计错过的销售/点击/展示(过去7天)`. It was never in either tool's field reference either. Do not build on it. `budget_constrained` comes from `campaign.campaignServingStatus_`; for a sharper read, pull `get_entity_metadata` `entity: campaign` with `budgetUsageDateStart` / `budgetUsageDateEnd` over the audit period and use `budgetUsage.outOfBudgetMinutes` — see `sparkx-query-entity-metadata`'s `budget-usage.md`. Say which signal was used |
| `标签` | Campaign tags are not part of the grade; pull only if the user asks to group by them |

---

## Path 2: Excel fallback

The export the source workflow uses has ~104 columns. The audit needs 20. Map these; ignore the rest.

| Audit input | Workbook column | Conversion |
|---|---|---|
| campaign id / name | `广告活动ID`, `广告活动` | ids carry a zero-width space prefix — strip `​` before joining |
| ad type | `广告类型` | → `campaignType` |
| targeting mode | `投放类型` | `auto` / `manual` |
| serving status | `投放状态` | `Out Of Budget` / `Portfolio Out Of Budget` → `budget_constrained` |
| profile / country | `profileId`, `店铺`, `国家` | `profileId` carries the zero-width prefix too |
| group id / name | `托管组ID`, `托管组名称` | |
| group AI state | `托管组开关` | 托管中 → on |
| objective | `托管目标` | text → `targetType` |
| target ACOS | `目标ACOS` | **decimal** → ×100 for pp |
| personality | `AI人格` | integer |
| campaign AI start | `AI首次开启时间` | campaign-level. Excel renders a datetime (`2025-07-03 00:20:31`), not the API's mixed shapes — take the date part, then convert to `ai_on_days` |
| campaigns in group | `托管组广告活动数` | |
| ACOS current / compare | `ACOS(当前周期)`, `ACOS(对比周期)` | **decimal** → ×100 for pp |
| spend / orders / units / sales, both periods | `花费(...)`, `订单数(...)`, `销量(...)`, `销售额(...)` | |
| clicks, both periods | `点击量(当前周期)`, `点击量(对比周期)` | **easy to forget** — without it `group_cpc` is undefined and the bid-range ceiling check cannot run |
| growth rates | `花费(环比增长率)`, `订单数(环比增长率)` | **decimal, and pre-computed here** — the MCP path has no equivalent |
| action space (11 switches) | `广告位调价` … `暂停广告活动和广告组` | `N` / `AI` / `RULE` map straight to the three modes |
| bid range | `竞价范围` | a **rendered** value such as `110` or `COEFFICIENT:~1.2` — not the MCP structure; see recommendation-rules.md |

**Parity with the MCP path is the test.** Both paths feed the same standardized input, so a column
missing here is not a smaller audit — it is a check that silently does not run. `点击量` is the one
that bites: the grade never touches it, so its absence passes every test until a bid-range
recommendation quietly skips its only evidence-backed branch.

**Ignore any grade column the workbook already contains** when producing a fresh audit — recompute
from the criteria file. Use it only for the round-trip check in [`criteria-schema.md`](criteria-schema.md).

**Zero-width spaces.** Id columns in this export are prefixed with `​`. A join that does not
strip it silently matches nothing and produces an audit where every campaign looks unmanaged.

**A standard embedded as an image** in an `AI成功标准` sheet is a criteria source, not audit data.
Convert it once per [`criteria-schema.md`](criteria-schema.md); do not re-read it every run.
