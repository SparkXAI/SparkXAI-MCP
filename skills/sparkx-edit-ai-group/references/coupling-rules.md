# Action-space & budget coupling rules (SP / SB / SD)

The first bullets cover SP/SB `aiActionSettings`; sections further down also cover SD and
the group-total-budget behavior. `aiActionSettings` is not just on/off switches - several switches are meaningless (or
fail / fall back to unintended defaults) unless you also send their companion fields.
When enabling one, include the whole set. These are front-end-enforced linkages; MCP
won't enforce them, so you must. (Exact field names: `field-reference.md`.)

- **Dynamic budget** (`budgetDynamicStatus=1`) -> also `numType`
  (`1`=percentage / `2`=fixed) and `num` (the value); single-group and batch paths use the
  same names. **SP/SB only** - SD rejects a non-zero `budgetDynamicStatus` and any
  `numType`/`num`. Value bounds: `num > 0`; `numType=1` (percentage)
  `num <= 1000`; `numType=2` (fixed) `num <= 100000`.
  **Use percentage mode (`1`) whenever the operation spans stores in different currencies** -
  a fixed amount has no single meaning across currencies, and nothing on the backend stops
  you from applying one uniformly. If the user asks for a fixed increase across a
  mixed-currency set, either convert per store and write per store, or switch them to a
  percentage and say why.
- **Bid range** (`bidRangeStatus=1`) -> also `bidRangeType` and `bidRange` `[min,max]`
  (array length exactly 2, both ends numbers, **min strictly < max** - equal ends are rejected with
  `Parameter 'aiActionSettings.bidRange' min must be less than max when bidRangeStatus=1`, so
  "pin the bid to exactly X" cannot be expressed as `[X, X]`; say so rather than widening the
  range yourself). Each end is bounded by `bidRangeType`:
  - `bidRangeType=1` (coefficient): each end `0.01`-`100`.
  - `bidRangeType=2` (fixed bid, marketplace currency): each end `> 0`; the site's own min/max
    bid limits are checked downstream.

  Changing only `bidRangeType` re-checks the existing `bidRange` against the new unit. A one-sided
  range saved on the platform is kept as-is if you don't touch it, but you cannot send a `null` end.

  ⚠️ **`bidRangeType=1` is a bid COEFFICIENT, not a percentage** (`1.15` = 1.15x the base bid).
  The platform's own "Optimize base bids" readback settled the unit: a group sent
  `bidRange: [-50, 15]` came back as *"If the targeting bid is $1.00, the optimized bid range is
  expected to be 0.00~15.00"* - the `15` means **15x** the base bid. The gateway now rejects
  values outside `0.01`-`100` with `... is a multiplier of the base bid when bidRangeType=1; each
  bound must be between 0.01 and 100`, which catches the `-50` case, but a percentage such as `15`
  still passes the range check and means 15x.

  What this means for you:

  - **Never convert a percentage into this field.** A user asking for "between -50% and +15%"
    wants `[0.5, 1.15]`, not `[-50, 15]`. Confirm the unit whenever a coefficient is above 2: a
    value like `15` creates a 0x-15x range, which is not a restriction at all.
  - **The range is not a hard limit on the final bid.** Placement adjustments and the bidding
    strategy apply on top, so the final bid can fall outside it.
  - **Read the result back in the UI, not from this API.** The read-back repeats the request;
    the "Optimize base bids" panel shows what was actually stored.
  - **BidDaypart and BidAdjustment share this one `bidRange`** - if both are on it applies to
    both, so a coefficient chosen for one silently governs the other.
- **B2B range** (`btbRangeStatus=1`) -> `btbMin`/`btbMax`: `btbMin >= 0`, `btbMax <= 900`,
  min <= max, at least one end non-null.
