# SparkX AI MCP Skills

配合 SparkX AI MCP 使用的官方 Skills。

每个 Skill 属于一个**工具族**，**必装 / 可选是按族划分的**：只用其中一族的客户，只需装该族的必装
Skill。族在 [`manifest.json`](manifest.json) 的 `toolFamily` 字段。

## Sponsored Ads（`sa`）

- **必装（8 个）**：基础查询、托管组管理与广告编辑能力；使用 Sponsored Ads 工具时请务必安装。
- **可选（16 个）**：3 个专项工具 Skill，以及报告、商品诊断、搜索词、市场数据和大促等分析 Skill，按需安装。

### 必装 Skills

| Skill | 版本 | 对应 MCP Tool | 所需 Scope | 用途 |
|-------|------|--------------|-----------|------|
| [sparkx-query-ads-performance](sparkx-query-ads-performance/) | 1.5.1 | `get_ads_perf`, `get_ads_report` | `amazon_sa_performance_data:read` | 查询广告效果指标：花费、ACOS、ROAS、趋势、排名、同环比，小时级（AMS）与关键词×广告位，以及 Vendor ASIN 指标口径（shipped/ordered、distributorView/sellingProgram） |
| [sparkx-query-entity-metadata](sparkx-query-entity-metadata/) | 1.5.2 | `get_entity_metadata` | `amazon_sa_ads_configuration:read` | 查询实体配置与投放状态、广告活动预算使用率（剩余预算 / 预算状态 / 超预算时长）、SB 与 SD 创建类实体、品类和品牌定向 ID，以及托管组排期、Campaign 已启用规则类型与托管组规则模式配置 |
| [sparkx-query-operation-log](sparkx-query-operation-log/) | 1.4.1 | `get_operation_log` | `amazon_sa_ads_logs:read` | 查询操作日志：人工与 AI 的调价、调预算、启停记录（含时间戳时区规则） |
| [sparkx-create-ai-group](sparkx-create-ai-group/) | 1.3.1 | `create_sd_ai_managed_group` / `save_sp_sb_ai_managed_group` / `save_sp_sb_ai_group_schedule` / `get_ai_group_template` / `get_sp_sb_ai_personality_recommendation` | `amazon_sa_managed_group:write` | 创建 SP、SB 或 SD AI 托管组，可按投放用途推荐并套用平台模板，并可继续设置 SP/SB 排期 |
| [sparkx-edit-ai-group](sparkx-edit-ai-group/) | 1.3.1 | `edit_sd_ai_managed_group` / `save_sp_sb_ai_managed_group` / `save_sp_sb_ai_group_schedule` / `get_ai_group_template` / `get_sp_sb_ai_personality_recommendation` | `amazon_sa_managed_group:write` | 编辑单个或批量 AI 托管组，可按投放用途推荐并套用模板，维护 SP/SB 排期 |
| [sparkx-delete-ai-group](sparkx-delete-ai-group/) | 1.1.1 | `delete_ai_managed_group` | `amazon_sa_managed_group_delete:write` | 删除 AI 托管组并释放或迁移 Campaign |
| [sparkx-edit-ads](sparkx-edit-ads/) | 1.3.3 | `batch_update_ads` | `amazon_sa_campaign_edit:write` | 批量编辑活动预算 / 状态 / 竞价 / 广告组合归属、组合预算与日期、活动名称 / 结束日期、广告组状态 / 名称 / 默认竞价、关键词、投放、推广商品和否定项，支持从词库添加（共 33 条路由，其中 16 条可能需两阶段确认） |
| [sparkx-create-campaign](sparkx-create-campaign/) | 1.2.3 | `create_sp_sb_campaign` / `create_sd_campaign` / `create_sp_ad_group` / `create_sb_ad_group` / `create_sd_ad_group` / `create_portfolio` | `amazon_sa_campaign_create:write` | 批量创建 SP / SB / SD 广告活动，向现有活动新增广告组，创建广告组合 |

### 可选工具 Skills

| Skill | 版本 | 对应 MCP Tool | 所需 Scope | 用途 |
|-------|------|---------------|------------|------|
| [sparkx-manage-keyword-list](sparkx-manage-keyword-list/) | 1.0.3 | `get_keyword_list` / `create_keyword_list` / `update_keyword_list` / `delete_keyword_list` | `amazon_sa_keywords_list:write` | 管理词库：搜索、创建、编辑、共享和删除；活动、广告组、托管组按 ID 引用 |
| [sparkx-manage-sa-labels](sparkx-manage-sa-labels/) | 1.0.3 | `query_labels` / `query_label_resources` / `save_labels` / `delete_labels` / `manage_label_resources` | `amazon_sa_label:write` | 管理活动 / 关键词 / ASIN 的标签：搜索与查看，创建手动 / 规则 / 自动标签，编辑、移动、删除，以及挂载或解除关联 |
| [sparkx-manage-product-lines](sparkx-manage-product-lines/) | 1.0.1 | `query_product_lines` / `save_product_lines` / `delete_product_lines` / `manage_product_line_asins` | `amazon_sa_label:write` | 管理产品线（产品线管理页的两级树）：列出产品线及其子级、ASIN 数量、创建人和更新人；查看产品线下的 ASIN；按 ASIN 反查所属产品线；新建、重命名、改店铺、调整父级；删除；添加、移除、替换、清空产品线下的 ASIN。写操作立即生效、不可撤销 |
| [sparkx-query-market-data](sparkx-query-market-data/) | 1.1.1 | `get_market_search_perf` / `get_aba_search_term_rank` / `get_peer_benchmark` | `sqp:read`（SQP / ABA）+ `benchmark:read`（同行基准），各自还有对应的菜单权限；`get_aba_search_term_rank` 只需 `amazon_sa_performance_data:read` | 查询 SQP / ABA 周数据；没有 SQP 权限或 Vendor 店铺时按指定搜索词查 ABA 排名和点击最多的三个 ASIN；品牌同行周、月基准；每次查询一个店铺 |

