# SparkX AI MCP

把 SparkX AI 的广告能力接进你自己的 AI Agent（WorkBuddy、Claude、ChatGPT 等），数据从此融入你的工作流——大白话查数据、做分析、算真账，还能和你自己的成本、利润、目标放在一起算。完成授权后，无需反复登录平台、导出表格或在系统之间来回切换。

SparkX AI MCP 支持数据查询、AI 托管组管理、SP/SB/SD Campaign 与广告组创建、广告组合创建、词库、标签与产品线管理，以及 Amazon Sponsored Ads 广告实体编辑。可创建包含广告组、推广商品、投放与广告位设置的 SP、SB 或 SD Campaign，也可在已有任意类型的 Campaign 下新建广告组，并可创建广告组合；可修改 Campaign 预算、状态和 SP 竞价策略，调整广告组合归属、组合预算与起止日期、广告组状态，并管理关键词与 Target 的状态和竞价，以及推广商品和否定投放。暂不支持使用独立删除操作，但支持通过状态更新归档 Campaign。

SparkX AI MCP 还可以**只读查询 Amazon DSP**：广告主、订单、line item、创意、受众、商品、供应来源、广告位和 Deal 的当前配置、指定日期范围的效果数据和变更记录。DSP 权限与 Sponsored Ads 分开，每个 DSP 工具各有一个权限。

---

## 能帮你做什么

- **用自然语言查你的数据**——直接问「上周各 campaign 按 ACOS 排个序」「这个产品线最近 8 周的 TACOS 趋势」，完成授权后无需反复登录或导表。
- **结合你自己的数据算真账**——把你的成本 / 毛利 / 目标交给 AI，让它拉广告花费：「按真实毛利，哪些 campaign 在亏钱——砍还是加？」这种需要把广告数据和你自己的业务数据合起来算的问题，平台单独算不出来。
- **沉淀你自己的玩法**——把常用问法存成模板，甚至设成每周一自动跑的周报 routine。
- **管理 AI 托管组**——在明确确认后创建、编辑或删除托管组，并在操作后回查实际状态。
- **创建 SP、SB 或 SD Campaign**——创建任意支持类型的 Campaign，包含广告组、推广商品、自动/关键词/商品投放、否定投放和广告位设置，并可创建广告组合，执行前先展示完整结构。
- **编辑线上广告实体**——修改 Campaign 预算、状态、SP 竞价策略、广告位加价和 AMC 受众加价，调整关键词或 Target 竞价，并管理推广商品和否定投放。写操作会直接在线上账号生效，执行前必须确认对象和具体变更。
- **诊断搜索词**——按固定规则给搜索词分类，结合店铺客单价与目标 ACOS 推导门槛，识别浪费花费、否词候选、扶正候选和精准词碎片。
- **安全复位大促调整**——找回大促期间人为修改的出价、预算、广告位溢价和托管组设置，可全部复位，也可按大促后表现分阶段回落；执行前预览、执行后回读。

### 你能查询和管理什么

| 类别 | 内容 |
|------|------|
| **报表 / 效果数据** | 曝光、点击、花费、销售额、ACOS、ROAS、CTR、CVR、CPC 等；AI 托管口径指标；总销售额、TACOS、会话次数、Buy Box 等业务指标 |
| **实体配置 / 元数据** | 广告活动、广告组、投放、推广商品、ASIN、托管组、产品线信息等 |
| **操作日志** | 人工与 AI 的操作记录，可按操作者、动作类型、实体、时间窗筛选 |
| **AI 托管组管理** | 创建、编辑和删除 SP、SB、SD 托管组；调整支持的托管目标、预算、活动归属和 AI 行动空间设置 |
| **Amazon DSP（只读）** | 广告主、订单（DSP 广告活动）、line item、创意、受众、商品、供应来源、广告位和 Deal：配置、效果和变更记录。每个 DSP 工具各需一个权限；DSP 数据与 Sponsored Ads 分开呈现，不合并计算 |
| **广告实体管理** | 创建 SP、SB 或 SD Campaign 及广告组合；修改 Campaign 预算、状态、SP 竞价策略、广告位加价和 AMC 受众加价；管理关键词和 Target 的状态与竞价；归档推广商品；创建、复制或更新支持的否定投放 |

