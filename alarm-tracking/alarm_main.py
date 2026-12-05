"""告警事件追踪 — 主入口（单体模式，全流程一条命令）

拉取 Prometheus 告警 → 统计 → HTML 报告，全部在本进程内完成。
数据源是本地 Prometheus（默认 http://127.0.0.1:9090），无鉴权、无 token。
保留期 1 周，默认查询最近 7 天；超出保留期返回空结果，不报错。
"""

import argparse
import os
import sys
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path

# 支持从任意工作目录执行：把 skill 目录加入模块搜索路径
_SKILL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_SKILL_DIR))

DEFAULT_PROM_URL = "http://127.0.0.1:9090"


def _week_ranges():
    """返回 (本周start, 本周end, 上周start, 上周end) 的日期字符串。"""
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    this_monday = today - timedelta(days=today.weekday())
    this_monday_str = this_monday.strftime("%Y-%m-%d")
    last_monday = this_monday - timedelta(days=7)
    last_sunday = this_monday - timedelta(days=1)
    return this_monday_str, today_str, last_monday.strftime("%Y-%m-%d"), last_sunday.strftime("%Y-%m-%d")


def _filter_events_by_date(events, start_date, end_date):
    """按日期范围过滤事件（基于 alarmStartTime 毫秒时间戳）。"""
    start_ms = int(datetime.strptime(start_date, "%Y-%m-%d").timestamp() * 1000)
    end_ms = int((datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)).timestamp() * 1000)
    return [e for e in events if start_ms <= e.get("alarmStartTime", 0) < end_ms]


def _compute_compare(this_result, last_result, this_range, last_range):
    """计算两周对比数据结构。"""
    def _delta(t, la):
        d = t - la
        pct = round(d / la * 100, 1) if la else (100.0 if t else 0.0)
        return {"this": t, "last": la, "delta": d, "pct": pct}

    def _level_events(result, level):
        return next((l["events"] for l in result["by_level"] if l["name"] == level), 0)

    summary = {
        "events": _delta(this_result["total_events"], last_result["total_events"]),
        "alarms": _delta(this_result["total_alarms"], last_result["total_alarms"]),
        "critical": _delta(_level_events(this_result, "critical"), _level_events(last_result, "critical")),
        "error": _delta(_level_events(this_result, "error"), _level_events(last_result, "error")),
        "warning": _delta(_level_events(this_result, "warning"), _level_events(last_result, "warning")),
        "frequent": _delta(len(this_result.get("frequent_events", [])), len(last_result.get("frequent_events", []))),
        "env_count": _delta(this_result["env_count"], last_result["env_count"]),
    }

    level_compare = []
    for level in ["critical", "error", "warning"]:
        level_compare.append({"name": level, **_delta(_level_events(this_result, level), _level_events(last_result, level))})

    this_env_map = {e["name"]: e for e in this_result["by_env"]}
    last_env_map = {e["name"]: e for e in last_result["by_env"]}
    all_envs = sorted(set(list(this_env_map) + list(last_env_map)),
                      key=lambda n: this_env_map.get(n, {}).get("events", 0), reverse=True)
    env_compare = []
    for name in all_envs[:8]:
        te = this_env_map.get(name, {}).get("events", 0)
        le = last_env_map.get(name, {}).get("events", 0)
        env_compare.append({"name": name, "this_events": te, "last_events": le, **_delta(te, le)})

    this_rule_map = {r["name"]: r["count"] for r in this_result["event_top10"]}
    last_rule_map = {r["name"]: r["count"] for r in last_result.get("event_top10", [])}
    rule_compare = []
    for name in sorted(this_rule_map, key=this_rule_map.get, reverse=True)[:10]:
        t = this_rule_map.get(name, 0)
        la = last_rule_map.get(name, 0)
        rule_compare.append({"name": name, **_delta(t, la)})

    return {
        "this_week": {"start": this_range[0], "end": this_range[1]},
        "last_week": {"start": last_range[0], "end": last_range[1]},
        "this": this_result,
        "last": last_result,
        "summary": summary,
        "level_compare": level_compare,
        "env_compare": env_compare,
        "rule_compare": rule_compare,
    }


def _resolve_window(args):
    """--start-date / --end-date 覆盖 --days；缺省时按 --days 回溯到今天。"""
    if not args.start_date and args.days:
        args.start_date = (datetime.now() - timedelta(days=args.days)).strftime("%Y-%m-%d")
    if not args.end_date:
        args.end_date = datetime.now().strftime("%Y-%m-%d")


