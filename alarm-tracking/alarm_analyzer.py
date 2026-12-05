"""告警数据分析模块"""

from collections import Counter, defaultdict
from datetime import datetime
from typing import Optional

from alarm_fix_suggestions import get_suggestion

FREQUENT_THRESHOLD = 10


def analyze(events: list[dict]) -> dict:
    """全量分析，返回概览+详情"""
    total_events = len(events)
    total_alarms = sum(e.get("aggregateRecordCount", 0) for e in events)

    by_env = _by_env(events)
    by_level = _by_level(events)
    by_resource_type = _by_resource_type(events)
    event_top10 = _event_top(events, 10)
    alarm_top20 = _alarm_top(events, 20)
    env_details = _env_details(events)
    event_details = _event_details(events)
    frequent_events = _frequent_events(events)
    fix_summary = _fix_summary(events)

    return {
        "total_events": total_events,
        "total_alarms": total_alarms,
        "env_count": len(by_env),
        "by_env": by_env,
        "by_level": by_level,
        "by_resource_type": by_resource_type,
        "event_top10": event_top10,
        "alarm_top20": alarm_top20,
        "env_details": env_details,
        "event_details": event_details,
        "frequent_events": frequent_events,
        "fix_summary": fix_summary,
    }


def _by_env(events: list[dict]) -> list[dict]:
    env_map = defaultdict(lambda: {"events": 0, "alarms": 0})
    for e in events:
        env = e.get("envName", e.get("envCode", "unknown"))
        env_map[env]["events"] += 1
        env_map[env]["alarms"] += e.get("aggregateRecordCount", 0)
    total = len(events)
    result = []
    for name, counts in sorted(env_map.items(), key=lambda x: -x[1]["events"]):
        result.append({
            "name": name,
            "events": counts["events"],
            "alarms": counts["alarms"],
            "event_pct": round(counts["events"] / total * 100, 1) if total else 0,
        })
    return result


def _by_level(events: list[dict]) -> list[dict]:
    counter = Counter()
    alarm_counter = Counter()
    for e in events:
        level = e.get("alarmLevel", "unknown")
        counter[level] += 1
        alarm_counter[level] += e.get("aggregateRecordCount", 0)
    total = len(events)
    result = []
    for level in ["critical", "error", "warning", "info"]:
        if level in counter:
            result.append({
                "name": level,
                "events": counter[level],
                "alarms": alarm_counter[level],
                "pct": round(counter[level] / total * 100, 1) if total else 0,
            })
    for level, count in counter.items():
        if level not in ["critical", "error", "warning", "info"]:
            result.append({
                "name": level,
                "events": count,
                "alarms": alarm_counter[level],
                "pct": round(count / total * 100, 1) if total else 0,
            })
    return result


def _by_resource_type(events: list[dict]) -> list[dict]:
    counter = Counter()
    for e in events:
        counter[e.get("resourceType", "unknown")] += 1
    total = len(events)
    return [
        {"name": rt, "count": c, "pct": round(c / total * 100, 1) if total else 0}
        for rt, c in counter.most_common()
    ]


def _event_top(events: list[dict], n: int) -> list[dict]:
    counter = Counter()
    for e in events:
        counter[e.get("alarmRuleName", "unknown")] += 1
    return [{"name": name, "count": c} for name, c in counter.most_common(n)]


def _alarm_top(events: list[dict], n: int) -> list[dict]:
    counter = Counter()
    for e in events:
        counter[e.get("alarmRuleName", "unknown")] += e.get("aggregateRecordCount", 0)
    return [{"name": name, "count": c} for name, c in counter.most_common(n)]


def _env_details(events: list[dict]) -> list[dict]:
    env_map = defaultdict(list)
    for e in events:
        env = e.get("envName", e.get("envCode", "unknown"))
        env_map[env].append(e)

    result = []
    for env, evts in sorted(env_map.items(), key=lambda x: -len(x[1])):
        level_dist = Counter()
        rule_counter = Counter()
        alarm_count = 0
        for e in evts:
            level_dist[e.get("alarmLevel", "unknown")] += 1
            rule_counter[e.get("alarmRuleName", "unknown")] += 1
            alarm_count += e.get("aggregateRecordCount", 0)
        result.append({
            "env": env,
            "events": len(evts),
            "alarms": alarm_count,
            "level_dist": dict(level_dist),
            "top_rules": [{"name": n, "count": c} for n, c in rule_counter.most_common(5)],
        })
    return result


def _event_details(events: list[dict]) -> list[dict]:
    result = []
    for e in events:
        start = e.get("alarmStartTime", 0)
        last = e.get("lastTriggerTime", 0)
        duration_hours = round((last - start) / 3600000, 1) if start and last else 0
        is_frequent = e.get("aggregateRecordCount", 0) > FREQUENT_THRESHOLD
        suggestion = get_suggestion(e.get("alarmRuleName", ""))

        result.append({
            "id": e.get("id"),
            "env": e.get("envName", e.get("envCode", "")),
            "envCode": e.get("envCode", ""),
            "level": e.get("alarmLevel", ""),
            "rule": e.get("alarmRuleName", ""),
            "resource": e.get("resourceName", ""),
            "resourceType": e.get("resourceType", ""),
            "describe": e.get("describe", ""),
            "namespace": e.get("namespace", ""),
            "ip": e.get("ip", ""),
            "alarm_count": e.get("aggregateRecordCount", 0),
            "notice_count": e.get("noticeRecordCount", 0),
            "handle_count": e.get("handleRecordCount", 0),
            "duration_hours": duration_hours,
            "is_frequent": is_frequent,
            "create_time": _fmt_time(e.get("createTime")),
            "last_trigger": _fmt_time(e.get("lastTriggerTime")),
            "suggestion": suggestion,
        })
    return result


def _frequent_events(events: list[dict]) -> list[dict]:
    frequent = [e for e in events if e.get("aggregateRecordCount", 0) > FREQUENT_THRESHOLD]
    frequent.sort(key=lambda x: -x.get("aggregateRecordCount", 0))
    return [
        {
            "id": e.get("id"),
            "env": e.get("envName", e.get("envCode", "")),
            "level": e.get("alarmLevel", ""),
            "rule": e.get("alarmRuleName", ""),
            "resource": e.get("resourceName", ""),
            "alarm_count": e.get("aggregateRecordCount", 0),
            "describe": e.get("describe", ""),
        }
        for e in frequent
    ]


def _fix_summary(events: list[dict]) -> list[dict]:
    rule_map = defaultdict(list)
    for e in events:
        rule_map[e.get("alarmRuleName", "unknown")].append(e)

    result = []
    for rule, evts in sorted(rule_map.items(), key=lambda x: -len(x[1])):
        suggestion = get_suggestion(rule)
        result.append({
            "rule": rule,
            "event_count": len(evts),
            "alarm_count": sum(e.get("aggregateRecordCount", 0) for e in evts),
            "suggestion": suggestion,
        })
    return result


def _fmt_time(ms: Optional[int]) -> str:
    if not ms:
        return ""
    return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S")