### 可选 Skills

基于必装 Skill 的查询能力做进阶分析，装了必装 Skills 之后即可按需添加：

| Skill | 版本 | 用途 |
|-------|------|------|
| [sparkx-weekly-ads-report](sparkx-weekly-ads-report/) | 1.2.1 | 广告周报：KPI 环比卡片、7 天趋势、异常摘要、Top 变化榜、下周行动建议 |
| [sparkx-monthly-ads-report](sparkx-monthly-ads-report/) | 1.3.1 | 广告月报：全月 KPI（环比 + 同比）、结构拆解、商品与关键词分析、下月建议 |
| [sparkx-ads-structure-analysis](sparkx-ads-structure-analysis/) | 1.2.1 | 广告结构分析：按广告类型 / 站点 / 组合 / 工作日 / 小时维度拆解花费与效率，定位结构错配 |
| [sparkx-product-diagnosis](sparkx-product-diagnosis/) | 1.3.1 | 商品诊断：投放分层 + 独立的生命阶段（SP 投放时长 + 12 周总销售额趋势）、变体对比、问题商品诊断卡、去留优化建议 |
| [sparkx-asin-deep-dive](sparkx-asin-deep-dive/) | 1.2.0 | **需与 `sparkx-query-market-data` 一起安装**（`sqp:read` + `benchmark:read`）；两个权限分别生效：缺 `sqp:read` 时 SQP / ABA 模块走替代路径，缺 `benchmark:read` 时只少同行背景，SQP / ABA 照常可用。 单 ASIN 深钻：流量与广告结构、子体、库存和 ACOS 机制；先用平台 SQP / ABA 和可用的竞品推荐数据，品牌同行基准只作背景，卖家精灵用于更广的比较 |
| [sparkx-search-term-diagnosis](sparkx-search-term-diagnosis/) | 1.2.0 | 搜索词诊断：按出单、品牌 / 非品牌、关键词 / ASIN 给搜索词分类，给出花费分布、否词候选、扶正候选和投放碎片，门槛用店铺客单价和目标 ACOS 推导 |
| [sparkx-sqp-insight](sparkx-sqp-insight/) | 1.1.0 | **需要 `sqp:read`**（SQP / ABA），这是独立于广告数据权限的另一项权限，没有它这个 Skill 读不到任何东西。定向诊断搜索词或 ASIN 的 SQP、ABA 和市场差异；仅用 MCP，只读 |
| [sparkx-category-scorecard](sparkx-category-scorecard/) | 1.1.0 | **需要 `sqp:read` + `benchmark:read`**，两项都独立于广告数据权限；缺哪一项就只关掉对应的那半（缺 `sqp:read` 没有市场侧，缺 `benchmark:read` 没有同行区间）。检查指定类目或已确认 ASIN 的广告表现与匹配的品牌同行区间；仅用 MCP，只读 |
| [sparkx-promo-prep](sparkx-promo-prep/) | 1.1.1 | 大促前准备：检查库存够不够撑过大促、广告组合上限、平时就花光预算的活动和托管组排期；按客户给的大促预算定加码力度，给符合条件的 SP/SB 托管组建与角色匹配的排期（只有客户确认的主推组用“活动冲量”，其他组用“推动增长”或保持“订单稳定”），给托管组外的活动加预算、出价和顶部溢价，附产品线汇总、预览和改动记录 |
| [sparkx-promo-monitor](sparkx-promo-monitor/) | 1.1.1 | 大促中盯盘：大促当天按小时对比平时的花费节奏和预算消耗，找出快花完预算的好活动、花钱不出单、超出上限、库存紧张和今天被暂停的对象，按客户当下的目标给出小步调整；也回答“这几个定向现在能停吗”“库存下周才到还能加预算吗” |
| [sparkx-promo-reset](sparkx-promo-reset/) | 1.2.0 | 大促调整复位：从操作日志找出大促期间人为改过的出价、预算、广告位溢价和托管组设置及其大促前的值，按客户选择全部直接复位，或按大促后表现给出立即复位 / 分天回落 / 由客户决定的建议；也可以按客户上传的原值记录复位，确认后执行并回读 |
| [sparkx-ai-managed-audit](sparkx-ai-managed-audit/) | 1.1.1 | AI 托管审核：按可配置的成功标准给托管活动确定性评级，挑出差级活动，按托管组给出拆组 / 目标 / 人格 / 行动空间的调整建议 |

