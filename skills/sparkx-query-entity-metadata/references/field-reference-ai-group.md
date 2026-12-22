<!-- Split out of field-reference.md, which keeps the entity list and an index of these files. -->
# Field Reference — `get_entity_metadata` - `aiGroup` fields

Index and the cross-entity rules (currency, money types, which field to answer with): [field-reference.md](field-reference.md).

## aiGroup (AI Managed Group)

Sourced from a separate backend (`td-api getSaAiGroupList`), aggregated from the SA perspective — richer field set than the ads DB.

**Return fields** (partial — full list is long):
`aiGroupId`, `aiGroupName`, `aiStatus` (`0`=AI never turned on, `1`=AI currently running, `2`=AI turned off), `campaignType`, `targetType` (`1`=Drive growth/推动增长, `2`=Optimize ROAS/保持订单稳定, `3`=Promotion sales boost/活动冲量, `4`=Drive growth with budget utilization priority/预算优先消耗 — readable but **not filterable**, see metadata-enum-i18n.md), `targetAcos`, `aiPersonality` (1-5), `aiPersonalityUpdatedAt`, `profileId`, `profileName`, `countryCode`, `numCampaign`, `numProduct`, `campaignNameSign`, `createTime`, `createBy`, `createUid`, `hasEditAuth`, `isAutoPacing`, `statusOnDate`, `lastStatusOnDate`, `lastStatusOffDate`, `lastOnDays`, `lastOnDaysBegin`, `lastOnDaysEnd`, `totalBudget`, `totalDailyBudget`, `sbStyleNum`, `aiActionSettings`, `aiAutomation`

**`hasAdvice`** (intensity-enabled accounts only) says whether an AI personality recommendation is
waiting for this group — it is the cheap way to find the groups worth calling
`get_sp_sb_ai_personality_recommendation` on, instead of asking group by group.

| Value | Meaning |
|---|---|
| `true` | a recommendation exists **and can be applied directly**: it was computed against the group's current campaigns / ASINs / targetType |
| `false` | none available |
| `null` | the recommendation service was temporarily unavailable — **unknown, not "no"**; say so rather than reporting "no recommendation" |

- **Always `false` for `sponsoredDisplay` groups and for any group whose AI is not running** (`aiStatus != 1`). A `false` on those tells you nothing about whether advice could exist — it is structural.
- **Not a filter.** There is no `hasAdvice` filter; pull the rows and group them client-side.
- **An absent field is "unknown", not `false`, and not proof of a legacy account.** The field is omitted on legacy (non-intensity) accounts **and** whenever the capability check itself fails (`CapabilityDecision.QUERY_FAILED` falls back to the legacy output path). Those two look identical in the response, so read absence as "not enabled, or could not be determined" — never as "this account has no per-action-space intensities".
- `true` is not an authorisation to write. It only says advice exists; applying it is still the separate user-approved step described in the create / edit skills.

**`recommendedAcos`** (all accounts, **only when `select` includes `recommendedAcos`**) is the
recommended ACOS for the group as `{acos, minAcos, maxAcos}`. Without it in `select` the field is
absent and no extra lookup runs, so add it only when the user asks for a recommended / suggested
ACOS or target ACOS range.

- All three are percentages on the same scale as `targetAcos` (`24.35` = 24.35%), 2 decimals.
- `acos` is the lower of the last-14-day ACOS and the prior comparison window's. When the group
  has no valid value (none, or above 200) it falls back to the same profile + ad type ACOS - so it
  is not always the group's own number.
- `minAcos` / `maxAcos` are the suggested range from the group's **current** `targetType`
  (1: ×1.0-1.2, 2: ×0.8-1.0, 3: ×1.2-1.5, 4: ×1.3-1.6, other: ×1.0). `maxAcos` may exceed 200.
- `null` = no data for the group or its profile, or a failed lookup; `meta.hint` says which.
  Do not report `null` as 0% or as "no recommendation needed".
- Not a filter and not sortable.