def _fetch(args, start_date, end_date):
    """按窗口拉取 Prometheus 告警事件。无鉴权。"""
    from alarm_fetcher import fetch_all_events
    return fetch_all_events(
        prom_url=args.prom_url,
        start_date=start_date,
        end_date=end_date,
        step=args.step,
        include_pending=args.include_pending,
    )


def main():
    parser = argparse.ArgumentParser(description="告警事件追踪（Prometheus）")
    parser.add_argument("--prom-url", default=DEFAULT_PROM_URL,
                        help=f"Prometheus 地址，默认 {DEFAULT_PROM_URL}（无鉴权）")
    parser.add_argument("--page-size", type=int, default=20, help="分页每页条数，默认20")
    parser.add_argument("--days", type=int, default=7,
                        help="查询最近N天，默认7（Prometheus 保留期 1 周，超出返回空）")
    parser.add_argument("--start-date", help="开始日期 YYYY-MM-DD，覆盖 --days")
    parser.add_argument("--end-date", help="结束日期 YYYY-MM-DD，默认今天")
    parser.add_argument("--step", default="1h",
                        help="query_range 步长，默认 1h；控制观测粒度，"
                             "aggregateRecordCount 计的是该步长下的观测次数而非原始评估次数")
    parser.add_argument("--include-pending", action="store_true",
                        help="同时保留 pending 序列；默认只取 firing")
    parser.add_argument("--output", help="输出 HTML 路径，默认 alarm_report_{date}.html")
    parser.add_argument("--cache", help="缓存 JSON 路径，存在则跳过 API 直接分析")
    parser.add_argument("--compare-weeks", action="store_true", help="对比本周与上周数据并生成环比分析")
    parser.add_argument("--ai-handoff", help="输出 AI 分析提示词文件，由 Claude skill 使用")
    parser.add_argument("--ai-recommendations", help="读取 Claude 生成的改进建议 JSON 并渲染到 HTML")
    parser.add_argument("--no-open", action="store_true", help="不自动打开浏览器")
    args = parser.parse_args()

    from alarm_fetcher import load_events, save_events
    from alarm_analyzer import analyze
    from alarm_ai_handoff import load_ai_recommendations, write_ai_handoff
    from alarm_report import generate_report

    prom = None  # 事件缓存模式不连 Prometheus；环比补拉时再按需请求
    if args.cache and os.path.exists(args.cache):
        print(f"Loading cached events from {args.cache}")
        events = load_events(args.cache)
    else:
        _resolve_window(args)
        print(f"Fetching events from Prometheus {args.prom_url} "
              f"(最近 {args.days} 天: {args.start_date} ~ {args.end_date}, step={args.step})...")
        events = _fetch(args, args.start_date, args.end_date)
        prom = args.prom_url
        cache_path = args.cache or f"alarm_events_{datetime.now().strftime('%Y%m%d')}.json"
        save_events(events, cache_path)
        print(f"Events cached to {cache_path}")

    print(f"Analyzing {len(events)} events...")
    result = analyze(events)

    compare = None
    if args.compare_weeks:
        this_start, this_end, last_start, last_end = _week_ranges()
        this_range = (this_start, this_end)
        last_range = (last_start, last_end)
        print(f"Compare weeks: this={this_start}~{this_end}, last={last_start}~{last_end}")

        this_events = _filter_events_by_date(events, this_start, this_end)
        last_events = _filter_events_by_date(events, last_start, last_end)

        if (not this_events or not last_events) and prom is None:
            prom = args.prom_url
        if not this_events and prom:
            print("No cached events for this week, fetching from Prometheus...")
            this_events = _fetch(args, this_start, this_end)
        if not last_events and prom:
            print("No cached events for last week, fetching from Prometheus...")
            last_events = _fetch(args, last_start, last_end)

        print(f"This week: {len(this_events)} events, Last week: {len(last_events)} events")
        compare = _compute_compare(analyze(this_events), analyze(last_events), this_range, last_range)

    if args.ai_handoff:
        handoff_path = write_ai_handoff(result, args.ai_handoff)
        print(f"AI handoff written to {handoff_path}")

    if args.ai_recommendations:
        result["ai_recommendations"] = load_ai_recommendations(args.ai_recommendations)
        print(f"Loaded AI recommendations from {args.ai_recommendations}")

    output_path = args.output or f"alarm_report_{datetime.now().strftime('%Y%m%d')}.html"
    time_range = ""
    if args.start_date and args.end_date:
        time_range = f"{args.start_date} ~ {args.end_date}"
    generate_report(result, output_path, time_range, page_size=args.page_size, compare=compare)

    if not args.no_open:
        abs_path = os.path.abspath(output_path)
        webbrowser.open(f"file://{abs_path}")
        print(f"Opened in browser: {abs_path}")


if __name__ == "__main__":
    main()
