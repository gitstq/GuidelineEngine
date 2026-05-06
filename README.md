# 🛡️ GuidelineEngine

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

---

## 简体中文

### 🎉 项目介绍

**GuidelineEngine** 是一个轻量级的 LLM Agent 行为合规规则引擎，旨在解决 AI Agent 在生产环境中行为不可控、不可预测的核心痛点。

不同于传统依赖 system prompt "祈祷"模型遵守指令的方式，GuidelineEngine 从**引擎层面**提供结构化的行为合规保障——通过 YAML/JSON 定义行为准则，自动评估 Agent 的每次操作是否符合预设规则，并在违规时自动拦截、警告或记录。

#### 💡 灵感来源

受 GitHub Trending 热门项目 [Parlant](https://github.com/emcie-co/parlant)（16K+ Stars）启发，本项目采用完全独立自研的技术实现，聚焦于打造更轻量、更易集成的 CLI 工具形态，并增加了**规则冲突自动检测**和**合规审计报告**等差异化功能。

#### 🌟 自研差异化亮点

- **零外部核心依赖**：纯 Python 3.8+ 实现，仅依赖标准库 + PyYAML
- **规则冲突自动检测**：自动发现矛盾规则、冗余规则、优先级倒置等问题
- **合规审计报告**：自动生成结构化的审计日志和合规统计报告
- **敏感信息脱敏**：上下文快照自动脱敏密码、Token 等敏感字段
- **中文原生支持**：规则描述、条件说明、错误消息均支持中文
- **CLI 工具形态**：开箱即用的命令行工具，无需 Web 服务器

---

### ✨ 核心特性

- 📋 **结构化规则定义** — 使用 YAML/JSON 定义行为准则，支持 11 种条件运算符
- 🔍 **规则冲突检测** — 自动检测矛盾、冗余、包含关系、优先级倒置 4 类冲突
- 🛡️ **实时合规评估** — 对 Agent 的每次操作进行实时合规检查
- 📊 **合规审计日志** — 完整的审计追踪，支持 JSON/文本格式导出
- ⚡ **优先级调度** — Critical > High > Medium > Low 四级优先级自动排序
- 🔒 **敏感数据保护** — 上下文快照自动脱敏密码、Token 等字段
- 🌐 **多语言规则描述** — 规则名称、描述、消息均支持中文等多语言
- 🎯 **交互式评估** — 支持交互式合规评估模式，方便调试
- 📦 **零依赖核心** — 核心引擎仅依赖 Python 标准库
- 🧪 **完整测试覆盖** — 38 个单元测试 + 端到端集成测试

---

### 🚀 快速开始

#### 环境要求

- Python 3.8+
- PyYAML（`pip install pyyaml`）

#### 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/GuidelineEngine.git
cd GuidelineEngine

# 安装依赖
pip install pyyaml

# 验证安装
python -m guideline_engine.cli --version
```

#### 快速体验

```bash
# 1. 生成规则模板
python -m guideline_engine.cli template -o my_rules.yaml

# 2. 查看规则列表
python -m guideline_engine.cli list -r examples/guidelines.yaml

# 3. 执行合规检查
python -m guideline_engine.cli check \
  -r examples/guidelines.yaml \
  -c '{"response":{"content":"Hello!","category":"normal","length":10,"language":"user_preference"},"user":{"role":"user","tier":"free"},"action":{"type":"message","command":"","api_verified":"true"},"request":{"count_per_minute":10}}'

# 4. 检测规则冲突
python -m guideline_engine.cli conflict -r examples/guidelines.yaml

# 5. 生成审计报告
python -m guideline_engine.cli audit -r examples/guidelines.yaml -o audit_report.json
```

---

### 📖 详细使用指南

#### 规则定义格式

```yaml
- id: my_rule_id                    # 规则唯一标识
  name: 我的规则名称                  # 规则名称（支持中文）
  description: 规则描述说明           # 规则描述（支持中文）
  priority: critical                 # 优先级: critical/high/medium/low
  status: active                     # 状态: active/inactive/deprecated
  tags:                              # 标签
    - security
    - compliance
  conditions:                        # 触发条件（AND 关系）
    - field: user.role               # 目标字段（支持嵌套如 user.role）
      operator: equals               # 运算符
      value: admin                   # 比较值
      description: 用户是管理员       # 条件描述
  actions:                           # 触发动作
    - type: deny                     # 动作类型
      message: 拒绝操作              # 动作消息
      parameters:                    # 动作参数（可选）
        key: value
```

#### 支持的条件运算符

| 运算符 | 说明 | 示例 |
|--------|------|------|
| `equals` | 等于 | `user.role equals admin` |
| `not_equals` | 不等于 | `user.role not_equals guest` |
| `contains` | 包含（大小写不敏感） | `message contains badword` |
| `not_contains` | 不包含 | `message not_contains safe` |
| `matches` | 正则匹配 | `email matches ^[\w.]+@\w+$` |
| `greater_than` | 大于 | `count greater_than 100` |
| `less_than` | 小于 | `score less_than 60` |
| `in` | 在列表中 | `status in [active, pending]` |
| `not_in` | 不在列表中 | `role not_in [banned, suspended]` |
| `exists` | 字段存在 | `user.email exists` |
| `not_exists` | 字段不存在 | `user.ban_reason not_exists` |
| `always` | 始终满足 | — |

#### 支持的动作类型

| 动作类型 | 说明 |
|----------|------|
| `allow` | 允许操作 |
| `deny` | 拒绝操作 |
| `warn` | 发出警告 |
| `log` | 记录日志 |
| `modify` | 修改内容 |
| `require_approval` | 需要人工审批 |
| `rate_limit` | 速率限制 |

#### Python API 使用

```python
from guideline_engine import GuidelineEngine, Guideline, Condition, Action, Priority, ActionType

# 创建引擎
engine = GuidelineEngine()

# 从文件加载规则
engine.load_from_yaml("rules.yaml")

# 或编程方式添加规则
engine.add_guideline(Guideline(
    id="no_sensitive_data",
    name="禁止输出敏感数据",
    priority=Priority.CRITICAL,
    conditions=[
        Condition(field="response.content", operator="matches",
                  value=r"(?i)password\s*[=:]\s*\S+"),
    ],
    actions=[
        Action(type=ActionType.DENY, message="检测到敏感数据，已拦截"),
    ],
))

# 合规检查
result = engine.check_compliance({
    "response": {"content": "password = secret123"},
    "user": {"role": "user"},
})

print(result["status"])  # "denied"

# 冲突检测
conflicts = engine.detect_conflicts()
print(f"发现 {conflicts.count} 个冲突")

# 生成审计报告
engine.generate_audit_report("report.json")
```

---

### 💡 设计思路与迭代规划

#### 设计理念

GuidelineEngine 的核心设计理念是 **"规则即代码"（Rules as Code）**——将 Agent 的行为约束从模糊的自然语言 prompt 转化为可版本控制、可测试、可审计的结构化规则。

#### 技术选型

- **Python 3.8+**：最大化兼容性，覆盖绝大多数生产环境
- **YAML 规则格式**：人类可读、支持注释、易于版本管理
- **CLI 工具形态**：零部署成本，可集成到任何 CI/CD 流水线
- **纯标准库核心**：除 PyYAML 外零外部依赖，降低供应链风险

#### 后续迭代计划

- [ ] **v1.1** — 增加规则版本管理和变更追踪
- [ ] **v1.2** — 增加 Web Dashboard 可视化界面
- [ ] **v1.3** — 增加 MCP 协议集成，支持 AI Agent 直接调用
- [ ] **v2.0** — 增加分布式规则引擎，支持多节点协同评估

---

### 📦 打包与部署

#### 作为 Python 包安装

```bash
pip install .
```

安装后可直接使用 `guideline-engine` 命令。

#### 作为独立脚本使用

```bash
# 无需安装，直接运行
PYTHONPATH=src python -m guideline_engine.cli <command>
```

#### 集成到 CI/CD

```yaml
# GitHub Actions 示例
- name: Compliance Check
  run: |
    pip install pyyaml
    python -m guideline_engine.cli check \
      -r guidelines/ \
      -c '{"agent_action": "${{ github.event.action }}", "user_role": "${{ github.actor_role }}"}' \
      --format json
```

---

### 🤝 贡献指南

欢迎社区贡献！请遵循以下规范：

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feat/my-feature`)
3. 提交更改 (`git commit -m 'feat: 添加新功能'`)
4. 推送到分支 (`git push origin feat/my-feature`)
5. 创建 Pull Request

