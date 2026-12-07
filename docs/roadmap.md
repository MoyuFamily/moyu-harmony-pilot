# Moyu Harmony Pilot — 迭代路线图与状态跟踪

> **文档状态** — 活文档（当前已发布版本 **`0.2.2`**，M0–M4 里程碑及 P0 核心能力已落地，详见 [CHANGELOG.md](../CHANGELOG.md)）<br>
> **目标平台**：HarmonyOS NEXT（HarmonyOS 5 / 6+，API 12+）物理设备<br>
> **演进原则**：长期优先降低外部插件开发与维护成本，提升开发侧和运行侧 Agent 友好度，并以此作为后续变更的决策与验收依据。所有迭代同时遵守 [requirements.md](requirements.md) 与 [AGENTS.md](../AGENTS.md) 确立的官方工具链、核心零重依赖、单向分层 DAG、Fail-Closed、幂等及公开仓库边界，不引入 Android/ADB、私有业务脚本或远程任意 Shell 透传。

---

## 状态图例

- **`✅ 已完成`**：能力已合入主干并具备离线契约测试（真机覆盖范围另见 [兼容矩阵](compatibility.md) 与 [CHANGELOG.md](../CHANGELOG.md)）。
- **`🔄 进行中`**：核心能力或部分子项已落地，仍有待补全子项或多版本真机验收未闭环。
- **`⏳ 待开始`**：已规划但尚未进入实现。

---

## 1. 迭代总览

| 状态 | 优先级 | 主题 | 交付 / 目标版本 | 涉及模块 |
| :--- | :--- | :--- | :--- | :--- |
| ✅ 已完成 | **基线** | M0–M3 仓内核心驱动、插件框架、CLI、Pull Bridge 与 MCP 基线 | `0.1.0` | 全核心模块 |
| ✅ 已闭环 | **仓外协同** | M4 外部 Broker 与独立业务插件端到端接入（维护在本仓之外） | `0.1.0`+ | 本仓之外 |
| ✅ 已完成 | **P0** | 账本运维与 `unknown` 只读对账/核销/释放 | `0.2.0rc1` | `actions`, `bridge`, `cli` |
| ✅ 已完成 | **P0** | 插件开发体验（DX）、`prepare()` 阶段与 `ctx.call()` 组合契约 | `0.2.0rc1`–`0.2.1` | `actions`, `cli`, `testing`, `examples` |
| ✅ 已完成 | **P0** | Agent 视觉、OCR、本地录屏、私有短信读取与文件导出 | `0.2.0rc1`–`0.2.1` | `actions`, `device`, `cli`, `mcp`, `vision` |
| 🔄 进行中 | **P0** | 工程化发布、类型检查与多版本/多形态真机验收矩阵 | `0.2.0rc1`–`0.2.1`（代码已完成，部分真机待验） | `device`, `ui`, CI/发版 |
| 🔄 进行中 | **P1** | 单宿主机多设备并发与 Bridge 运维增强 | `0.2.0rc1`（部分） / 后续版本 | `bridge`, `actions`, `hdc` |
| ✅ 已完成 | **P1** | 底层驱动（`hdc` / `ui` / `device`）健壮性与无线 `hdc` 辅助 | `0.2.0rc1`（部分） / 后续版本（API 24 / 26 真机验收） | `hdc`, `ui`, `device` |
| ⏳ 待开始 | **长期** | 核心驱动组件（`hdc` / `ui` / `device` / `vision`）独立拆包评估 | 待定 | `hdc`, `ui`, `device`, `vision` |

---

## 2. 已落地基线与 P0 交付清单

### 2.1 账本运维与 `unknown` 幂等防重保护

- [x] (`0.2.0rc1`) 账本运维命令：`ledger list` / `inspect` 查询、`reconcile` 设备锁下只读对账、`resolve` 人工结案、`prune` 按天数安全裁剪（保留 `submitting` / `unknown`），以及 `ledger release` 带审计备注释放不确定预留以原键重试（用法见 [app-management.md](app-management.md)）。
- [x] (`0.2.0rc1`) `receipts prune`：按确认时间裁剪已关闭成功回执载荷，保留永久任务防重记录及运行中/待发送/不确定回执。
- [x] (`0.2.0rc1`) 旧库事务迁移、并发裁剪以及防误裁剪离线测试覆盖。

### 2.2 插件 DX、契约生态与组合调用

