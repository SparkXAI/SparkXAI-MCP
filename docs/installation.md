# SparkX AI MCP 安装说明

> **致 AI Agent：** 代用户配置时，分别确认 MCP 连接已验证、适用的必装 Skills 已装齐。两项都完成才算安装完成；必装范围以 [Skills manifest](../skills/manifest.json) 为准。

完整走完 4 步：**选择授权方式 → 连接并验证 MCP → 安装 Skills → 开始使用**。全程约 5 分钟。

> 前提：你需要一个**支持 MCP 的 AI 助手**。最简单、最推荐用 **WorkBuddy**（国内）或 **Claude**（海外，Desktop 应用或 Code CLI）；也支持 ChatGPT Codex、Cherry Studio、扣子 Coze、OpenClaw、Hermes、Cursor、Cline 等。

---

## 第一步 · 选择授权方式

SparkX AI MCP 支持 OAuth 和 MCP Token 两种授权方式。两种方式共用一个 Server URL；实际可用的工具和可访问的店铺取决于 SparkX 账号权限及本次授权范围，不保证两种方式看到的工具和店铺完全一样。

### 方式 A · OAuth

适用于支持 MCP OAuth 的客户端。连接时会打开 SparkX 登录授权页面，无需创建、复制或保存 Token。授权完成后，客户端会自动维护连接状态。

### 方式 B · MCP Token

适用于暂不支持 OAuth 的客户端、自动化脚本，或企业要求使用固定凭证的场景。

1. 登录 SparkX 后台，点击右上角账号菜单，进入 **MCP & Skills**。
2. 点击「**新建 Token**」，按需选择有效期、授权范围、店铺范围和数据权限。
3. **立即复制并妥善保存**生成的 Token。关闭弹窗后无法再次查看，遗失后需重新创建。

> ⚠️ MCP Token 是访问凭证，请勿共享或粘贴到公开的对话、文档和代码仓库中。

---

## 第二步 · 在你的 AI 助手里配置 MCP

两种授权方式使用同一个 MCP Server。请根据客户端是否支持浏览器授权、使用环境及企业凭证管理要求选择。

- **Server URL**：`https://mcp.sparkx.cn/mcp`
- **传输方式**：Streamable HTTP

### 方式一 · 一句话配置（推荐）

在能让 AI 自己动手配置的客户端（WorkBuddy、Claude、ChatGPT Codex、Cherry Studio、扣子 Coze 等）里，直接把下面这段发给它：

```text
请按安装指南，在当前客户端配置 SparkX AI MCP 并安装 manifest 中适用的必装 Skills：
https://github.com/SparkXAI/SparkXAI-MCP/blob/main/docs/installation.md
沿用我指定的授权方式；未指定时，说明支持的方式并让我选择。使用 OAuth 时，由我本人授权。
完成后调用 SparkX 的 get_user_authorized_context 验证；无法代办时，说明卡在哪一步。
```

**给负责安装的助手：**