## Amazon DSP（`dsp`）

独立的产品、独立的账号空间：DSP 广告主，不是 Sponsored Ads 店铺。每个 DSP 工具各有
自己的权限——`get_dsp_perf` 需 `amazon_dsp_performance_data:read`，`get_dsp_entity_metadata` 需
`amazon_dsp_ads_configuration:read`，`get_dsp_operation_log` 需 `amazon_dsp_ads_logs:read`，**首次授权
都不会带上**——能读 Sponsored Ads 的 Token 可能完全没有 DSP 权限。

- **必装（1 个）**：DSP 读取 Skill；使用 DSP 工具时请安装。
- **可选（0 个）**：暂无。

### 必装 Skills

| Skill | 版本 | 对应 MCP Tool | 所需 Scope | 用途 |
|-------|------|---------------|-----------|------|
| [sparkx-query-dsp](sparkx-query-dsp/) | 1.0.3 | `get_dsp_entity_metadata` / `get_dsp_perf` / `get_dsp_operation_log` | `amazon_dsp_ads_configuration:read`（配置）/ `amazon_dsp_performance_data:read`（效果）/ `amazon_dsp_ads_logs:read`（变更历史） | 读取 DSP 广告主、Order（DSP 活动）、Line Item、创意、受众、商品、供应来源、广告位和 Deal 的当前配置、指定日期区间的表现，以及变更历史。一次调用一个广告主 |


## 版本

- **程序读取**：[`manifest.json`](manifest.json) 是机器可读的版本清单（每条含 `name`、`version`、`toolFamily`（`sa` / `dsp`）、`required`——**按族生效**、`mcp_tools`（数组）、`scopes`（数组）、`path`、`description`），可通过固定地址获取：

  ```
  https://raw.githubusercontent.com/SparkXAI/SparkXAI-MCP/main/skills/manifest.json
  ```

- **人工查看**：每个 Skill 的版本号在其 `SKILL.md` frontmatter 的 `metadata.version` 字段；整体变更历史见 [CHANGELOG.md](../CHANGELOG.md)——该相对路径按发布后的目录解析（`skills/README.md` 与仓库根的 `CHANGELOG.md` 同级），在源码仓库里浏览本目录时解析不到。
- **致 AI Agent**：在安装、更新或按本仓库说明配置 Skills 时，将本地 `SKILL.md` 的 `metadata.version` 与上述 manifest 中同名 Skill 的版本比较。本地版本更低时，列出过期 Skill 并提醒用户更新；正常 MCP 查询期间不要重复检查或打断用户。
- **发布基线**：准备发布时，以 `main` 分支线上 `manifest.json` 为版本基线。同一未发布批次内的多轮本地修正合并为一次版本升级，不从尚未发布的本地版本继续递增。
- 发布新版本时，`manifest.json` 与 frontmatter 会同步更新，并打对应的 git tag / GitHub Release。

## 安装

- **能让 AI 自己动手的助手**（Claude Code、ChatGPT Codex、Cursor 等）：把 Skill 目录发给它，说一句"帮我装上"。**先确定自己用哪个工具族**（manifest 里的 `toolFamily`），装该族 `required: true` 的条目，再按需加该族的可选项。Sponsored Ads 目前是 8 个必装；只用其中一族的客户，永远不需要另一族的必装 Skill。
- **聊天 / 界面类助手**（Claude 网页版或桌面 App、Cherry Studio、扣子 Coze 等）：在各自设置里手动添加（以 Claude 为例：设置 → Skills → 上传，逐个添加）。

## 目录结构

```
skills/
├── manifest.json              # 机器可读版本清单
├── sparkx-query-ads-performance/     # 必装
├── sparkx-query-entity-metadata/     # 必装
├── sparkx-query-operation-log/       # 必装
├── sparkx-create-ai-group/           # 必装
├── sparkx-edit-ai-group/             # 必装
├── sparkx-delete-ai-group/           # 必装
├── sparkx-edit-ads/                  # 必装
├── sparkx-create-campaign/           # 必装
├── sparkx-manage-keyword-list/       # 可选
├── sparkx-manage-sa-labels/          # 可选
├── sparkx-manage-product-lines/      # 可选
├── sparkx-query-market-data/         # 可选
├── sparkx-weekly-ads-report/         # 可选
├── sparkx-monthly-ads-report/        # 可选
├── sparkx-ads-structure-analysis/    # 可选
├── sparkx-product-diagnosis/         # 可选
├── sparkx-asin-deep-dive/            # 可选
├── sparkx-search-term-diagnosis/     # 可选
├── sparkx-sqp-insight/               # 可选
├── sparkx-category-scorecard/        # 可选
├── sparkx-promo-prep/                # 可选
├── sparkx-promo-monitor/             # 可选
├── sparkx-promo-reset/               # 可选
└── sparkx-ai-managed-audit/          # 可选
```

每个 Skill 是一个独立目录，含 `SKILL.md`（name / description / metadata.version 与方法论）和 `references/`（字段参考、示例查询等）。