---

## 支持的 AI 助手

以下 AI 助手均已完成接入测试、验收通过：

| AI 助手 | 类型 | 推荐 |
|---------|------|------|
| **WorkBuddy** | 国内 | ⭐ 国内优先推荐 |
| **Claude Code** | 海外 | ⭐ 海外优先推荐 |
| **ChatGPT** | 海外 | ⭐ 海外优先推荐 |
| Hermes | 国内 | |
| Cherry Studio | 国内 | |
| 扣子 Coze | 国内 | |
| OpenClaw | 国内 | |

---

## 快速开始（4 步）

1. **选择授权方式并连接 MCP**——SparkX AI MCP 同时支持 OAuth 和 MCP Token，请根据客户端能力与使用场景选择。
2. **验证连接**——调用 `get_user_authorized_context`，确认已授权的店铺范围。
3. **安装 Skills**——本仓库 [`skills/`](skills/) 目录，强烈推荐安装，显著降低查询出错率。
4. **开始查询**——用自然语言提问。

### Plugin 安装（Claude Code / Codex）

先添加 marketplace，再安装 plugin。桌面端 App 请在 Plugins 设置中操作；命令行用户可使用 CLI 命令。详见下方 [Plugin 安装指南](#plugin-安装指南) 或 **[安装说明 · 方式二](docs/installation.md#方式二--plugin-安装)**。

### 一句话配置（推荐）

在支持 AI 自主配置的客户端（WorkBuddy、Claude、ChatGPT Codex、Cherry Studio 等）里直接发送：

```text
请按安装指南，在当前客户端配置 SparkX AI MCP 并安装 manifest 中适用的必装 Skills：
https://github.com/SparkXAI/SparkXAI-MCP/blob/main/docs/installation.md
沿用我指定的授权方式；未指定时，说明支持的方式并让我选择。使用 OAuth 时，由我本人授权。
完成后调用 SparkX 的 get_user_authorized_context 验证；无法代办时，说明卡在哪一步。
```

如何选择安装路线、验证连接和确认 Skills 已装齐，见 **[安装说明 →](docs/installation.md#方式一--一句话配置推荐)**。

---

## Skills

MCP 的 Tool 决定 AI"能拿到什么数据"，Skill 决定 AI"把数据用得好不好"。每个 Skill 属于一个**工具族**——Sponsored Ads 或 Amazon DSP，**必装 / 可选按工具族划分**：用哪个工具族，就装哪个工具族的必装 Skills。

从 SparkX AI Skill Hub 查找时，请使用第一列的官方名称；从 GitHub 安装时，使用对应的 `sparkx-*` 标识。

### Sponsored Ads

**必装（8 个）**——基础查询、托管组管理、SP Campaign 创建和广告实体编辑能力：

| SparkX AI Skill Hub 官方名称 | GitHub Skill 标识 | 对应 MCP Tool | 用途 |
|-----------------------------|-------------------|--------------|------|
| Amazon SA广告数据查询工具 | [sparkx-query-ads-performance](skills/sparkx-query-ads-performance/) | `get_ads_perf` | 查询广告效果指标：花费、ACOS、ROAS、趋势、排名、同环比，以及小时级（AMS）与关键词×广告位 |
| Amazon SA广告配置查询工具 | [sparkx-query-entity-metadata](skills/sparkx-query-entity-metadata/) | `get_entity_metadata` | 查询实体配置：广告活动 / 广告组 / 投放 / ASIN / 托管组的名称、状态、设置，以及托管组排期与规则模式的规则配置 |
| Amazon SA广告操作日志查询 | [sparkx-query-operation-log](skills/sparkx-query-operation-log/) | `get_operation_log` | 查询操作日志：人工与 AI 的调价、调预算、启停记录 |
| Amazon SA托管组创建工具 | [sparkx-create-ai-group](skills/sparkx-create-ai-group/) | `create_sd_ai_managed_group` / `save_sp_sb_ai_managed_group` / `save_sp_sb_ai_group_schedule` / `get_ai_group_template` | 创建 SP、SB 或 SD AI 托管组，可套用平台模板，并可继续设置 SP/SB 排期 |
| Amazon SA托管组编辑工具 | [sparkx-edit-ai-group](skills/sparkx-edit-ai-group/) | `edit_sd_ai_managed_group` / `save_sp_sb_ai_managed_group` / `save_sp_sb_ai_group_schedule` / `get_ai_group_template` | 编辑单个或批量 AI 托管组，套用模板，维护 SP/SB 排期 |
| Amazon SA托管组删除工具 | [sparkx-delete-ai-group](skills/sparkx-delete-ai-group/) | `delete_ai_managed_group` | 删除托管组，并释放或迁移其中的 Campaign |
| Amazon SA广告编辑工具 | [sparkx-edit-ads](skills/sparkx-edit-ads/) | `batch_update_ads` | 编辑线上 Campaign 设置、关键词和 Target 竞价/状态、推广商品及否定投放；受保护操作需要明确的两阶段确认 |
| Amazon SA广告活动创建 | [sparkx-create-campaign](skills/sparkx-create-campaign/) | `create_sp_sb_campaign` / `create_sd_campaign` / `create_sp_ad_group` / `create_sb_ad_group` / `create_sd_ad_group` / `create_portfolio` | 创建 SP、SB 或 SD Campaign，包括广告组、推广商品、自动/关键词/商品投放、否定投放、广告位和可选 AMC 受众设置；向已有任意类型 Campaign 新增广告组；创建广告组合 |

**可选工具 Skills（4 个）**——额外的 MCP 工具，各自有独立权限，按账号已开通的加装：

| SparkX AI Skill Hub 官方名称 | GitHub Skill 标识 | 对应 MCP Tool | 用途 |
|-----------------------------|-------------------|--------------|------|
| Amazon SA词库管理 | [sparkx-manage-keyword-list](skills/sparkx-manage-keyword-list/) | `get_keyword_list` / `create_keyword_list` / `update_keyword_list` / `delete_keyword_list` | 词库的增删改查，Campaign、广告组和托管组按 id 引用 |
| Amazon SA 标签管理 | [sparkx-manage-sa-labels](skills/sparkx-manage-sa-labels/) | `query_labels` / `query_label_resources` / `save_labels` / `delete_labels` / `manage_label_resources` | 管理活动 / 关键词 / ASIN 的标签：搜索与查看，创建手动 / 规则 / 自动标签，编辑、移动、删除，以及挂载或解除关联。需要 `amazon_sa_label:write` 权限 |
| Amazon SA 产品线管理 | [sparkx-manage-product-lines](skills/sparkx-manage-product-lines/) | `query_product_lines` / `save_product_lines` / `delete_product_lines` / `manage_product_line_asins` | 管理产品线（产品线管理页的两级树）：列出产品线及其子级、ASIN 数量、创建人和更新人；查看产品线下的 ASIN；按 ASIN 反查所属产品线；新建、重命名、改店铺、调整父级；删除；添加、移除、替换、清空产品线下的 ASIN。写操作立即生效、不可撤销。需要 `amazon_sa_label:write` 权限 |
| 市场与同行数据查询 | [sparkx-query-market-data](skills/sparkx-query-market-data/) | `get_market_search_perf` / `get_aba_search_term_rank` / `get_peer_benchmark` | 按工具分别授权：市场搜索表现需 `sqp:read`，ABA 排名需 `amazon_sa_performance_data:read`，品牌同行基准需 `benchmark:read`。缺一项不影响已获授权的其他查询 |

**可选（12 个）**——进阶分析与运营场景，装完必装 Skills 后按需添加：

| SparkX AI Skill Hub 官方名称 | GitHub Skill 标识 | 用途 |
|-----------------------------|-------------------|------|
| 广告数据周报 | [sparkx-weekly-ads-report](skills/sparkx-weekly-ads-report/) | 广告周报：KPI 环比、7 天趋势、异常摘要、Top 变化榜、下周行动建议 |
| 广告数据月报 | [sparkx-monthly-ads-report](skills/sparkx-monthly-ads-report/) | 广告月报：全月 KPI（环比 + 同比）、结构拆解、商品与关键词分析 |
| 广告结构分析 | [sparkx-ads-structure-analysis](skills/sparkx-ads-structure-analysis/) | 广告结构分析：按广告类型 / 站点 / 组合 / 工作日 / 小时及 Campaign 体量分层等维度定位结构错配 |
| 商品诊断 | [sparkx-product-diagnosis](skills/sparkx-product-diagnosis/) | 商品诊断：ASIN 健康度分层、变体对比、去留优化建议 |
| 搜索词流量诊断 | [sparkx-search-term-diagnosis](skills/sparkx-search-term-diagnosis/) | 搜索词诊断：按固定规则分类搜索词，并结合店铺门槛输出花费分布、否词候选、扶正候选和精准词碎片 |
| ASIN 深度诊断 | [sparkx-asin-deep-dive](skills/sparkx-asin-deep-dive/) | ASIN 深度诊断：针对单个 ASIN 或父 ASIN，看流量从哪来、有多集中，广告怎么搭的，哪个变体该拿预算，库存会不会拖停投放，以及 ACOS 被什么机制推高——每个数字都标明支撑它的证据级别 |
| 类目记分卡 | [sparkx-category-scorecard](skills/sparkx-category-scorecard/) | 检查指定类目或已确认 ASIN 的广告表现与匹配的品牌同行区间；仅用 MCP，只读 |
| SQP 洞察 | [sparkx-sqp-insight](skills/sparkx-sqp-insight/) | 定向诊断搜索词或 ASIN 的 SQP、ABA 和市场差异；仅用 MCP，只读 |
| 大促前准备 | [sparkx-promo-prep](skills/sparkx-promo-prep/) | 大促前准备：检查库存、预算与投放阻塞，按大促预算制定方案，为不同角色的托管组设置匹配排期，并在确认后调整预算、竞价和广告位 |
| 大促中盯盘 | [sparkx-promo-monitor](skills/sparkx-promo-monitor/) | 大促中盯盘：对比小时投放节奏，识别预算、效率和库存风险，给出小步调整建议并在确认后执行 |
| 大促调整复位 | [sparkx-promo-reset](skills/sparkx-promo-reset/) | 大促调整复位：找回大促期间的人为修改与大促前配置，可全部复位或按大促后表现分阶段回落，并在执行前预览、执行后回读 |
| AI 托管组诊断 | [sparkx-ai-managed-audit](skills/sparkx-ai-managed-audit/) | AI 托管组诊断：按可配置的成功标准给托管活动确定性评级，挑出差级活动，按托管组给出拆组 / 目标 / 人格 / 行动空间的调整建议 |

### Amazon DSP

独立的产品和账号体系：查询对象是 DSP 广告主，不是 Sponsored Ads 店铺。每个 DSP 工具各有自己的权限——`get_dsp_perf` 需 `amazon_dsp_performance_data:read`，`get_dsp_entity_metadata` 需 `amazon_dsp_ads_configuration:read`，`get_dsp_operation_log` 需 `amazon_dsp_ads_logs:read`，首次授权都不会带上，所以能查 Sponsored Ads 的连接不一定有 DSP 权限，也可能只能用其中一部分 DSP 工具。

**必装（1 个）**——使用 DSP 工具时安装：

| SparkX AI Skill Hub 官方名称 | GitHub Skill 标识 | 对应 MCP Tool | 用途 |
|-----------------------------|-------------------|--------------|------|
| Amazon DSP广告查询工具 | [sparkx-query-dsp](skills/sparkx-query-dsp/) | `get_dsp_entity_metadata` / `get_dsp_perf` / `get_dsp_operation_log` | 查询 DSP 广告主、订单（DSP 广告活动）、line item、创意、受众、商品、供应来源、广告位和 Deal：当前配置、指定日期范围的效果和变更记录；每次查询一个广告主 |

**安装方式**（任选其一）：

- **Claude Code / Codex / Cursor 等**：把 [`skills/`](skills/) 目录发给 AI，说一句"帮我把必装 Skill 装上"，按用到的工具族安装（Sponsored Ads 8 个、Amazon DSP 1 个），可选 Skills 按需加装。
- **Claude 网页版 / 桌面 App 等界面类助手**：设置 → Skills → 上传，逐个添加。

各 Skill 版本见 [skills/manifest.json](skills/manifest.json)，版本历史见 [CHANGELOG.md](CHANGELOG.md)。

---

## 示例提问

- 「昨天我账户下所有店铺表现如何？找出最需要关注的 5 个问题。」
- 「上周花费最高的 10 个 campaign，带 ACOS。」
- 「最近 30 天对比这几个产品线的表现，从广告结构和定向类型角度给优化建议。」
- 「过去 7 天有哪些 AI 自动调价？分别是为什么？」
- 「谁在什么时候改了这个 campaign 的预算？」
- 「把这 3 个 SP Campaign 创建为一个新的 AI 托管组，先展示完整配置让我确认。」
- 「为这些 ASIN 创建一个暂停状态的 SP Campaign，先展示完整结构让我确认。」
- 「把这个托管组的目标 ACOS 改为 25%，执行前列出原值和新值。」
- 「把这个 Campaign 的日预算改成 100，执行前展示当前预算和新预算。」
- 「暂停这些关键词，执行前确认店铺、Campaign 和广告组。」
- 「这个广告主上个月各 DSP 订单的花费，把平台费、受众费和代理费拆开列。」

**提示词技巧**：说清时间范围、维度、指标、排序、Top N；点名店铺；一次一个意图，复杂需求拆开问。

---

## 当前版本边界

- **写操作直接生效**：托管组和广告实体写操作会直接修改线上配置。只应向可信用户授予写入或删除权限；执行前必须核对 Profile、对象和变更内容，在要求确认的操作中取得明确确认，执行后必须回查。
- **写入范围**：当前支持 AI 托管组管理、SP/SB/SD Campaign 与广告组合创建，以及部分广告实体编辑。可创建 SP、SB 或 SD Campaign 及广告组合，并修改 Campaign 预算、状态、SP 竞价策略、广告位加价和 AMC 受众加价，包括通过状态更新归档 Campaign；暂不支持使用独立删除操作。
- **托管组词库设置**：创建或编辑 SP/SB 托管组时，可按 ID 引用已有词库，用于品牌词、竞品词、定向收割排除和否定定向排除；两项排除的名单类型只读。
- **其他限制**：托管组排期仅支持 SP/SB 读写。现有模板可以读取并用于创建或编辑托管组，可复用模板本身仍需在平台创建和编辑。RBA 规则配置可读、不可改；行动空间支持从 RBA 切换为 AI，不支持反向切换。
- **Amazon DSP 只读**：可查询 DSP 配置、效果和变更记录，每次一个广告主；不能通过 MCP 修改 DSP。每个 DSP 工具各需一个权限，DSP 数据不计入 Sponsored Ads 的汇总、ACOS 或 ROAS。
- **范围**：OAuth 和 MCP Token 共用一个服务地址。实际可用的工具和可访问的店铺取决于 SparkX 账号权限及本次授权范围，可能少于账号本身可访问的范围。
- **历史回溯**：约可查最近 15 个月。
- **非秒级实时**：与 SparkX AI 平台数据更新节奏一致；效果数据默认按天，受支持的 AMS 场景可按小时查询。

---

## Plugin 安装指南

### 桌面端 App

> 普通 Claude Desktop / Claude 网页版的 Chat 模式请使用 [Custom Connector](docs/installation.md#claude-desktop-与-claude-网页版custom-connector无需配置文件) 连接 MCP。Custom Connector 只提供 MCP Tools，Skills 需要在 **Settings → Skills** 中单独添加。Claude Team / Enterprise 需要先由组织的 Owner 或 Primary Owner 添加连接器。以下 marketplace 安装流程仅适用于 Claude Code Desktop。

#### Claude Code Desktop

1. 切换到 **Code** 标签页。
2. 点击输入框旁的 **+ → Plugins → Add plugin**，打开 Plugin browser。
3. 在 **Marketplaces** 中选择从 repository 添加，输入 `SparkXAI/SparkXAI-MCP`。
4. 找到并安装 **SparkX AI MCP**。Plugin 会同时安装 MCP server 和全部 23 个 Skills。

> Claude Code Desktop 不支持 `/plugin` 命令；`/plugin` 仅用于 Claude Code CLI。桌面端请使用上述 Plugin browser。

#### ChatGPT Desktop · Codex

1. 点击左侧边栏的 **Plugins**。
2. 点击右上角的 **Add → Add a marketplace**。
3. 输入 `SparkXAI/SparkXAI-MCP` 并添加 marketplace。
4. 在 **Plugins** 中找到新添加的 marketplace，然后安装 **SparkX AI MCP**。
5. 新建一个 Codex 任务，MCP server 和全部 23 个 Skills 将在新任务中可用。

> ChatGPT 桌面端 Codex 不支持 `/plugin` 或 `/plugins` 命令；`/plugins` 仅用于 Codex CLI。桌面端必须通过左侧边栏的 Plugins 操作。

桌面端界面参考：[Claude Code Desktop](https://code.claude.com/docs/en/desktop#install-plugins) · [ChatGPT / Codex Plugins](https://learn.chatgpt.com/docs/plugins)

### 命令行 CLI

#### Claude Code CLI

```text
/plugin marketplace add SparkXAI/SparkXAI-MCP
/plugin install sparkx-ai-mcp@sparkx-ai
```

#### Codex CLI

```bash
codex plugin marketplace add SparkXAI/SparkXAI-MCP
codex
```

进入 Codex CLI 后输入 `/plugins`，从 `sparkx-ai` marketplace 中选择并安装 **SparkX AI MCP**，然后启动新会话。

Plugin 会同时安装 MCP server 和全部 23 个 Skills。当前 Plugin 配置使用 `SPARKX_AI_TOKEN`；如需使用 OAuth，请按[安装说明中的 OAuth 配置](docs/installation.md#oauth)连接。

### 通用 MCP 客户端

参考[安装说明 · 方式三 · 手动配置](docs/installation.md#方式三--手动配置)，获取 Hermes、OpenClaw、Cherry Studio、Cursor、Cline 等客户端的配置示例。

---

## 安全提示

> OAuth 和 MCP Token 的可访问范围均受 SparkX 账号权限、授权范围和店铺范围限制。OAuth 授权不再使用时请及时撤销；MCP Token 请妥善保管、勿外传，并建议通过环境变量配置。发现异常访问时，应立即撤销授权或禁用 Token。

---

## 相关文件

本仓库同时作为兼容 WorkBuddy、Claude Code、ChatGPT Codex 等 MCP Agent 的 Plugin Marketplace 发布包，包含 Plugin 安装所需的 Skills 和 MCP Server 配置。

| 文件 | 用途 |
|------|------|
| [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) | Claude Code marketplace catalog |
| [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) | Claude Code plugin descriptor |
| [`.agents/plugins/marketplace.json`](.agents/plugins/marketplace.json) | Codex marketplace catalog |
| [`.codex-plugin/plugin.json`](.codex-plugin/plugin.json) | Codex plugin descriptor |
| [`.mcp.json`](.mcp.json) | Claude Code MCP server 配置（`${SPARKX_AI_TOKEN}` 环境变量） |
| [`docs/installation.md`](docs/installation.md) | 详细安装说明（手动配置、plugin 安装、故障排查） |
| [`skills/manifest.json`](skills/manifest.json) | 机器可读的 Skills 清单 |
