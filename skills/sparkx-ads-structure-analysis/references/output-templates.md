<!-- Split out of SKILL.md (Output Format); SKILL.md keeps the naming rules and a pointer here. -->
# Ads structure analysis - output templates

The naming rules for entities in the report stay in SKILL.md, "Output Format".

## markdown mode

```markdown
# 广告结构分析 · {profile_name}
**维度**：{campaignType / marketplace / portfolio / dayOfWeek / hourOfDay / campaignTier}
**周期**：{dateStart} ~ {dateEnd}
{If conversion figures for the window are still maturing, or a section is based on a partial sample, note it here}

## 一、结构占比

| 分段 | 花费占比 | 销售额占比 | ACOS | ROAS | CPA |
|---|---|---|---|---|---|
| SP | {pct} | {pct} | {acos}% | {roas} | {cpa} |
| SB | ... | ... | ... | ... | ... |
| SD | ... | ... | ... | ... | ... |

{仅当 includeTrend=true 时展示——按周展示每个分段的 ACOS/CPA 走势，不只是期末快照}

### 分段周度趋势（ACOS / CPA）

| 分段 | 第1周 | 第2周 | 第3周 | 第4周 | ... |
|---|---|---|---|---|---|
| SP · ACOS | {pct}% | ... | ... | ... | ... |
| SP · CPA | {value} | ... | ... | ... | ... |
| SB · ACOS | ... | ... | ... | ... | ... |
| SB · CPA | ... | ... | ... | ... | ... |

{如果某个分段的趋势中途有明显变化，单独点出来，不要让期末快照把这个变化平均掉}

## 二、结构失衡诊断

- **过度投入/表现不佳**：{segment} — 花费占比 {pct}，销售额占比仅 {pct}，ACOS 比账户均值差 {pct}
- **投入不足/表现优秀**：{segment} — ...

{Segments below the 2% spend-share floor: mention briefly as "too small to be structurally significant," don't over-analyze}

{仅当 breakdownBy=campaignTier：}

### 活动分层（按花费五档）

| 档位 | 活动数 | 花费占比 | ACOS | CPC | CVR | 客单价 |
|---|---|---|---|---|---|---|
| A（头部） | ... | ... | ... | ... | ... | ... |
| ... | ... | ... | ... | ... | ... | ... |
| E（长尾） | ... | ... | ... | ... | ... | ... |

**形态**：{平坦 / 头部最差 / 长尾最差 / 中间最差 / 无法判断（活动少于 5 个 / 有效档位不足 3 个 / 有档位花费占比 ≥2% 却没有销售额）}，极差 {x}pt → {对应动作}
{有花费但没出单的档位单独列一行：档位、花费、花费占比}
{若最好和最差的有效档分别被不同用途主导（各占本档花费 ≥60%）：写“差距主要来自活动用途（如品牌词 vs 加投词），不是活动大小”，形态只作背景，并按用途重新切一次}
{空档或零销售档在表中标“—”，不参与极差和最差档判断}
**碎片化**：每个有花费的活动平均 {n} 次标准化 30 天点击；中位数 {n}，P25
{n}。超过 200：{count} 个（{pct}，占花费 {spendShare}）；100-200：{count}
个（{pct}，占花费 {spendShare}）；不足 100：{count} 个（{pct}，占花费
{spendShare}）。

| 需要继续观察的活动（标准化 30 天点击 <100） | 点击 | 花费 |
|---|---:|---:|
| ... | ... | ... |

启用但零花费的活动 {m} 个（占启用活动 {pct}），待排查原因（新建、未到开始日期、
缺货或不可投放、出价或预算过低），不直接建议归档。

## 三、{子场景标题，若有 subScenario}

{spDeepDive: manual vs auto targeting 对比表；sbNtb: NTB 指标专区；weekdayWeekend: 工作日 vs 周末对比表}

## 四、结构调整建议

1. **{action}** {target}
   - 依据：{data}
2. ...

---
_生成时间：{timestamp} · 数据源：SparkX AI MCP · Skill: sparkx-ads-structure-analysis v{version}_
```

## structured_report mode

```json
{
  "dimension": "campaignType",
  "period": {"start": "...", "end": "..."},
  "dataFreshnessWarning": null,
  "segments": [{"segment": "...", "spendShare": ..., "salesShare": ..., "acos": ..., "roas": ..., "cpa": ..., "tooSmallToAnalyze": false}],
  "trend": null,
  "imbalances": [{"segment": "...", "type": "overinvested|underinvested", "evidence": "..."}],
  "subScenario": null,
  "campaignSample": {"clicksPerCampaign30d": 0, "medianClicks30d": 0, "p25Clicks30d": 0, "buckets": [{"level": "sufficient|limited|observe", "campaigns": 0, "campaignShare": 0, "spendShare": 0}], "observeCampaigns": [{"campaign": "...", "amazonCampaignId": null, "clicks30d": 0, "spend": 0}], "zeroSpendEnabled": 0, "zeroSpendShare": 0},
  "campaignTier": null,
  "recommendations": [{"priority": 1, "action": "...", "target": "...", "evidence": "..."}]
}
```
`"campaignTier"` is `null` unless `breakdownBy=campaignTier`; then it is
`{"tiers": [{"band": "A", "campaigns": 12, "spend": 2140.5, "sales": 8808.6, "spendShare": 0.21, "acos": 24.3, "cpc": 1.12, "cvr": 9.4, "orderValue": 49.1, "valid": true, "invalidReason": null}], "shape": "flat|headWorst|tailWorst|middleWorst|notJudged", "notJudgedReason": null, "functionGap": null, "spreadPp": null, "tailGapPp": null, "fragmentation": {"clicksPerCampaign30d": 0, "medianClicks30d": 0, "p25Clicks30d": 0, "buckets": [{"level": "sufficient|limited|observe", "campaigns": 0, "campaignShare": 0, "spendShare": 0}], "observeCampaigns": [{"campaign": "...", "amazonCampaignId": null, "clicks30d": 0, "spend": 0}], "zeroSpendEnabled": 0, "zeroSpendShare": 0}}`
- one entry per band A-E, empty bands included with `campaigns: 0` and `valid: false`; `invalidReason` is `empty` (no campaigns) or `zeroSales` (spend but no sales), `null` for a valid band; `functionGap` is `null` unless the best and worst valid bands are each dominated by a different function, then `{"bestBand": "A", "bestFunction": "...", "worstBand": "B", "worstFunction": "...", "source": "campaignType|targetingType|namingConvention"}` (`namingConvention` only after the user confirmed it); `notJudgedReason` is `null` unless `shape` is `notJudged`, then `tooFewCampaigns`, `insufficientValidBands` or `materialZeroSalesBand` (a zero-sales band with 2% or more of spend); undefined
ratios are `null`, never 0. Units: `acos` and `cvr` in percent (×100, like the tool's own fields), `spendShare`, `campaignShare` and `zeroSpendShare` as fractions, `cpc`, `spend` and `orderValue` in the report's currency. In this mode `segments` holds the same five bands.
`campaignSample` is populated on every run from Step 2d. When `campaignTier` is also present,
its `fragmentation` value must be identical to `campaignSample`, not a separately recomputed result.
`"trend"` is `null` when `includeTrend=false`; otherwise it's `[{"segment": "...", "weekly": [{"weekStart": "...", "acos": ..., "cpa": ...}]}]` — one entry per segment, each with its own array of weekly points.