Display `aiPersonality` as its numeric value `1`-`5` in customer-facing group and schedule
configuration output. Do not replace it with `aiPersonalityText` or append a personality label.

- **`sbStyleNum`** (int/null): the **count** of SB ad styles in use — e.g. "3" means 3 different SB ad style/formats are running. This can answer "how many SB ad styles is this group using," but **not** "which specific style(s)" (product collection / store spotlight / video, etc) — that breakdown is not exposed by this field and is not otherwise documented in the platform spec. Don't infer or invent a style name from the count.
- **`totalBudget` / `totalDailyBudget`** (number): the **sum of the group's enabled
  campaigns' daily budgets** (i.e. 托管组总预算 / group total budget). These are **read-only
  rollups** here. On the write side, editing the group total **proportionally rescales
  every enabled campaign's daily budget** to the new total (see the create/edit skills) —
  don't treat them as independent editable fields.
- **`aiActionSettings`** (object): transport container for action-space switches and their
  parameters, plus `brandOptimization`. A relevant `xxxStatus` value of `0` means off and `1`
  means on. The container's nesting is not the customer-facing UI taxonomy:
  `brandOptimization` must be presented separately as brand/non-brand/competitor mode, not as an
  action space. Use [`managed-group-display.md`](managed-group-display.md).
- **`aiAutomation`** (object): keyed by rule type (`2`, `4`, `5`, `13`, `17`, `19`, `20`,
  `181`, `182`). Each entry's `status` is the mode: `0` = AI, `1` = Rule/RBA. Pair an
  action-space switch with its mode entry rather than deciding the mode from
  `aiActionSettings` alone. Conversely, do not decide from `aiAutomation` alone either:
  an empty object can mean the paired action spaces are off, that enabled action spaces are
  AI-driven, or both. Read the paired switch first.
- **⚠️ Both objects are returned as a projection of what's *currently effective*, not the
  raw stored record.** Fields belonging to a switch that is off are omitted; rules running
  in AI mode are omitted from `aiAutomation` entirely; rules in Rule mode drop their
  AI-only parameters; and the whole set is first trimmed to what the `campaignType`
  supports. **An absent field means "not in effect", not "unset" and not "write failed".**
  Full rules and the per-ad-type trim table are in [`ai-group-effective-config.md`](ai-group-effective-config.md) — read them before reporting a
  config or verifying a write.
- **RBA rule configuration is readable.** For a rule in Rule mode, `aiAutomation.{ruleType}`
  carries its real conditions, actions, condition items, time periods, and (for dayparting)
  the hour matrix. Confirmed leaves carry a `...Text` companion; unconfirmed leaves are
  passed through raw with no Text — relay those verbatim rather than labelling them. The
  same raw value can mean different things under different rule types, so never carry a
  label across rules. Reading is supported; **writing RBA config is not available through
  any MCP tool**.
- For legacy rules `4`/`5`, `isSelf` is a confirmed three-value scope: `1` = current campaign,
  all ad groups; `3` = current campaign, current ad group only; `2` = the specified
  campaign/ad-group bindings in `campaignAd`. Their `condition[].day` lookback excludes today;
  `condition[].exceptDay` removes the latest dates from inside that lookback. See
  [`automation-rule-reading.md`](automation-rule-reading.md) for the exact date formula and
  reporting shape.
- For rule `13` (budget dayparting), percentage operations and the effective budget ratio are
  different representations. Decrease by `X%` leaves `100%-X%` of the current daily budget;
  increase by `X%` produces `100%+X%`. An unconfigured hour restores 100%. Label a derived matrix
  as a calculated effective budget ratio, not an actual delivery/spend percentage. Fixed-budget
  and amount operations remain currency values. See the rule-specific guide for examples.
- For rule `17` (adjust budget by performance), an action's boundary belongs to that strategy:
  combine its direction/value with `action.switch` and `action.bounds` instead of emitting a
  second standalone budget-boundary section. `autoModifySwitch` and `autoModifySetting` form the
  separate Custom settings group; when enabled, they set the budget to the configured value at
  the next store-local 00:00. They are not part of the execution-time group and do not mean an
  additional amount applied on every evaluation.

