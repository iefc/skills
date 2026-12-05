---
name: alarm-tracking
description: >-
  从本地 Prometheus 拉取告警并生成分析报告。用于查看当前与近期告警、告警追踪、周环比、告警 HTML 报告。
  数据源是 Prometheus（默认 http://127.0.0.1:9090），不是云管平台。
triggers:
  - /alarm-tracking
  - 告警追踪
  - prometheus 告警
  - prometheus alert
agent_created: true
---

# 告警追踪 Skill（Prometheus，单体模式）

## 用途

从本地 Prometheus 拉取告警时序，复用 alarm-analysis 的分析、修复建议、AI 交接和 HTML 报告。只换了采集器：不登录云管、不取 token。

**只有一种执行方式：单体模式。** 一条命令完成查询 → 映射事件 → 统计 → 报告。

不要用本 skill 查云管平台告警，那是 alarm-analysis 的职责。

## 一、快速开始

> 本 skill 在多端各有一份同源副本（豆包 / WorkBuddy / 千问 / Claude），由
> `<任意副本>/sync_to_clients.sh` 统一分发。下文 `<SKILL_DIR>` 指当前 skill 目录。

### 安装（首次）

```bash
bash <SKILL_DIR>/setup.sh
```

依赖：Python 3.10+（PATH 上的 `python3`；若使用 Miniconda，可为 `$HOME/miniconda3/bin/python3`），仅标准库（urllib）。不需要 requests、playwright、chromium、Keychain。

### 最简调用

```bash
python3 <SKILL_DIR>/alarm_main.py --days 7
```

默认连 `http://127.0.0.1:9090`，只统计 firing，窗口为最近 7 天（与保留期一致）。

### 常用示例

```bash
# 含 pending，按 30 分钟采样
... alarm_main.py --days 7 --include-pending --step 30m

# 指定日期与输出路径
... alarm_main.py --start-date 2026-11-28 --end-date 2026-12-05 \
    --output ./告警周报.html --no-open

# 周环比（仍受 1 周保留期限制，缺数据不报错）
... alarm_main.py --days 7 --compare-weeks

# 离线复算
... alarm_main.py --cache ./alarm_events_20261205.json
```

### 参数说明

| 参数 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `--prom-url` | 否 | `http://127.0.0.1:9090` | Prometheus 根地址，无鉴权 |
| `--days` | 否 | 7 | 查询最近 N 天；超过保留期返回空，不报错 |
| `--start-date` / `--end-date` | 否 | — | YYYY-MM-DD，覆盖 --days |
| `--step` | 否 | `1h` | query_range 步长；决定“告警次数”的采样粒度 |
| `--include-pending` | 否 | 关 | 同时保留 pending；默认只要 firing |
| `--cache` | 否 | — | 事件 JSON；存在则跳过查询，否则作为落盘路径 |
| `--compare-weeks` | 否 | — | 本周 vs 上周环比（按 alarmStartTime 过滤） |
| `--ai-handoff` | 否 | — | 输出 AI 分析提示词文件 |
| `--ai-recommendations` | 否 | — | 读取 AI 改进建议 JSON 渲染进报告 |
| `--output` | 否 | alarm_report_{date}.html | 输出 HTML 路径 |
| `--page-size` | 否 | 20 | 事件详情表每页条数 |
| `--no-open` | 否 | — | 不自动打开浏览器 |

## 二、数据来源差异（决策前必读）

本 Prometheus（2.32.1）监控**一个集群**，保留期 **1 周**（`storageRetention=1w`）。报告字段与云管平台同名，含义不同：

| 报告里看到的 | 实际含义 |
|---|---|
| 告警次数（aggregateRecordCount） | 按 `--step` 采到的观测点数。默认 1h，计的是告警被观测到的小时数，**不是**云管的原始聚合次数 |
| 通知次数 / 处理次数 | 恒为 0。Prometheus 没有这两项 |
| 按环境 | 全部事件归入单一环境 `prometheus`（可被 `cluster` / `env` 标签覆盖）。不要凭空编多环境 |
| 级别 | 直接用规则标签 severity：critical / error / warning |
| 统计范围 | 默认只有 firing。pending 要加 `--include-pending`；同一条件的 pending 与 firing 合并为一条事件，firing 优先 |
| 时间窗口 | 超过保留期的区间查询返回空，不报错。环比的“上周”可能因空缺 |

一条 ALERTS 序列（去掉 `__name__` 与 `alertstate` 后的标签集）对应一条事件。描述由规则注释渲染而来：模板不原文贴入，落成标签引用，并附当前值。匹配不到规则时退回到告警名 + namespace + 资源名。

## 三、AI 改进建议

与 alarm-analysis 相同：脚本只做统计与渲染，建议由上层 Agent 生成。

1. `--ai-handoff handoff.txt` 生成分析提示词；
2. Agent 输出 JSON 数组（priority[P0/P1/P2]/title/reason/actions/expected）；
3. `--ai-recommendations rec.json` 渲染进报告。

不传 `--ai-recommendations` 时报告仍完整，该板块显示占位说明。

## 四、报告结构

1. 封面 — 时间范围、环境数、事件总数、告警总数
2. 周报对比 — 本周 vs 上周环比
3. 概览 — 级别、环境、资源类型、TOP10/TOP20
4. 环境详情 — 单一环境卡片
5. 事件详情表 — 分页、可筛选
6. 频繁事件 — 观测点数 > 10
7. 修复建议汇总 — 按告警规则分组
8. AI 改进建议 — 按优先级

## 五、安全红线

- **只读**：只调用 Prometheus 查询接口（`/api/v1/query_range?query=ALERTS`、`/api/v1/rules`）
- **不改配置**：不改 Prometheus 配置、不写告警规则、不对集群做任何变更
- **无凭据**：不使用 Keychain、token、playwright

## 六、Skill 目录与多端同步

```
<SKILL_DIR>/
├── SKILL.md                       # 本文件
├── .gitignore                     # 忽略运行时缓存、报告与字节码
├── setup.sh                       # 一键安装（Python 版本 + 模块导入检查，仅标准库）
├── sync_to_clients.sh             # 多端同步
├── alarm_main.py                  # 主入口 CLI
├── alarm_fetcher.py               # Prometheus 采集与事件映射
├── alarm_analyzer.py              # 从 alarm-analysis 原样复用
├── alarm_fix_suggestions.py       # 从 alarm-analysis 原样复用
├── alarm_report.py                # 从 alarm-analysis 原样复用
└── alarm_ai_handoff.py            # 从 alarm-analysis 原样复用
```

没有 `alarm_token_fetcher.py`，也没有 Kanban 归档。

### 多端副本位置

源目录固定为 `~/.claude/skills/alarm-tracking`。

| 端 | 路径 |
|---|---|
| Claude | `~/.claude/skills/alarm-tracking` |
| WorkBuddy | `~/.workbuddy/skills/alarm-tracking` |
| 豆包（默认配置） | `~/Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace/.user_skills/alarm-tracking` |
| 豆包（magpie 配置） | `~/Library/Application Support/magpie-doubao-work/profile/Default/.doubao/agent_mode/workspace/.user_skills/alarm-tracking` |
| 千问 | `~/.qwenworkcn/skills/alarm-tracking` |

改动只在源目录上做，然后同步：

```bash
bash ~/.claude/skills/alarm-tracking/sync_to_clients.sh          # 分发
bash ~/.claude/skills/alarm-tracking/sync_to_clients.sh --check  # 只检查差异，不写
```

目标目录不存在则跳过。覆盖前快照旧 `SKILL.md` / `alarm_main.py`。