1. **先确认能做什么。** 检查当前客户端及会话支持的安装和授权方式。用户已指定 OAuth 或 MCP Token 时沿用；未指定时，简要说明本客户端支持的方式和各自适用场景，等用户选择后再开始授权。指定方式不可用时，说明原因，不要擅自切换。
2. **按授权方式选安装路线。** 只有插件与所选授权方式兼容，且当前会话能安装时，才用 Plugin 路线。本仓库当前插件使用 MCP Token；选 OAuth 时走下方 OAuth 配置。无法操作 Marketplace 时，先检查是否可以通过客户端设置、配置文件或受支持的命令手动添加 MCP。两条路线都不能代办时，完成其他可做的步骤，并告诉用户具体要在哪个界面做哪一步。
3. **由用户完成 OAuth 授权。** 使用客户端内置的授权流程；需要构造或检查请求时，遵循下方 [OAuth 请求前检查](#oauth)，不要猜测参数。打开页面前告知用户，由用户本人登录、核对授权范围并确认。
4. **验收连接和 Skills。** 调用当前 SparkX 连接的 [`get_user_authorized_context`](#验证连接)，核对授权的店铺。再按 [Skills 安装说明](#第三步--安装-skills) 确认适用的必装 Skills 已完整安装；插件已经装齐的不要重复安装。若客户端需要新会话才能加载工具，说明哪些步骤已完成、哪些还没验证。

### 方式二 · Plugin 安装

#### 桌面端 App

> 普通 Claude Desktop / Claude 网页版的 Chat 模式请使用下方 [Custom Connector](#claude-desktop-与-claude-网页版custom-connector无需配置文件) 连接 MCP。Custom Connector 只提供 MCP Tools，Skills 需要在 **Settings → Skills** 中单独添加。以下 marketplace 安装流程仅适用于 Claude Code Desktop。

##### Claude Code Desktop

1. 切换到 **Code** 标签页。
2. 点击输入框旁的 **+ → Plugins → Add plugin**，打开 Plugin browser。
3. 在 **Marketplaces** 中选择从 repository 添加，输入 `SparkXAI/SparkXAI-MCP`。
4. 找到并安装 **SparkX AI MCP**。Plugin 会同时安装 MCP server 和全部 23 个 Skills。

> **注意：**Claude Code Desktop 不支持 `/plugin` 命令。该命令仅用于 Claude Code CLI；桌面端请使用 Plugin browser。

##### ChatGPT Desktop · Codex

1. 点击左侧边栏的 **Plugins**。
2. 点击右上角的 **Add → Add a marketplace**。
3. 输入 `SparkXAI/SparkXAI-MCP` 并添加 marketplace。
4. 在 **Plugins** 中找到新添加的 marketplace，然后安装 **SparkX AI MCP**。
5. 新建一个 Codex 任务，MCP server 和全部 23 个 Skills 将在新任务中可用。

> **注意：**ChatGPT 桌面端 Codex 不支持 `/plugin` 或 `/plugins` 命令。`/plugins` 仅用于 Codex CLI；桌面端必须通过左侧边栏的 Plugins 操作。

桌面端界面参考：[Claude Code Desktop](https://code.claude.com/docs/en/desktop#install-plugins) · [ChatGPT / Codex Plugins](https://learn.chatgpt.com/docs/plugins)

#### 命令行 CLI

##### Claude Code CLI

```text
/plugin marketplace add SparkXAI/SparkXAI-MCP
/plugin install sparkx-ai-mcp@sparkx-ai
```

##### Codex CLI

```bash
codex plugin marketplace add SparkXAI/SparkXAI-MCP
codex
```

进入 Codex CLI 后输入 `/plugins`，从 `sparkx-ai` marketplace 中选择并安装 **SparkX AI MCP**，然后启动新会话。

Plugin 会同时安装 MCP server 和全部 23 个 Skills。当前 Plugin 配置使用 `SPARKX_AI_TOKEN`；设置环境变量并启动新会话。若选择 OAuth，请使用下方 OAuth 配置。

### 方式三 · 手动配置

> ⚠️ **配置完成 ≠ 安装完成**：添加 MCP server 后，务必继续 [第三步 · 安装 Skills](#第三步--安装-skills)，按 manifest 安装适用的必装 Skills。

> **🤖 致 AI Agent：** 以下列出多种客户端的配置示例，每种客户端的配置文件名称和格式各不相同。请根据用户实际使用的客户端，选择对应的配置方式写入正确的文件，不要混淆不同客户端的配置文件。

#### OAuth

> **🤖 AI Agent / 自研客户端 OAuth 请求前检查：**请遵循 [MCP Authorization 规范](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization)，先完成 authorization server discovery，再构造请求。发送 authorization request 或 token request 前，必须校验 discovery 得到的端点和当前流程要求的全部字段。尤其要在两类请求中都传递 `resource=https://mcp.sparkx.cn/mcp`，使用 Authorization Code + PKCE（`S256`）并保证 `code_verifier` 匹配，使用与注册信息完全一致的 `redirect_uri`，同时生成并校验 `state`。如果必需的元数据或字段缺失、冲突，应停止并报告问题，不得猜测参数或发送不完整请求。标准 MCP 客户端通常会自动处理这些要求，不要让用户把 OAuth 参数拼接到 Server URL。

##### Claude Desktop 与 Claude 网页版：Custom Connector（无需配置文件）

Claude Desktop 和 Claude 网页版可以通过 Custom Connector 直接连接远程 MCP Server，无需编辑 `mcp.json`、安装 Node.js 或运行 `npx`。

1. 根据套餐添加连接器：
   - **Pro / Max**：打开 **Customize → Connectors → + → Add custom connector**。
   - **Team / Enterprise**：由组织的 Owner 或 Primary Owner 打开 **Organization settings → Connectors → Add → Custom → Web**。普通成员不能自行添加。
2. 添加时填写：
   - **Name**：`SparkX AI MCP`
   - **Remote MCP server URL**：`https://mcp.sparkx.cn/mcp`
3. 点击 **Add**。Team / Enterprise 成员随后在 **Customize → Connectors** 中找到该连接器并点击 **Connect**；Pro / Max 用户直接点击 **Connect**。
4. 在打开的浏览器页面中登录 SparkX 并确认个人授权。
5. 返回 Claude，连接器显示 **Connected** 后即可使用 MCP Tools，无需重启。

##### Claude Code CLI / Desktop 的 Code 标签页

```bash
claude mcp add --transport http sparkx-ai-mcp https://mcp.sparkx.cn/mcp
```

添加后输入 `/mcp`，选择 `sparkx-ai-mcp` 并按提示打开浏览器完成授权。

##### ChatGPT Codex

将以下配置合并到 `~/.codex/config.toml`；如果已有同名配置，更新该节并保留其他配置。OAuth 路线不设置 Bearer Token：

```toml
[mcp_servers.sparkx-ai-mcp]
url = "https://mcp.sparkx.cn/mcp"
```

把添加配置和启动授权分开。不要把 `codex mcp add` 当成只写配置的命令，一些版本可能立即启动授权。授权时使用当前客户端的 OAuth 流程。若使用的 Codex CLI 支持 `--no-browser`，可先生成授权链接，检查后再打开：

```bash
codex mcp login sparkx-ai-mcp --no-browser
```

不要混用桌面端与独立 CLI 的配置或授权状态。检查生成的链接符合上方 OAuth 要求，且只有一个值为 `https://mcp.sparkx.cn/mcp` 的 `resource`。链接不符合要求时不要打开或手动改写；通过检查后，保持同一次登录流程，由用户在浏览器中完成授权，再返回 Codex 验证。

##### 其他支持 OAuth 的 MCP 客户端

在客户端的 MCP 设置中添加远程 / Streamable HTTP server：

```text
https://mcp.sparkx.cn/mcp
```

选择 **OAuth**、**登录**或**授权**，并按客户端提示完成浏览器授权。

> **OAuth 兼容性：**客户端必须在 authorization request 和 token request 中传递 `resource`，其值为完整的 MCP Server URL：`https://mcp.sparkx.cn/mcp`。符合 MCP OAuth 规范的客户端会自动处理，用户无需手动配置，也不要将 `resource` 拼接到 Server URL。自研客户端或手动实现 DCR + PKCE 时需要显式支持，并遵守上方请求前检查要求。

#### MCP Token

##### Claude Code CLI / Desktop 的 Code 标签页

```bash
claude mcp add --transport http sparkx-ai-mcp https://mcp.sparkx.cn/mcp --header "Authorization: Bearer <你的TOKEN>"
```

建议保持默认的 **local scope**（仅当前项目文件夹），token 不会散落到其他项目。

##### Claude Desktop（Chat，UI 无 Bearer 选项时）

编辑 `claude_desktop_config.json`（Windows：`%APPDATA%\Claude\`；macOS：`~/Library/Application Support/Claude/`），用 `mcp-remote` 包一层后重启：

```json
{
  "mcpServers": {
    "sparkx-ai-mcp": {
      "command": "npx",
      "args": ["mcp-remote", "https://mcp.sparkx.cn/mcp", "--header", "Authorization: Bearer ${SPARKX_AI_TOKEN}"],
      "env": { "SPARKX_AI_TOKEN": "<你的token>" }
    }
  }
}
```

##### ChatGPT Codex（`~/.codex/config.toml`）

```toml
[mcp_servers.sparkx-ai-mcp]
url = "https://mcp.sparkx.cn/mcp"
bearer_token_env_var = "SPARKX_AI_TOKEN"
http_headers = {}
```

##### OpenClaw

```bash
openclaw mcp add sparkx-ai-mcp \
  --url https://mcp.sparkx.cn/mcp \
  --transport streamable-http \
  --header "Authorization: Bearer $SPARKX_AI_TOKEN"
```

> ⚠️ 旧版 OpenClaw 有个 bug：streamable-http 不转发自定义 Authorization 头（约 2026 年 4 月底起已修复）。遇到 401 先升级到最新版。

##### Hermes（`~/.hermes/config.yaml`）

```yaml
mcp_servers:
  sparkx-ai-mcp:
    url: "https://mcp.sparkx.cn/mcp"
    headers:
      Authorization: "Bearer ${SPARKX_AI_TOKEN}"
```

然后在 Hermes 里运行 `/reload-mcp`。

##### 其他 MCP 客户端（Cursor、Cline 等）

在客户端的 MCP 设置里添加一个远程 / Streamable HTTP server，填上面的 URL 和 `Authorization: Bearer <你的TOKEN>` 请求头即可。

---

### 环境变量配置（SPARKX_AI_TOKEN）

仅使用 MCP Token 时需要配置该环境变量。Codex、Hermes 等客户端可从 `SPARKX_AI_TOKEN` 读取 Token，避免把凭证直接写入配置文件。

#### macOS / Linux

临时（当前终端会话有效）：

```bash
export SPARKX_AI_TOKEN=<你的token>
```

永久（写入 shell 配置文件）：

```bash
# zsh（macOS 默认）
echo 'export SPARKX_AI_TOKEN=<你的token>' >> ~/.zshrc && source ~/.zshrc

# bash
echo 'export SPARKX_AI_TOKEN=<你的token>' >> ~/.bashrc && source ~/.bashrc
```

#### Windows

临时（当前 PowerShell 会话有效）：

```powershell
$env:SPARKX_AI_TOKEN = "<你的token>"
```

永久（写入用户环境变量，重启终端后生效）：

```powershell
[System.Environment]::SetEnvironmentVariable("SPARKX_AI_TOKEN", "<你的token>", "User")
```

或通过图形界面：「系统属性」→「高级」→「环境变量」→「用户变量」→「新建」，变量名填 `SPARKX_AI_TOKEN`，变量值填你的 token。

> ⚠️ Token 包含完整权限凭证，不要写入版本控制仓库，不要明文粘贴到聊天记录里。



### 验证连接

完成 OAuth 或 MCP Token 配置后，让助手调用 **SparkX AI MCP** 的 `get_user_authorized_context`。本地有配置或插件显示已安装，不代表连接已验证。当前会话还看不到工具时，按客户端要求重新加载或新建会话后再验证：

| 结果 | 含义 |
|------|------|
| 返回你的 userId 和已授权的店铺列表 | ✅ 连接已验证，核对是否包含要使用的店铺 |
| 返回的授权店铺列表为空 | 连接已响应，但没有验证到可用店铺；检查授权范围 |
| 客户端提示登录或授权 | OAuth 尚未完成，按提示打开页面授权 |
| 返回 401 | 凭证缺失或无效。检查 OAuth 授权是否失效，或 MCP Token 是否错误、过期或被禁用 |
| 返回 403 | 请求被拒绝。根据错误信息检查本次授权是否缺少所需权限，以及账号是否有权访问目标店铺或功能 |
| 超时 | 检查网络 |

---

## 第三步 · 安装 Skills

Skills 在本仓库 [`skills/`](../skills/) 目录，分两类：

如果你在 SparkX AI Skill Hub 中查找，请使用 [README 对照表](../README.md#skills)中的「SparkX AI Skill Hub 官方名称」。下面的 `sparkx-*` 是 GitHub 安装标识，与 Hub 展示名称一一对应。

> **致 AI Agent：** 安装或更新前，读取 [`skills/manifest.json`](../skills/manifest.json)，安装适用范围内标为 `required: true` 的 Skills；如果 manifest 按 `toolFamily` 分类，只安装用户所需工具族的必装项。已完整安装的不用重复安装，可选项仅在用户确认后安装。通过 `SKILL.md` 的 `metadata.version` 核对版本；低于 manifest 时提示更新，缺失或无法读取时不要报告已装齐，也不要仅凭版本相同认定文件完整。正常查询期间不要重复检查。

从仓库检出或 ZIP 安装时，**递归复制整个 Skill 目录**，不要只下载 `SKILL.md`。安装后对照源目录验证所有文件，包括 `references/` 和确实随该 Skill 发布的 `scripts/`。新版无脚本的这两个 Skill 必须分别包含 `sparkx-sqp-insight/references/data-sources.md` 和 `sparkx-category-scorecard/references/data-contract.md`。升级时整目录替换，不把旧脚本或说明留在生效目录；缺文件就报安装不完整并重新安装。MCP 连通不代表 Skill 已装完整。

必装 / 可选按**工具族**划分：用哪个工具族，就装哪个工具族的必装 Skills。

#### Sponsored Ads

**必装（8 个）**——覆盖基础查询、托管组管理、SP Campaign 创建和广告实体编辑：

- `sparkx-query-ads-performance` — 广告效果查询
- `sparkx-query-entity-metadata` — 实体配置查询
- `sparkx-query-operation-log` — 操作日志查询
- `sparkx-create-ai-group` — 创建 AI 托管组
- `sparkx-edit-ai-group` — 编辑单个或批量 AI 托管组
- `sparkx-delete-ai-group` — 删除 AI 托管组
- `sparkx-edit-ads` — 编辑支持的线上 Campaign、关键词、Target、推广商品和否定投放设置
- `sparkx-create-campaign` — 创建 SP、SB 或 SD Campaign，包括广告组、推广商品、投放、否定投放、广告位和可选 AMC 受众设置；向已有任意类型 Campaign 新增广告组；创建广告组合

**可选工具 Skills（4 个）**——额外的 MCP 工具，各自有独立权限，按账号已开通的加装：

- `sparkx-manage-keyword-list` — 词库的增删改查，Campaign、广告组和托管组按 id 引用（`amazon_sa_keywords_list:write`）
- `sparkx-manage-sa-labels` — 活动 / 关键词 / ASIN 的标签：搜索查看、创建、编辑、移动、删除、挂载与解除关联（`amazon_sa_label:write`）
- `sparkx-manage-product-lines` — 产品线（产品线管理页的两级树）：列出、按 ASIN 反查、新建、重命名、调整父级、删除，以及添加、移除、替换、清空产品线下的 ASIN；写操作立即生效、不可撤销（`amazon_sa_label:write`）
- `sparkx-query-market-data` — 按工具分别授权：市场搜索表现需 `sqp:read`，ABA 排名需 `amazon_sa_performance_data:read`，品牌同行基准需 `benchmark:read`。缺一项不影响已获授权的其他查询。

**可选（12 个）**——进阶分析与运营场景，装完必装的再按需添加（位于 [`skills/`](../skills/)）：

- `sparkx-weekly-ads-report` — 广告周报
- `sparkx-monthly-ads-report` — 广告月报
- `sparkx-ads-structure-analysis` — 广告结构分析
- `sparkx-product-diagnosis` — 商品诊断
- `sparkx-asin-deep-dive` — 单 ASIN 深度诊断
- `sparkx-search-term-diagnosis` — 搜索词诊断
- `sparkx-sqp-insight` — 指定搜索词或 ASIN 的 SQP / ABA 诊断
- `sparkx-category-scorecard` — 类目表现与匹配的品牌同行区间
- `sparkx-promo-prep` — 大促前准备
- `sparkx-promo-monitor` — 大促中盯盘
- `sparkx-promo-reset` — 大促后配置复位
- `sparkx-ai-managed-audit` — AI 托管组诊断：按可配置的成功标准给托管活动评级

#### Amazon DSP

**必装（1 个）**——使用 DSP 工具时安装（每个 DSP 工具各需一个权限，与 Sponsored Ads 分开——`get_dsp_perf` 需 `amazon_dsp_performance_data:read`，`get_dsp_entity_metadata` 需 `amazon_dsp_ads_configuration:read`，`get_dsp_operation_log` 需 `amazon_dsp_ads_logs:read`）：

- `sparkx-query-dsp` — 查询 DSP 广告主、订单、line item、创意、受众、商品、供应来源、广告位和 Deal 的配置、效果和变更记录

按你的助手选安装方式：

- **能让 AI 自己动手的助手**（Claude Code、ChatGPT Codex、Cursor 等）：让助手按 manifest 安装缺少的必装 Skills；可选 Skills 按需加装。
- **聊天 / 界面类助手**（Claude 网页版或桌面 App、Cherry Studio、扣子 Coze 等）：在各自设置里手动添加（以 Claude 为例：设置 → Skills → 上传，逐个添加）。

---

## 第四步 · 开始查询

四步走：1）让助手列出你授权的店铺 → 2）选一个店铺 → 3）用自然语言提问 → 4）拿走结果（让它导出表格 / 图表 / 放进报告）。

**示例提示词：**

- 表现：
  - "上周花费最高的 10 个 campaign，带 ACOS。"
  - "这个产品线过去 8 周的 TACOS 趋势。"
  - "本周相比上周 ACOS 上升最多的 5 个 campaign。"
- 配置：
  - "列出所有启用的 SP campaign 及其日预算。"
  - "这个 ASIN 的库存、标题和广告类型资格。"
- 操作日志：
  - "过去 7 天 AI 自动调价的记录。"
  - "谁在什么时候改了这个 campaign 的预算？"

**进阶**：让助手把多个查询综合成一份周报、导出 CSV/Excel，或结合你的成本/目标算出真实利润；把常用提示词做成可复用模板。

---

## 常见问题

**Q：返回 401 Unauthorized？**
先确认客户端已发送有效凭证。OAuth 用户请检查授权是否失效或被撤销；MCP Token 用户请检查 Token 是否配置正确、复制完整、未过期或被禁用。旧版 OpenClaw 用户请先升级客户端。

**Q：返回 403 Forbidden？**
先看错误信息。如果明确缺少某项授权权限，再为 OAuth 连接或 MCP Token 补授权；如果是账号无权访问目标店铺或功能，应检查 SparkX 账号权限，重新登录不会扩大账号权限。

**Q：能查多久以前的数据？**
广告效果和操作日志的查询起始日期最早可到 15 个月前。日级广告效果和操作日志单次最多查 90 个自然日；查更长范围需分段。广告活动的小时级（AMS）效果支持 SP、SB、SD，关键词×广告位的小时级视图仅支持 SP；这两类小时级查询单次最多查 7 个自然日。

**Q：数据是实时的吗？**
与 SparkX AI 平台数据更新节奏一致，非秒级实时。

**Q：能查哪些店铺？**
取决于你的 SparkX 账号权限及本次 OAuth 或 MCP Token 的授权范围，最终可见范围不会超过账号本身的权限。

**Q：这一版支持哪些写操作？**
支持创建、编辑和删除 AI 托管组，创建 SP、SB 或 SD Campaign 及广告组合，管理词库、标签与产品线，以及修改 Campaign 预算、状态、SP 竞价策略、广告位加价和 AMC 受众加价；也支持管理关键词和 Target 的状态与竞价、推广商品及支持的否定投放。写操作会直接修改线上配置并生效，执行前必须核对 Profile 和对象，在要求确认的操作中确认具体变更，并在执行后回查。暂不支持使用独立删除操作，但支持通过状态更新归档 Campaign。

**Q：托管组管理有哪些暂不支持的设置？**
创建或编辑 SP/SB 托管组时，可以按 ID 引用已有词库，用于品牌词、竞品词、定向收割排除和否定定向排除；两项排除的名单类型只读。

托管组排期仅支持 SP/SB 读写，SD 无排期工具。现有模板可以读取并用于创建或编辑托管组，但可复用模板本身仍需在平台创建和编辑。RBA 规则配置可读（含条件、动作、周期与分时矩阵）、不可改；行动空间支持从 RBA 切换为 AI，不支持从 AI 切换为 RBA。