- **Placement ranges** (`bidAdPlaceRangeStatus=1`) -> **at least one** of the `tos*`/
  `pdp*`/`ros*` min/max pairs non-null (don't enable the switch with all null); each pair
  `min >= 0`, `max <= 900`, min <= max.

  ⚠️ **Only the ranges you touch are re-validated; the rest go back unchanged.** On edit, the server
  fills `aiActionSettings` from the group's current config and repairs only the sub-configs you
  mention, so a `tos*` / `pdp*` / `ros*` / `btb*` / `bidRange` value you omit is sent back as it
  was. When you change a range or its switch, send the complete set of values for it, and **read
  the group back afterwards and check the ranges actually landed** - a success response does not
  prove they did.
  On a new group, a range that is switched on while the action switch it depends on is off
  (`bidRange` needs `bidPerformanceStatus` or `bidDaypartStatus`; the placement range needs
  `bidAdPlaceStatus`) is still saved, and the response `summary` says it is not in effect - relay
  that to the user.

## Performance budget (按表现调预算) and budget reallocation (预算重新分配) are linked

**按表现调预算** (`DYNAMIC_BUDGET`) - the value is an **increase cap on top of the current
budget, NOT a target**. Mode `1`=percentage (`+num%`), `2`=fixed (`+num` in the store currency). **Fields by
path:** SP/SB action space `budgetDynamicStatus`+`numType`+`num`; batch = per the
`DYNAMIC_BUDGET` schema (SP/SB only). **SD does not support it**: `edit_sd_ai_managed_group`
rejects a non-zero `budgetDynamicStatus` and any `numType`/`num` (see `edit-sd.md`).

**预算重新分配** (`BUDGET_REDISTRIBUTE`) - a switch that **changes the scope of 按表现调预算**.
**Fields by path:** SP/SB action space `budgetRedistributeStatus`; SD
`budgetRedistributeStatus`; batch = per the `BUDGET_REDISTRIBUTE` schema.

**Scope - worked example.** A group with two enabled campaigns at **$100** and **$200**
(group total **$300**), 按表现调预算 value = **20**:

| 预算重新分配 | mode | how it applies | group max |
|---|---|---|---|
| OFF | fixed 20 | each campaign +$20 ($100->$120, $200->$220) | **$340** |
| OFF | percent 20% | each campaign +20% ($100->$120, $200->$240) | **$360** |
| ON | fixed 20 | whole group ($300 + $20) | **$320** |
| ON | percent 20% | whole group ($300 + 20%) | **$360** |

- **OFF = per enabled campaign** (each campaign's own daily budget may rise by the cap).
- **ON = whole group** - you can only determine the **group-level** cap; you **cannot**
  infer how much each individual campaign will end up with.
- **Fixed vs percentage give different results** once campaign budgets differ - the
  single-campaign "$100 -> $120" case hides this, so always distinguish the two modes.
- **Whether to ask:** at **create**, the user must specify the mode (fixed/percent) and
  预算重新分配 on/off. At **edit**, read the current 预算重新分配 first and **keep it unless
  the user asked to change it** (state it in the preview). **Only ask** when the mode, the
  scope, or the user's intent is still ambiguous. Either way, always make clear the number
  is an *increase* (not a target) and show the full impact before executing.

## Group total budget (托管组总预算) rescales campaigns proportionally

托管组总预算 / group total budget = the **sum of the group's enabled campaigns' daily
budgets** (`totalBudget` / `totalDailyBudget` on read reflect this).

> **It is a sum, not a separate cap.** `totalDailyBudget` reads like an extra group-level
> ceiling sitting above the campaigns, and there is no such thing here: nothing enforces it
> independently, and the group spends whatever its members spend.
>
> **But it is writable, and writing it is a real lever** — editing the group total
> **proportionally rescales every enabled campaign's daily budget** to the new total. So
> "lower the group budget to contain spend" does work; what it is not is a cap you can set
> and forget. Before writing it, state the blast radius in the preview: **which campaigns
> change and to what**, because every enabled member moves, not just the ones the customer
> had in mind. It is not an isolated field.

## Strict ACOS / ACOS priority mode (`bidPerformanceStrictAcosStatus`)

Page name **"ACOS 优先模式 / ACOS priority mode"** (a.k.a. Strict ACOS / strict ROAS). It's
a **checkbox under 按表现调价 (bid-by-performance)** that makes the AI cut bids harder and
faster when ACOS is badly off target. Field: `bidPerformanceStrictAcosStatus` (`0`/`1`).

- **SP only** - SB and SD do not support it; don't send it for them.
- **Requires ALL of these together, or it will NOT trigger** (don't claim it's active
  otherwise): `targetType=2` (Maintain Stability / 保持订单稳定) **and** `bidPerformanceStatus=1`
  (performance bidding on, AI mode) **and** an AI personality of at least `3` on performance
  bidding. Enabling it means setting/confirming all three; a personality of 1-2 never
  triggers it. **Which field carries that personality depends on the account.**
  - **Legacy accounts**: the group-level `aiPersonality`.
  - **Accounts that set personality per action space**: `bidPerformanceAiPersonality`.
    The group-level `aiPersonality` is still returned by a read on these accounts, but it
    is read-only and **no longer drives this rule** - don't evaluate the condition from it.
  - **When you can't tell**: a missing `*AiPersonality` field does **not** prove the
    account is legacy - a failed capability lookup returns the legacy shape too. Treat the
    rule as **not satisfied** unless one of the two readings clearly meets `>= 3`, and say
    which reading you used. See [`ai-personality.md`](ai-personality.md).
- **Auto Pacing wins:** if the group's `isAutoPacing` is on, Strict ACOS is **paused** until
  Auto Pacing is turned off. Read `isAutoPacing` and tell the user if it will be suppressed.
- **Scope:** affects **base bid only** (not targeting / budget / negatives); no weekday
  scheduling (date-range only).
- **Early Access / permission-gated:** the account/group may not have it enabled. If the
  switch doesn't stick on read-back, tell the user it's Early Access (access-controlled) -
  don't report it as a silent failure of your call.
- **It's a tradeoff** - it can **underspend budget and reduce orders** in exchange for
  hitting ACOS. **Confirm this tradeoff with the user before enabling**, and don't turn it
  on by default for every stability-target group.

### Telling the customer whether it is active

The ticked checkbox and what the AI actually does can differ, and a reply built around field
names reads like a bug report. When the customer asks whether ACOS priority mode is on or was
used, answer in this order, in product terms:

1. **Lead with the effect, in one sentence**: is it actually working, and did anything change
   compared with before (for example the group the settings were copied from)? "Nothing
   changed - it wasn't active in the old group either" goes first, not last.
2. **Say "ticked but not active", and that this is not an error**: the conditions above are not
   all met, so the AI bids as if the mode were off. Don't stop at "it's on but isn't doing
   anything" - without the reason it sounds broken.
3. **Read all four conditions before answering, then list each with its current value**:
   Objective (Maintain Stability), Adjust bids by performance (on, AI mode), the AI personality
   that drives it (3 or higher), Auto Pacing (off). Naming only the first unmet one sends the
   customer to fix it and still see no effect.
4. **Use the page's labels**: no field names, no "12 action spaces". Personality is a number
   only - "AI personality: 2" on legacy accounts, "AI personality for Adjust bids by
   performance: 2" on per-action-space accounts - never "Conservative" or another text label.
5. **End with the choices and let the customer pick**: leave it (bidding stays as it is today),
   untick it so the setting isn't misleading, or meet the missing conditions, with the tradeoff
   above. Change nothing until they choose.

## Target switches and word-list fields

**Word-list settings are now writable** (they were not before - any guidance saying "configure
word lists in the platform" is out of date). You reference an existing keyword list by its
`keywordListId`; you never type keywords here. Get the IDs from `get_keyword_list`, and create or
edit the lists themselves with the `manage-keyword-list` skill.

| Field | Node | Values |
|---|---|---|
| `brandedStatus` / `brandedList` / `brandedMatchType` | `brandOptimization` | `0`/`1`; 1-10 IDs; `1`=exact `2`=phrase |
| `competitorStatus` / `competitorList` / `competitorMatchType` | `brandOptimization` | same; **`competitorStatus=1` requires `brandedStatus=1`** |
| `targetHarvestBlackListStatus` / `targetHarvestBlackList` / `targetHarvestMatchType` | `targetOptimization` | keywords that are never harvested |
| `negativeTargetBlackListStatus` / `negativeTargetBlackList` / `negativeTargetMatchType` | `targetOptimization` | keywords that are never negated |

Four rules the server enforces:

- **A list replaces the current one**, it is not merged. `[]` empties it and requires turning the
  matching switch off in the same request. Read the group first and resend the IDs you want kept.
- **Turning a switch to `1` requires its `MatchType` in the same request** - omitting it fails with
  `aiActionSettings.<x>MatchType is required when <x>Status=1`.
- **1-10 list IDs**, each non-rule-based and linked to this `profileId`. Rule-based lists are not
  accepted here.
- The UI calls the match types **等于 / 包含** in this context (`1`/`2`), while targeting and harvest
  call the same codes **精确 / 词组**. Same codes, different wording per screen.

### Branded mode needs a traffic type on every campaign

With `brandedStatus=1`, every campaign in the group needs a traffic type: `branded`, `unbranded`
or `competitor`. **SP auto-targeting campaigns are the exception - they have none and must not be
sent.** The server checks this before it writes anything: one campaign without a type rejects the
whole request, and the error names the campaigns (up to 100). This also hits requests that used
to pass - turning branded or competitor mode on, or changing `campaignIds` on a branded group.

The check runs only when `brandedStatus` is `1` after merging (yours > template > the group's
current value):

| Request | Campaigns checked |
|---|---|
| sends `campaignIds` (create or edit, `[]` included) | exactly those campaigns |
| edit without `campaignIds`, sending `brandedStatus` / `competitorStatus` (yours or a template's) or `campaignTrafficTypes` | the group's enabled / paused campaigns |
| create without `campaignIds` | none - and `campaignTrafficTypes` is rejected, there is nothing to attach it to |
| batch `BRAND_TARGET` with `brandedStatus=1` | the enabled / paused SP / SB campaigns of every group in `ids` |
| edit sending none of the above (for example only the ACOS target) | not checked |

**Read first, then send what is missing in the same request:**

1. `get_entity_metadata(entity='campaign', filters={"aiGroupId": <id>})` with no `select` returns
   each campaign's `trafficType` (`""` = not set). If you pass a `select`, add `trafficType` to
   it. Campaigns you are about to add: read them by `campaignId` with `trafficType` in `select`.
2. The type is the user's call. Propose one per campaign if the names make it obvious, but get
   their confirmation before sending.
3. Send the missing ones in `request.campaignTrafficTypes` - top level of `request`, not inside
   `aiActionSettings`:

   ```json
   "campaignTrafficTypes": [
     {"campaignId": 45444534, "trafficType": "branded"},
     {"campaignId": 45444535, "trafficType": "unbranded"}
   ]
   ```

- `campaignId` is the internal campaign id, the same one `campaignIds` takes. `trafficType` is
  case-sensitive. `auto` cannot be set, and a type cannot be cleared once set.
- At most 1000 entries. The same campaign with two different values is rejected.
- Every entry must be one of the campaigns checked (table above). An entry outside that set, or an
  SP auto-targeting campaign, rejects the whole request.
- SP / SB groups only, and only with `brandedStatus=1` after merging. In a batch only
  `BRAND_TARGET` with `brandedStatus=1` in the same request accepts the field; every other
  operation rejects it. `save_sp_sb_ai_group_schedule` has no such field.
- **Traffic types are written first, then the group is saved.** On success the summary ends with
  `traffic type changes: branded [ids] / unbranded [ids] / competitor [ids]`. The change does not
  appear in the operation log - verify it by reading `trafficType` back.
- **Errors - a failed request can still have changed traffic types.** Types are written one
  value at a time (`branded`, then `unbranded`, then `competitor`), each as its own call, before
  the group is saved. Read the message to see how far it got:

  | Message | What was written | What to do |
  |---|---|---|
  | `Unable to verify campaign traffic types ...` | nothing | retry later |
  | `Failed to update campaign traffic type '<type>' for campaignIds [...] ... No traffic type was changed` | nothing | retrying the identical request is safe |
  | `Failed to update campaign traffic type '<type>' for campaignIds [...] ... Already updated: <type> [ids]` | the types listed after `Already updated` **are live**; the named type failed, any later type was not attempted, and the group was not saved (the batch was not run) | retrying the identical request is safe |
  | `Campaign traffic types were already updated (...), but the AI group save failed` (or `the batch operation failed`) | every traffic type; the group settings were not saved | retrying the identical request is safe |
  | `Campaign traffic types were already updated (...), but ... timed out and may have already taken effect` | every traffic type; whether the group was saved is unknown | read the group and its campaigns back before retrying |

  Never report any of the last three as "nothing changed". Tell the user which campaigns already
  have their new type (the ids after `Already updated` / in `traffic type changes`) and, for a
  partial write, which do not (the failed type's ids and any type after it). For a confirmed
  failure, tell the user that the group was not saved or the batch was not run. For a timeout,
  report the group or batch outcome as unknown and verify the current state before retrying.
- **An SB auto-targeting campaign's type is accepted but not stored.** SB auto campaigns are not
  exempt, and they read as `targetingType: manual`, so you cannot spot them up front. If an SB
  campaign still shows `trafficType: ""` after a successful write, this is why: its entry has to
  be resent on every checked request. Tell the user instead of retrying.

**Three target action switches are supported** (SP/SB, inside `aiActionSettings`):

| Field | Values | Rule |
|---|---|---|
| `targetHarvestStatus` | `0` off, `1` on, `2` on and also add harvested terms as exact negatives | 4 |
| `negativeTargetStatus` | `0` / `1` | 5 |
| `targetPausedAddStatus` | `0` / `1`; **SP only** (non-zero on SB is rejected); never send the read-side `2` | 182 |

- Out-of-range values are rejected. Precedence is your value > template > the group's current
  value. On a normal create an omitted switch is `0`; on a **template** create a switch the template
  doesn't set falls to the downstream default, which is **on** (send an explicit `0` to keep it
  off); on edit it is unchanged. ⚠️ **`targetPausedAddStatus` is the exception: it is SP-only.** On an SB group the server forces it to `0` on every create and edit path, so it never lands on - do not tell an SB customer that all three switches came on. Sending only
  these switches does not replace the default / template action-space config.
- **Target Harvest (rule 4) and Negative Target (rule 5) follow the same mode rules as every
  other action space** - the old "these two are AI mode only" restriction is gone. Turning
  `targetHarvestStatus` / `negativeTargetStatus` on **resumes the group's existing mode**: if that
  rule is `status=1` on the group it comes back in **Rule** mode with its old conditions. Tell the
  user, and set `aiAutomation.targetHarvestRuleStatus` / `negativeTargetRuleStatus` to `0` in the
  same request if they want AI.
- **One template case is still rejected:** a template whose rule 4 / 5 is bound to **specific
  campaigns or ad groups** (`isSelf=2` with `status=1`), on template create and template edit.
  The tool cannot carry those bindings - the template
  is shared tenant-wide and its campaigns may be outside the authorized shops, and the downstream
  does not check the bindings on save. The check runs on the **merged** rules (template rules
  overridden rule by rule by the `aiAutomation` you pass), so there are three ways out: apply the
  template in the platform, pick a template whose rules 4 / 5 apply to the current campaign, or
  pass that one rule as `0` (`targetHarvestRuleStatus` / `negativeTargetRuleStatus`) - which skips
  it while **the template's other rules still apply**. Get the user's choice first.

## Disabling an action space doesn't clear its follow-up fields

Turning an action space off (its `*Status=0`) only updates that status - the backend does
**not** zero out the range/companion values you set before (confirmed 2026-08-14). To
change a follow-up value you must re-send it.