- [x] (`0.2.0rc1`) `plugins init`：从随包模板生成独立社区插件工程，同步包名、动作 ID、测试与 CI，离线分发测试覆盖安装态生成与契约验证（流程见 [plugin-template](../examples/plugin-template/README.md)）。
- [x] (`0.2.0rc1`) `plugins validate`：离线参数与幂等键预检，脱敏报错不回显未知字段与未预期异常正文。
- [x] (`0.2.0rc1`) 公共测试工具 `moyu_harmony_pilot.testing`：Fake 传输（含按控件 ID 与包名校验的预期点击序列）、假设备构建器、离线 I/O 护栏、内存 `MockBroker` 与 `fixture capture` 脱敏候选采集。
- [x] (`0.2.0rc1`) 插件生命周期与契约增强：分离 `Inspection` 阶段与最终成功指标、`IdempotentAction.prepare()` 提交前准备、`ctx.interact()` 阶段绑定受控交互、`min_pilot_version` 注册校验（迁移见 [actions.md](actions.md)）。
- [x] (`0.2.1`) 内部/外部插件统一契约与组合调用：`ctx.call()` 共享设备锁与预算、子动作前置递归预留防重、`ActionOutcome.data` 直接结果交付，以及内部动作统一注册。
- [ ] 选择器查询与同次采样紧凑引用的唯一目标解析衔接（零匹配、多匹配、包名继承、剪枝、敏感屏与引用新鲜度回归收口）。
- [ ] 显式启用的离线阶段诊断输出（清晰区分契约校验错误、插件编程错误与预期超时）。

### 2.3 Agent 友好交互、视觉与本地工具能力

- [x] (`0.2.0rc1`) 应用管理与交互原语：`bm dump` 应用查询、`app.install` / `app.uninstall`（支持 HAP / `.app` / HSP 与摘要校验）、引用式输入与等待/滚动原语、自包含 HTML 检查页与执行报告。
- [x] (`0.2.0rc1`) 视觉与安全门控：本地 OCR CLI 与 MCP `--enable-ocr`、`--inline-images` / `--max-image-bytes`、`PopupWatcher`（精确文案/正则/节点 ID）及敏感屏（密码/生物识别/高危权限）规则完善（用法见 [mcp.md](mcp.md)）。
- [x] (`0.2.0rc2`) 私有短信读取：`sms.open` 与 `sms.read`（含等待新消息基线与 MCP `--enable-sms` 受控开启，详见 [sms.md](sms.md)）。
- [x] (`0.2.0`) 本地 MP4 录屏：独立异步会话 `harmony-pilot record start/status/stop/capture`、`run --record/--record-on-failure` 跟随录制，以及 MCP `--enable-recording`。
- [x] (`0.2.1`) 本地文件与相册媒体导出：`files.query` / `files.export`（支持普通路径与媒体 URI、`0600` 权限、SHA-256 校验与受管临时文件清理）。

### 2.4 工程化发布、类型检查与多版本真机验收

- [x] (`0.2.0rc1`) 添加 `py.typed` 与全源码 `mypy --strict`，分发测试在独立环境离线安装 wheel 并校验下游类型契约。
- [x] (`0.2.0rc1`) Pull Bridge 协议冻结为 [v1.0](bridge-protocol.md)；建立 macOS / Linux × Python 3.11 / 3.12 CI 及 `v*` Tag 自动构建校验发布工作流（见 [release-checklist.md](release-checklist.md)）。
- [x] (`0.2.0`) 核心离线测试套件治理：强制校验核心套件 300 项规模上限与代表性参数化上限。
- [x] (`0.2.0rc1`) 5.x / 6.x 手机、平板、折叠屏四份合成（`SYNTHETIC`）兼容样本与多显示器/列序解析离线覆盖。
- [x] (`0.2.0rc1`–`0.2.0`) 已完成真机阶段验收：6.1（API 23 / 24）及 7.0（API 26）双设备只读入口与 Bridge 双子进程并发、6.1 受控亮灭屏幂等与只读对账、6.1 短信列表/正文只读验收、6.1 只读 MP4 录屏并发验收（详细记录见 [compatibility.md](compatibility.md)）。
- [ ] 待完成真机验收项：HarmonyOS 5.x、平板、折叠屏切换、多显示器编号、应用部署副作用、中文/特殊字符输入、真实新短信到达、文件/相册导出、`ctx.call` 组合流程及录屏 `stop` 恢复流程的真机实测与脱敏样本补充。

---

## 3. P1 核心增强：Bridge 生产可用性与驱动健壮性

### 3.1 单宿主机多设备并发调度与 Bridge 运维增强

