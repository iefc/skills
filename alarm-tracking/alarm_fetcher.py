"""从 Prometheus HTTP API 拉取告警并归一化为 alarm-analysis 事件 schema。

每一条 ALERTS 序列对应一条事件。aggregateRecordCount 是查询步长内的观测次数
（默认每小时一个采样点），不是云平台的原始聚合次数：本地 Prometheus 保留仅 1 周，
超出窗口的查询会被截断而不报错。
"""

import hashlib
import json
import re
from datetime import datetime, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

DEFAULT_PROM_URL = "http://127.0.0.1:9090"
DEFAULT_STEP = "1h"
RETENTION_DAYS = 7

_RESOURCE_KEYS = ("pod", "workload", "node", "instance", "device", "mountpoint", "service", "app")
_IP_KEYS = ("host_ip", "instance", "pod_ip", "node")
_TPL = re.compile(r"\{\{\s*(.*?)\s*\}\}", re.DOTALL)
_LABEL_REF = re.compile(r"\$(?:labels|value)\.([A-Za-z_][A-Za-z0-9_]*)")


def _get_json(url: str, params: dict | None, timeout: int) -> dict:
    full = url if not params else f"{url}?{urlencode(params)}"
    try:
        with urlopen(full, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            status = resp.status
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Prometheus HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Prometheus request failed: {exc.reason}") from exc
    if status != 200:
        raise RuntimeError(f"Prometheus HTTP {status}: {body}")
    data = json.loads(body)
    if data.get("status") != "success":
        raise RuntimeError(f"Prometheus error: {body}")
    return data


def _window(start_date: str | None, end_date: str | None) -> tuple[float, float]:
    now = datetime.now()
    if start_date is None and end_date is None:
        start = now - timedelta(days=RETENTION_DAYS)
        end = now
    else:
        start = datetime.strptime(start_date or end_date, "%Y-%m-%d")
        if end_date:
            end = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        else:
            end = now
    earliest = now - timedelta(days=RETENTION_DAYS)
    if start < earliest:
        print(f"Notice: start clamped to retention window ({RETENTION_DAYS}d): {earliest:%Y-%m-%d %H:%M:%S}")
        start = earliest
    if end < start:
        # Whole window is older than retention. Querying it is a 400, and Prometheus would return nothing.
        print("Notice: requested window is outside retention; returning no events")
        return None
    return start.timestamp(), end.timestamp()


def _strip_templates(text: str) -> str:
    def repl(match: re.Match) -> str:
        body = match.group(1)
        label = _LABEL_REF.search(body)
        if label:
            return label.group(1)
        return "value" if "$value" in body else ""

    return re.sub(r"\s+", " ", _TPL.sub(repl, text)).strip(" |,")


def _rules_index(prom_url: str, timeout: int) -> dict:
    try:
        data = _get_json(f"{prom_url}/api/v1/rules", None, timeout)
    except (RuntimeError, json.JSONDecodeError, KeyError) as exc:
        print(f"Warning: rules API unavailable, describe falls back to labels: {exc}")
        return {}
    index: dict[str, list[dict]] = {}
    for group in data.get("data", {}).get("groups", []):
        for rule in group.get("rules", []):
            if rule.get("type") == "alerting" and rule.get("name"):
                index.setdefault(rule["name"], []).append(rule)
    return index


def _pick_rule(rules: list[dict], severity: str) -> dict | None:
    for rule in rules:
        if (rule.get("labels") or {}).get("severity") == severity:
            return rule
    return rules[0] if rules else None


def _describe(rule: dict | None, alertname: str, namespace: str, resource: str) -> str:
    if not rule:
        return f"{alertname} | namespace={namespace} resource={resource}"
    ann = rule.get("annotations") or {}
    summary = _strip_templates(str(ann.get("summary") or ""))
    message = _strip_templates(str(ann.get("message") or ""))
    # description holds the rule's own value template ("{{ printf ... $value }}").
    # The ALERTS series value is only ever "1", so it is not a measurement.
    current = _strip_templates(str(ann.get("description") or ""))
    parts = [p for p in (summary, message) if p]
    if current:
        parts.append(f"当前值: {current}")
    return " | ".join(parts) or f"{alertname} | namespace={namespace} resource={resource}"


def _first(labels: dict, keys: tuple[str, ...], default: str) -> str:
    for key in keys:
        if labels.get(key):
            return labels[key]
    return default


def _ip(labels: dict) -> str:
    raw = _first(labels, _IP_KEYS, "")
    if ":" in raw and not raw.startswith("["):
        raw = raw.rsplit(":", 1)[0]
    return raw


def _event_id(labels: dict) -> str:
    pairs = sorted((k, v) for k, v in labels.items() if k not in ("__name__", "alertstate"))
    blob = "\n".join(f"{k}={v}" for k, v in pairs)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def _series_to_event(series: dict, rules: dict) -> dict:
    labels = series.get("metric") or {}
    samples = series.get("values") or []
    start_ms = int(float(samples[0][0]) * 1000)
    end_ms = int(float(samples[-1][0]) * 1000)
    alertname = labels.get("alertname", "")
    namespace = labels.get("namespace") or ""
    resource = _first(labels, _RESOURCE_KEYS, alertname)
    env = labels.get("cluster") or labels.get("env") or "prometheus"
    rule = _pick_rule(rules.get(alertname, []), labels.get("severity", ""))
    return {
        "id": _event_id(labels),
        "alarmLevel": labels.get("severity", ""),
        "alarmRuleName": alertname,
        "resourceName": resource,
        "resourceType": labels.get("type") or "unknown",
        "namespace": namespace,
        "ip": _ip(labels),
        "describe": _describe(rule, alertname, namespace, resource),
        "envName": env,
        "envCode": env,
        "aggregateRecordCount": len(samples),
        "noticeRecordCount": 0,
        "handleRecordCount": 0,
        "alarmStartTime": start_ms,
        "lastTriggerTime": end_ms,
        "createTime": start_ms,
    }


def fetch_all_events(
    prom_url: str,
    start_date: str | None,
    end_date: str | None,
    step: str = "1h",
    include_pending: bool = False,
    timeout: int = 60,
) -> list[dict]:
    """查询 ALERTS 区间并归一化为事件列表。日期为本地 YYYY-MM-DD，end_date 含当天。"""
    window = _window(start_date, end_date)
    if window is None:
        print("Prometheus series: 0")
        print("Fetched total 0 events")
        return []
    start_ts, end_ts = window
    data = _get_json(
        f"{prom_url}/api/v1/query_range",
        {"query": "ALERTS", "start": start_ts, "end": end_ts, "step": step},
        timeout,
    )
    series = data.get("data", {}).get("result") or []
    print(f"Prometheus series: {len(series)}")
    rules = _rules_index(prom_url, timeout)

    merged: dict[str, dict] = {}
    order: list[str] = []
    for item in series:
        labels = item.get("metric") or {}
        state = labels.get("alertstate", "")
        if state == "pending" and not include_pending:
            continue
        if state not in ("firing", "pending"):
            continue
        event = _series_to_event(item, rules)
        event["_alertstate"] = state
        prev = merged.get(event["id"])
        if prev is None:
            merged[event["id"]] = event
            order.append(event["id"])
            continue
        # firing beats pending. Same state: keep the wider observation window.
        if state == "pending" and prev["_alertstate"] == "firing":
            continue
        event["_alertstate"] = "firing" if state == "firing" or prev["_alertstate"] == "firing" else state
        event["aggregateRecordCount"] = max(event["aggregateRecordCount"], prev["aggregateRecordCount"])
        event["alarmStartTime"] = min(event["alarmStartTime"], prev["alarmStartTime"])
        event["createTime"] = event["alarmStartTime"]
        event["lastTriggerTime"] = max(event["lastTriggerTime"], prev["lastTriggerTime"])
        merged[event["id"]] = event

    events = []
    for eid in order:
        event = merged[eid]
        event.pop("_alertstate", None)
        events.append(event)
    print(f"Fetched total {len(events)} events")
    return events


def save_events(events: list[dict], path: str):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(events, f, ensure_ascii=False, indent=2)


def load_events(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