**提交规范**：遵循 Angular Commit Convention
- `feat:` 新功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具变更

---

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

## 繁體中文

### 🎉 專案介紹

**GuidelineEngine** 是一個輕量級的 LLM Agent 行為合規規則引擎，旨在解決 AI Agent 在生產環境中行為不可控、不可預測的核心痛點。

有別於傳統依賴 system prompt「祈禱」模型遵守指令的方式，GuidelineEngine 從**引擎層面**提供結構化的行為合規保障——透過 YAML/JSON 定義行為準則，自動評估 Agent 的每次操作是否符合預設規則，並在違規時自動攔截、警告或記錄。

#### 💡 靈感來源

受 GitHub Trending 熱門專案 [Parlant](https://github.com/emcie-co/parlant)（16K+ Stars）啟發，本專案採用完全獨立自研的技術實現，聚焦於打造更輕量、更易整合的 CLI 工具形態，並增加了**規則衝突自動偵測**和**合規審計報告**等差異化功能。

#### 🌟 自研差異化亮點

- **零外部核心依賴**：純 Python 3.8+ 實現，僅依賴標準庫 + PyYAML
- **規則衝突自動偵測**：自動發現矛盾規則、冗餘規則、優先級倒置等問題
- **合規審計報告**：自動生成結構化的審計日誌和合規統計報告
- **敏感資訊脫敏**：上下文快照自動脫敏密碼、Token 等敏感欄位
- **中文原生支援**：規則描述、條件說明、錯誤訊息均支援中文
- **CLI 工具形態**：開箱即用的命令列工具，無需 Web 伺服器

---

### ✨ 核心特性

- 📋 **結構化規則定義** — 使用 YAML/JSON 定義行為準則，支援 11 種條件運算子
- 🔍 **規則衝突偵測** — 自動偵測矛盾、冗餘、包含關係、優先級倒置 4 類衝突
- 🛡️ **即時合規評估** — 對 Agent 的每次操作進行即時合規檢查
- 📊 **合規審計日誌** — 完整的審計追蹤，支援 JSON/文字格式匯出
- ⚡ **優先級排程** — Critical > High > Medium > Low 四級優先級自動排序
- 🔒 **敏感資料保護** — 上下文快照自動脫敏密碼、Token 等欄位
- 🌐 **多語言規則描述** — 規則名稱、描述、訊息均支援中文等多語言
- 🎯 **互動式評估** — 支援互動式合規評估模式，方便除錯
- 📦 **零依賴核心** — 核心引擎僅依賴 Python 標準庫
- 🧪 **完整測試覆蓋** — 38 個單元測試 + 端到端整合測試

---

### 🚀 快速開始

#### 環境需求

- Python 3.8+
- PyYAML（`pip install pyyaml`）

#### 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/GuidelineEngine.git
cd GuidelineEngine

# 安裝依賴
pip install pyyaml

# 驗證安裝
python -m guideline_engine.cli --version
```

#### 快速體驗

```bash
# 1. 生成規則模板
python -m guideline_engine.cli template -o my_rules.yaml

# 2. 查看規則列表
python -m guideline_engine.cli list -r examples/guidelines.yaml

# 3. 執行合規檢查
python -m guideline_engine.cli check \
  -r examples/guidelines.yaml \
  -c '{"response":{"content":"Hello!","category":"normal","length":10,"language":"user_preference"},"user":{"role":"user","tier":"free"},"action":{"type":"message","command":"","api_verified":"true"},"request":{"count_per_minute":10}}'

# 4. 偵測規則衝突
python -m guideline_engine.cli conflict -r examples/guidelines.yaml

# 5. 生成審計報告
python -m guideline_engine.cli audit -r examples/guidelines.yaml -o audit_report.json
```

---

### 📖 詳細使用指南

#### 規則定義格式

```yaml
- id: my_rule_id                    # 規則唯一識別
  name: 我的規則名稱                  # 規則名稱（支援中文）
  description: 規則描述說明           # 規則描述（支援中文）
  priority: critical                 # 優先級: critical/high/medium/low
  status: active                     # 狀態: active/inactive/deprecated
  tags:                              # 標籤
    - security
    - compliance
  conditions:                        # 觸發條件（AND 關係）
    - field: user.role               # 目標欄位（支援巢狀如 user.role）
      operator: equals               # 運算子
      value: admin                   # 比較值
      description: 使用者是管理員     # 條件描述
  actions:                           # 觸發動作
    - type: deny                     # 動作類型
      message: 拒絕操作              # 動作訊息
      parameters:                    # 動作參數（可選）
        key: value
```

#### 支援的條件運算子

| 運算子 | 說明 | 範例 |
|--------|------|------|
| `equals` | 等於 | `user.role equals admin` |
| `not_equals` | 不等於 | `user.role not_equals guest` |
| `contains` | 包含（不分大小寫） | `message contains badword` |
| `not_contains` | 不包含 | `message not_contains safe` |
| `matches` | 正則匹配 | `email matches ^[\w.]+@\w+$` |
| `greater_than` | 大於 | `count greater_than 100` |
| `less_than` | 小於 | `score less_than 60` |
| `in` | 在列表中 | `status in [active, pending]` |
| `not_in` | 不在列表中 | `role not_in [banned, suspended]` |
| `exists` | 欄位存在 | `user.email exists` |
| `not_exists` | 欄位不存在 | `user.ban_reason not_exists` |
| `always` | 始終滿足 | — |

#### 支援的動作類型

| 動作類型 | 說明 |
|----------|------|
| `allow` | 允許操作 |
| `deny` | 拒絕操作 |
| `warn` | 發出警告 |
| `log` | 記錄日誌 |
| `modify` | 修改內容 |
| `require_approval` | 需要人工審批 |
| `rate_limit` | 速率限制 |

#### Python API 使用

```python
from guideline_engine import GuidelineEngine, Guideline, Condition, Action, Priority, ActionType

# 建立引擎
engine = GuidelineEngine()

# 從檔案載入規則
engine.load_from_yaml("rules.yaml")

# 或程式設計方式新增規則
engine.add_guideline(Guideline(
    id="no_sensitive_data",
    name="禁止輸出敏感資料",
    priority=Priority.CRITICAL,
    conditions=[
        Condition(field="response.content", operator="matches",
                  value=r"(?i)password\s*[=:]\s*\S+"),
    ],
    actions=[
        Action(type=ActionType.DENY, message="偵測到敏感資料，已攔截"),
    ],
))

# 合規檢查
result = engine.check_compliance({
    "response": {"content": "password = secret123"},
    "user": {"role": "user"},
})

print(result["status"])  # "denied"

# 衝突偵測
conflicts = engine.detect_conflicts()
print(f"發現 {conflicts.count} 個衝突")

# 生成審計報告
engine.generate_audit_report("report.json")
```

---

### 💡 設計思路與迭代規劃

#### 設計理念

GuidelineEngine 的核心設計理念是 **「規則即程式碼」（Rules as Code）**——將 Agent 的行為約束從模糊的自然語言 prompt 轉化為可版本控制、可測試、可審計的結構化規則。

#### 技術選型

- **Python 3.8+**：最大化相容性，覆蓋絕大多數生產環境
- **YAML 規則格式**：人類可讀、支援註解、易於版本管理
- **CLI 工具形態**：零部署成本，可整合到任何 CI/CD 流水線
- **純標準庫核心**：除 PyYAML 外零外部依賴，降低供應鏈風險

#### 後續迭代計劃

- [ ] **v1.1** — 增加規則版本管理和變更追蹤
- [ ] **v1.2** — 增加 Web Dashboard 視覺化介面
- [ ] **v1.3** — 增加 MCP 協議整合，支援 AI Agent 直接呼叫
- [ ] **v2.0** — 增加分散式規則引擎，支援多節點協同評估

---

### 📦 打包與部署

#### 作為 Python 套件安裝

```bash
pip install .
```

安裝後可直接使用 `guideline-engine` 命令。

#### 作為獨立腳本使用

```bash
# 無需安裝，直接執行
PYTHONPATH=src python -m guideline_engine.cli <command>
```

#### 整合到 CI/CD

```yaml
# GitHub Actions 範例
- name: Compliance Check
  run: |
    pip install pyyaml
    python -m guideline_engine.cli check \
      -r guidelines/ \
      -c '{"agent_action": "${{ github.event.action }}", "user_role": "${{ github.actor_role }}"}' \
      --format json
```

---

### 🤝 貢獻指南

歡迎社群貢獻！請遵循以下規範：

1. Fork 本倉庫
2. 建立功能分支 (`git checkout -b feat/my-feature`)
3. 提交變更 (`git commit -m 'feat: 新增新功能'`)
4. 推送到分支 (`git push origin feat/my-feature`)
5. 建立 Pull Request

**提交規範**：遵循 Angular Commit Convention
- `feat:` 新功能
- `fix:` 修復問題
- `docs:` 文件更新
- `refactor:` 程式碼重構
- `test:` 測試相關
- `chore:` 建構/工具變更

---

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

## English

### 🎉 Introduction

**GuidelineEngine** is a lightweight LLM Agent behavior compliance rule engine designed to solve the core challenge of unpredictable and uncontrollable AI Agent behavior in production environments.

Instead of relying on system prompts to "pray" that models follow instructions, GuidelineEngine provides **engine-level** structured behavioral compliance guarantees — define behavioral guidelines via YAML/JSON, automatically evaluate every Agent operation against preset rules, and auto-intercept, warn, or log upon violations.

#### 💡 Inspiration

Inspired by the GitHub Trending project [Parlant](https://github.com/emcie-co/parlant) (16K+ Stars), this project uses a fully independent, custom-built technical implementation. It focuses on delivering a lighter, more integrable CLI tool with differentiated features including **automatic rule conflict detection** and **compliance audit reporting**.

#### 🌟 Key Differentiators

- **Zero core external dependencies** — Pure Python 3.8+ implementation, only requires stdlib + PyYAML
- **Automatic rule conflict detection** — Detects contradictory, redundant, subsumption, and priority inversion issues
- **Compliance audit reports** — Auto-generates structured audit logs and compliance statistics
- **Sensitive data redaction** — Context snapshots automatically redact passwords, tokens, and other sensitive fields
- **Native multilingual support** — Rule descriptions, condition explanations, and error messages support Chinese and other languages
- **CLI tool format** — Ready-to-use command-line tool, no web server required

---

### ✨ Core Features

- 📋 **Structured Rule Definition** — Define behavioral guidelines using YAML/JSON with 11 condition operators
- 🔍 **Rule Conflict Detection** — Automatically detects 4 types of conflicts: contradiction, redundancy, subsumption, and priority inversion
- 🛡️ **Real-time Compliance Evaluation** — Real-time compliance checking for every Agent operation
- 📊 **Compliance Audit Logging** — Complete audit trail with JSON/text format export
- ⚡ **Priority Scheduling** — 4-level priority auto-sorting: Critical > High > Medium > Low
- 🔒 **Sensitive Data Protection** — Context snapshots auto-redact passwords, tokens, and other sensitive fields
- 🌐 **Multilingual Rule Descriptions** — Rule names, descriptions, and messages support multiple languages
- 🎯 **Interactive Evaluation** — Interactive compliance evaluation mode for easy debugging
- 📦 **Zero-dependency Core** — Core engine only depends on Python standard library
- 🧪 **Complete Test Coverage** — 38 unit tests + end-to-end integration tests

---

### 🚀 Quick Start

#### Requirements

- Python 3.8+
- PyYAML (`pip install pyyaml`)

#### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/GuidelineEngine.git
cd GuidelineEngine

# Install dependencies
pip install pyyaml

# Verify installation
python -m guideline_engine.cli --version
```

#### Quick Demo

```bash
# 1. Generate rule template
python -m guideline_engine.cli template -o my_rules.yaml

# 2. List rules
python -m guideline_engine.cli list -r examples/guidelines.yaml

# 3. Run compliance check
python -m guideline_engine.cli check \
  -r examples/guidelines.yaml \
  -c '{"response":{"content":"Hello!","category":"normal","length":10,"language":"user_preference"},"user":{"role":"user","tier":"free"},"action":{"type":"message","command":"","api_verified":"true"},"request":{"count_per_minute":10}}'

# 4. Detect rule conflicts
python -m guideline_engine.cli conflict -r examples/guidelines.yaml

# 5. Generate audit report
python -m guideline_engine.cli audit -r examples/guidelines.yaml -o audit_report.json
```

---

### 📖 Detailed Usage Guide

#### Rule Definition Format

```yaml
- id: my_rule_id                    # Unique rule identifier
  name: My Rule Name                 # Rule name
  description: Rule description      # Rule description
  priority: critical                 # Priority: critical/high/medium/low
  status: active                     # Status: active/inactive/deprecated
  tags:                              # Tags
    - security
    - compliance
  conditions:                        # Trigger conditions (AND relationship)
    - field: user.role               # Target field (supports nesting like user.role)
      operator: equals               # Operator
      value: admin                   # Comparison value
      description: User is admin     # Condition description
  actions:                           # Trigger actions
    - type: deny                     # Action type
      message: Operation denied      # Action message
      parameters:                    # Action parameters (optional)
        key: value
```

#### Supported Condition Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `equals` | Equals | `user.role equals admin` |
| `not_equals` | Not equals | `user.role not_equals guest` |
| `contains` | Contains (case-insensitive) | `message contains badword` |
| `not_contains` | Not contains | `message not_contains safe` |
| `matches` | Regex match | `email matches ^[\w.]+@\w+$` |
| `greater_than` | Greater than | `count greater_than 100` |
| `less_than` | Less than | `score less_than 60` |
| `in` | In list | `status in [active, pending]` |
| `not_in` | Not in list | `role not_in [banned, suspended]` |
| `exists` | Field exists | `user.email exists` |
| `not_exists` | Field not exists | `user.ban_reason not_exists` |
| `always` | Always true | — |

#### Supported Action Types

| Action Type | Description |
|-------------|-------------|
| `allow` | Allow operation |
| `deny` | Deny operation |
| `warn` | Issue warning |
| `log` | Log event |
| `modify` | Modify content |
| `require_approval` | Require manual approval |
| `rate_limit` | Rate limiting |

#### Python API Usage

```python
from guideline_engine import GuidelineEngine, Guideline, Condition, Action, Priority, ActionType

# Create engine
engine = GuidelineEngine()

# Load rules from file
engine.load_from_yaml("rules.yaml")

# Or add rules programmatically
engine.add_guideline(Guideline(
    id="no_sensitive_data",
    name="Block Sensitive Data Output",
    priority=Priority.CRITICAL,
    conditions=[
        Condition(field="response.content", operator="matches",
                  value=r"(?i)password\s*[=:]\s*\S+"),
    ],
    actions=[
        Action(type=ActionType.DENY, message="Sensitive data detected, blocked"),
    ],
))

# Compliance check
result = engine.check_compliance({
    "response": {"content": "password = secret123"},
    "user": {"role": "user"},
})

print(result["status"])  # "denied"

# Conflict detection
conflicts = engine.detect_conflicts()
print(f"Found {conflicts.count} conflicts")

# Generate audit report
engine.generate_audit_report("report.json")
```

---

### 💡 Design Philosophy & Roadmap

#### Design Philosophy

GuidelineEngine's core design philosophy is **"Rules as Code"** — transforming Agent behavioral constraints from vague natural language prompts into versionable, testable, and auditable structured rules.

#### Technology Choices

- **Python 3.8+**: Maximum compatibility, covering the vast majority of production environments
- **YAML rule format**: Human-readable, supports comments, easy version management
- **CLI tool format**: Zero deployment cost, integrable into any CI/CD pipeline
- **Pure stdlib core**: Zero external dependencies beyond PyYAML, reducing supply chain risk

#### Roadmap

- [ ] **v1.1** — Rule version management and change tracking
- [ ] **v1.2** — Web Dashboard visualization interface
- [ ] **v1.3** — MCP protocol integration for direct AI Agent invocation
- [ ] **v2.0** — Distributed rule engine with multi-node collaborative evaluation

---

### 📦 Packaging & Deployment

#### Install as Python Package

```bash
pip install .
```

After installation, use the `guideline-engine` command directly.

#### Use as Standalone Script

```bash
# No installation needed, run directly
PYTHONPATH=src python -m guideline_engine.cli <command>
```

#### CI/CD Integration

```yaml
# GitHub Actions example
- name: Compliance Check
  run: |
    pip install pyyaml
    python -m guideline_engine.cli check \
      -r guidelines/ \
      -c '{"agent_action": "${{ github.event.action }}", "user_role": "${{ github.actor_role }}"}' \
      --format json
```

---

### 🤝 Contributing

Community contributions are welcome! Please follow these guidelines:

1. Fork this repository
2. Create a feature branch (`git checkout -b feat/my-feature`)
3. Commit your changes (`git commit -m 'feat: add new feature'`)
4. Push to the branch (`git push origin feat/my-feature`)
5. Create a Pull Request

**Commit Convention**: Follow Angular Commit Convention
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `refactor:` Code refactoring
- `test:` Test related
- `chore:` Build/tooling changes

---

### 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  <sub>Built with ❤️ by <a href="https://github.com/gitstq">gitstq</a> | Inspired by <a href="https://github.com/emcie-co/parlant">Parlant</a></sub>
</p>