- [x] (`0.2.0rc1`) **单宿主机多设备并发执行**：Bridge 支持 `max_jobs`（默认 `1`，范围 `1–32`）为不同设备启动子进程并发执行，单子进程使用主线程 `SIGALRM` 预算，同一物理设备由设备锁互斥，离线模拟多设备并发测试已覆盖。
- [ ] **心跳元信息缓存**：当前 `BridgeWorker` 心跳载荷中 `osVersion` 仍固定为 `None`；规划按设备在线会话缓存 `osVersion` / `api_version` 等低频属性并在心跳中补全，不增加额外轮询开销。
- [ ] **网络与凭据运维增强**：当前 `HttpBridgeClient` 每次请求新建 opener 且仅使用系统默认 SSL 上下文；规划复用 HTTPS 连接、在私密配置中支持 `ca_bundle`（内网自签 CA）与客户端证书（mTLS），并支持 `SIGHUP` 或鉴权失败前重读 `token_file` 以配合零停机密钥轮换。
- [ ] **设备端残留临时文件清扫**：当前仅在单次请求正常结束/清理路径回收受管文件；规划显式启用的清扫入口，严格限定 `/data/local/tmp/moyu_pilot_*` 受管前缀，用于清理异常断连或强杀残留（默认仍只做只读检查）。
- **验收标准**：断网重连、Token 轮换、自签 TLS/mTLS 与异常退出后的回执不丢失、不重复提交；残留清理严守受管前缀边界。

### 3.2 底层驱动（`hdc` / `ui` / `device`）健壮性补全

- [x] (`0.2.0rc1`) **等待预算透传与基础查询**：`UiDriver.wait_for` / `wait_gone` 已透传剩余抓取预算及窗口/屏幕过滤参数；`bm dump` 查询与基础 Unicode/引用式输入已实现并通过离线单测。
- [x] **扩展 `device` 应用控制**：`HarmonyDevice.start_app` 支持受限 Want URI 与字符串、非负整数、布尔参数，并保留既有调用方式；API 24 已完成一次自有测试应用 URI 启动及人工确认，参数约束与验证边界见 [app-management.md](app-management.md)。
- [x] **无线 `hdc` 连接管理辅助**：本地 Python `WirelessHdcManager` 以显式 IPv4/端口白名单提供连接、只读健康检查与按需单次恢复，不自动重放设备操作；API 24 已完成同端点无线断线恢复真机验收，使用方式见 [device-setup.md](device-setup.md)。
- [x] **设备端中文/特殊字符输入多版本验证**：API 24 与 26 的授权输入经人工确认，中文、空格、引号和表情的代表样本显示与预期一致；[兼容性记录](compatibility.md#文本输入与传输耗时的真机补验)保留自动精确回读未确认及其他设备版本待复测的限制。
- [x] **传输层性能评估**：已记录 [API 24 的 USB、无线和受控输入耗时](compatibility.md#2026-11-30-无线传输与布局性能评估)，现阶段保持官方 CLI 与现有 `HdcTransport`；结论仅适用于本次样本，其他版本和工作负载仍需复测。
- **验收标准**：全部新增参数具备严格输入校验，严禁未转义 shell 拼接；核心层保持零第三方依赖与 DAG 单向依赖约束。

---

## 4. 长期规划：核心驱动组件独立拆分

驱动组件与上层执行、接入层已沿单向依赖 DAG 划分（见 [requirements.md](requirements.md)）：

```text
驱动组件候选边界    hdc → ui → device (+ 可选 vision)
上层执行与接入边界  actions → bridge / cli / mcp
```

- [ ] 待 HarmonyOS NEXT 多版本真机实践验证底层接口（`HdcClient`、`UiDriver`、`CompactSnapshot`、`HarmonyDevice`、`OcrEngine`）趋于稳定后，评估将底层纯驱动包独立拆分发布，供仅需 HarmonyOS NEXT Python 自动化驱动、无需 Bridge/MCP 的开发者引入；`moyu-harmony-pilot` 保持对驱动包的组合封装与向后兼容。

---

## 5. 仓外协同与生态演进（M4 已闭环，维护在本仓之外）

M4 已在仓外完成外部兼容 Broker 与独立业务插件的端到端接入闭环（未修改 `moyu-harmony-pilot` 核心代码）。按项目边界约定，以下内容继续**保持在本仓库之外**，通过稳定的 `ActionPlugin API v1` 与 `Pull Bridge Protocol v1` 与本仓解耦协同：

- [x] (`0.1.0` 起持续维护) **外部 Broker / 控制面**：维护协议 v1 四个 Bridge 端点与 Dispatcher API，对接定时编排、任务队列、Token 轮换/吊销、设备在线监控以及 `human_required` / `unknown` 人工接管闭环。
- [x] (`0.1.0` 起持续维护) **业务侧外部插件仓库**：基于 [examples/plugin-template](../examples/plugin-template/README.md) 持续迭代独立业务插件，并通过 [docs/plugin-catalog.md](plugin-catalog.md) 记录已验证的 Pilot 兼容版本与契约测试结果。
