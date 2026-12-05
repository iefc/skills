"""AI 改进建议交接数据生成。"""

import json
from collections import Counter
from pathlib import Path


PROMPT_TEMPLATE = """你是资深 SRE / 私有云运维专家。请基于下面的告警统计数据，生成 HTML 报告最后的'AI 改进建议'内容。

要求：
1. 只基于数据给结论，不要泛泛而谈。
2. 输出 5-8 条建议，每条包含 priority/title/reason/actions/expected。
3. priority 只能是 P0/P1/P2。
4. actions 是 3-5 条可执行动作。
5. 重点分析：高发环境、频繁事件、critical/error 占比、Top 告警规则、资源类型集中度、长期持续告警。
6. 输出 JSON 数组，不要 markdown，不要额外解释。

数据：
{payload}
"""


def build_ai_payload(analysis: dict) -> dict:
    events = analysis.get("event_details", [])
    env_counter = Counter(e.get("env", "unknown") for e in events)
    rule_counter = Counter(e.get("rule", "unknown") for e in events)
    resource_counter = Counter(e.get("resourceType", "unknown") for e in events)

    critical_samples = [e for e in events if e.get("level") == "critical"][:20]
    frequent_samples = analysis.get("frequent_events", [])[:20]
    long_running = sorted(events, key=lambda e: e.get("duration_hours", 0), reverse=True)[:20]

    return {
        "summary": {
            "total_events": analysis.get("total_events", 0),
            "total_alarms": analysis.get("total_alarms", 0),
            "env_count": analysis.get("env_count", 0),
        },
        "level_distribution": analysis.get("by_level", []),
        "top_envs": analysis.get("by_env", [])[:10],
        "resource_distribution": analysis.get("by_resource_type", [])[:15],
        "event_top10": analysis.get("event_top10", []),
        "alarm_top20": analysis.get("alarm_top20", []),
        "frequent_events": frequent_samples,
        "critical_samples": _compact_events(critical_samples),
        "long_running_events": _compact_events(long_running),
        "top_env_rule_matrix": _top_env_rule_matrix(events, env_counter),
        "top_rules_by_count": rule_counter.most_common(20),
        "top_resource_types_by_count": resource_counter.most_common(15),
    }


def build_ai_prompt(analysis: dict) -> str:
    payload = json.dumps(build_ai_payload(analysis), ensure_ascii=False, indent=2)
    return PROMPT_TEMPLATE.format(payload=payload)


def write_ai_handoff(analysis: dict, output_path: str) -> str:
    path = Path(output_path)
    prompt = build_ai_prompt(analysis)
    path.write_text(prompt, encoding="utf-8")
    return str(path)


def load_ai_recommendations(path: str) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data.get("recommendations", [])
    if isinstance(data, list):
        return data
    raise ValueError("AI recommendations must be a JSON list or object with recommendations")


def _compact_events(events: list[dict]) -> list[dict]:
    return [
        {
            "id": e.get("id"),
            "env": e.get("env"),
            "level": e.get("level"),
            "rule": e.get("rule"),
            "resource": e.get("resource"),
            "resourceType": e.get("resourceType"),
            "alarm_count": e.get("alarm_count"),
            "duration_hours": e.get("duration_hours"),
            "describe": e.get("describe"),
        }
        for e in events
    ]


def _top_env_rule_matrix(events: list[dict], env_counter: Counter) -> list[dict]:
    result = []
    for env, _ in env_counter.most_common(10):
        rules = Counter(e.get("rule", "unknown") for e in events if e.get("env") == env)
        result.append({"env": env, "top_rules": rules.most_common(5)})
    return result