For the paired-switch table, standalone-vs-managed capability boundary, condition priority,
and rule-specific business semantics, read [`automation-rule-reading.md`](automation-rule-reading.md)
before explaining the configuration to a user.

**Automation rule <-> action-space mapping** (when a managed-group action space is in
Rule/RBA mode, its readable config appears under `aiAutomation.{ruleType}`):

| action space | ruleType | automation rule template | Notes |
|---|---:|---|---|
| `bidDaypart` / 分时调价 | `2` | Bid dayparting / 分时调价 | Standalone automation supports SP/SB/SD; managed-group action-space support follows the action-space matrix. |
| `targetHarvest` / 定向收割 | `4` | Harvest Keywords / 添加搜索词 | `targetHarvestStatus` special source-exact-negative modes are represented on the action-space switch, not by a different ruleType. |
| `negativeTarget` / 添加否定定向 | `5` | Add Negative Keywords / 添加否定词 | SP/SB standalone automation; SP/SB managed-group word-list settings are read-only through MCP. |
| `budgetDaypart` / 分时预算 | `13` | Budget dayparting / 分时预算 | SP/SB standalone automation. |
| `budgetPerformance` / 按表现调预算 | `17` | Budget rules / 预算规则 | Help Center calls this Budget Rules; action-space docs also call it budget by performance / boost budget. |
| `bidAdPlace` / 广告位调价 | `19` | Placement Rules / 广告位规则 | Help Center says standalone Placement Rules support SP/SB; managed-group action-space use may still be SP-only per the action-space matrix and PRD template filtering. |
| `structPauseCampaign` / 暂停广告活动、广告组 | `20` | Campaign activation/pausing (New) / 开启/暂停广告活动（新版） | Replaces the old pause/enable campaign rules for new setup. |
| `bidPerformance` / 按表现调价 | `181` | Bid by performance / 按表现调价 | Managed-group action-space RBA rule type. |
| `targetPausedAdd` / 定向暂停/补充 | `182` | Target pause/supplement / 定向暂停/补充 | Managed-group action-space RBA rule type. |

`budgetRedistribute` (预算重新分配), `bidAmazonBusiness` (B2B 调价), and
`structPauseProduct` (暂停商品) are action spaces without an `aiAutomation` ruleType in
the current MCP projection.

**Filterable fields — this is a closed whitelist.** Unlike `campaign` (where every returned
field is filterable), `aiGroup` accepts only the fields below. Anything else fails with
`Invalid aiGroup filter 'x': is not supported for aiGroup`, and an out-of-domain enum value
fails too (e.g. `campaignType` must be one of `sponsoredProducts` / `sponsoredBrands` /
`sponsoredDisplay`; `targetType` must be `1`/`2`/`3`). Don't assume a field is filterable
just because it appears in the response.

| Field | Type | Format | Example |
|---|---|---|---|
| aiStatus | int/array | value or `in` | `{"aiStatus": 1}` or `{"aiStatus": {"in": [0, 1, 2]}}` |
| campaignType | array | `in` | `{"campaignType": {"in": ["sponsoredProducts"]}}` |
| aiGroupId | array | `in` | `{"aiGroupId": {"in": [123, 456]}}` |
| aiGroupName | string | `like` | `{"aiGroupName": {"like": "%keyword%"}}` |
| targetType | string/array | `in` or comma | `{"targetType": {"in": ["1", "2"]}}` |
| targetAcos | number | range | `{"targetAcos": {">=": 10, "<=": 50}}` |
| portfolioId | array | `in` | `{"portfolioId": {"in": ["123", "456"]}}` (Amazon portfolio IDs, as strings) |

**`targetAcos` uses the same confirmed ×100/percentage scale as performance `ACOS` in `get_ads_perf`** (documented as "Target ACOS (percentage)") — a value of `35` means a 35% target. Don't re-scale the number, but **append `%`** when presenting it: "target ACOS is 35%".

**orderBy supported fields**: `aiGroupName`, `createTime` (default), `createBy`
