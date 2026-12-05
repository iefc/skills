"""HTML 报告生成模块 — 工业运维仪表盘风格"""

import json
import html
from datetime import datetime
from typing import Optional

ECHARTS_CDN = "https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"

LEVEL_COLORS = {
    "critical": "#ff2d55",
    "error": "#ff9500",
    "warning": "#ffcc00",
    "info": "#5ac8fa",
}

LEVEL_LABELS = {
    "critical": "严重",
    "error": "错误",
    "warning": "警告",
    "info": "信息",
}

LEVEL_GLOW = {
    "critical": "0 0 20px rgba(255,45,85,0.4)",
    "error": "0 0 16px rgba(255,149,0,0.3)",
    "warning": "0 0 12px rgba(255,204,0,0.25)",
    "info": "0 0 10px rgba(90,200,250,0.2)",
}


def generate_report(analysis: dict, output_path: str, time_range: str = "", page_size: int = 20, compare: dict = None):
    report_html = _build_html(analysis, time_range, page_size, compare)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_html)
    print(f"Report generated: {output_path}")


def _build_html(a: dict, time_range: str, page_size: int = 20, compare: dict = None) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ALARM OPS — 告警事件分析</title>
<script src="{ECHARTS_CDN}"></script>
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;500;600;700&display=swap');

:root {{
  --bg-deep: #060a13;
  --bg-surface: #0d1321;
  --bg-card: #131b2e;
  --bg-card-hover: #1a2440;
  --border: rgba(255,255,255,0.06);
  --border-accent: rgba(255,255,255,0.12);
  --text-primary: #e8edf5;
  --text-secondary: #8892a8;
  --text-muted: #5a6478;
  --accent-blue: #4a9eff;
  --accent-cyan: #5ac8fa;
  --critical: #ff2d55;
  --error: #ff9500;
  --warning: #ffcc00;
  --info: #5ac8fa;
  --frequent: #bf5af2;
  --atmo-1: rgba(74,158,255,0.06);
  --atmo-2: rgba(255,45,85,0.04);
  --atmo-3: rgba(90,200,250,0.02);
  --th-bg: rgba(255,255,255,0.03);
  --th-border: rgba(255,255,255,0.12);
  --hover-row: rgba(255,255,255,0.02);
  --scrollbar-track: transparent;
  --scrollbar-thumb: rgba(255,255,255,0.08);
  --scrollbar-thumb-hover: rgba(255,255,255,0.14);
  --badge-critical-bg: rgba(255,45,85,0.15);
  --badge-error-bg: rgba(255,149,0,0.15);
  --badge-warning-bg: rgba(255,204,0,0.15);
  --badge-info-bg: rgba(90,200,250,0.15);
  --badge-frequent-bg: rgba(191,90,242,0.15);
  --chart-tooltip-bg: #1a2440;
  --chart-tooltip-border: rgba(255,255,255,0.12);
  --chart-tooltip-text: #e8edf5;
  --chart-axis: rgba(255,255,255,0.06);
  --chart-split: rgba(255,255,255,0.04);
  --chart-label: #8892a8;
  --chart-pie-border: #131b2e;
}}

/* Light theme */
[data-theme="light"] {{
  --bg-deep: #f0f2f7;
  --bg-surface: #e8ebf0;
  --bg-card: #ffffff;
  --bg-card-hover: #f8f9fc;
  --border: rgba(0,0,0,0.06);
  --border-accent: rgba(0,0,0,0.10);
  --text-primary: #1a1e2e;
  --text-secondary: #4a5068;
  --text-muted: #8892a8;
  --accent-blue: #2563eb;
  --accent-cyan: #0891b2;
  --critical: #dc2626;
  --error: #ea580c;
  --warning: #ca8a04;
  --info: #0284c7;
  --frequent: #9333ea;
  --atmo-1: rgba(37,99,235,0.04);
  --atmo-2: rgba(220,38,38,0.03);
  --atmo-3: rgba(8,145,178,0.02);
  --th-bg: rgba(0,0,0,0.02);
  --th-border: rgba(0,0,0,0.08);
  --hover-row: rgba(0,0,0,0.02);
  --scrollbar-track: transparent;
  --scrollbar-thumb: rgba(0,0,0,0.08);
  --scrollbar-thumb-hover: rgba(0,0,0,0.14);
  --badge-critical-bg: rgba(220,38,38,0.10);
  --badge-error-bg: rgba(234,88,12,0.10);
  --badge-warning-bg: rgba(202,138,4,0.10);
  --badge-info-bg: rgba(2,132,199,0.10);
  --badge-frequent-bg: rgba(147,51,234,0.10);
  --chart-tooltip-bg: #ffffff;
  --chart-tooltip-border: rgba(0,0,0,0.10);
  --chart-tooltip-text: #1a1e2e;
  --chart-axis: rgba(0,0,0,0.06);
  --chart-split: rgba(0,0,0,0.04);
  --chart-label: #4a5068;
  --chart-pie-border: #ffffff;
}}

* {{ margin: 0; padding: 0; box-sizing: border-box; }}

body {{
  font-family: 'Inter', -apple-system, sans-serif;
  background: var(--bg-deep);
  color: var(--text-primary);
  min-height: 100vh;
}}

/* Atmospheric background */
body::before {{
  content: '';
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
  background:
    radial-gradient(ellipse 80% 50% at 20% 0%, var(--atmo-1) 0%, transparent 60%),
    radial-gradient(ellipse 60% 40% at 80% 100%, var(--atmo-2) 0%, transparent 60%),
    radial-gradient(ellipse 50% 50% at 50% 50%, var(--atmo-3) 0%, transparent 70%);
  pointer-events: none;
  z-index: 0;
}}

.container {{ max-width: 1440px; margin: 0 auto; padding: 24px 32px; position: relative; z-index: 1; }}

/* Header */
.header {{
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 32px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--border-accent);
}}
.header-left h1 {{
  font-family: 'JetBrains Mono', monospace;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 2px;
  color: var(--accent-cyan);
  text-transform: uppercase;
  margin-bottom: 4px;
}}
.header-left .subtitle {{
  font-size: 13px;
  color: var(--text-muted);
  font-family: 'JetBrains Mono', monospace;
}}
.header-meta {{
  display: flex;
  gap: 24px;
  font-size: 12px;
  color: var(--text-secondary);
  font-family: 'JetBrains Mono', monospace;
}}
.header-meta .meta-item {{ display: flex; flex-direction: column; align-items: flex-end; gap: 2px; }}
.header-meta .meta-label {{ color: var(--text-muted); font-size: 10px; text-transform: uppercase; letter-spacing: 1px; }}
.header-meta .meta-value {{ color: var(--text-primary); font-weight: 600; }}

/* Theme toggle */
#theme-toggle {{
  background: var(--bg-card);
  border: 1px solid var(--border-accent);
  color: var(--text-secondary);
  width: 32px;
  height: 32px;
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: border-color 0.2s, color 0.2s;
  align-self: flex-end;
}}
#theme-toggle:hover {{ border-color: var(--accent-blue); color: var(--accent-blue); }}

/* Section headers */
h2 {{
  font-size: 14px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 1.5px;
  color: var(--text-secondary);
  margin: 40px 0 20px;
  display: flex;
  align-items: center;
  gap: 10px;
}}
h2::before {{
  content: '';
  width: 3px;
  height: 16px;
  background: var(--accent-blue);
  border-radius: 2px;
}}

/* Summary cards — hero strip */
.summary-strip {{
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 12px;
  margin-bottom: 36px;
}}
.hero-card {{
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 20px;
  position: relative;
  overflow: hidden;
  transition: border-color 0.2s;
}}
.hero-card:hover {{ border-color: var(--border-accent); }}
.hero-card .card-label {{
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1px;
  color: var(--text-muted);
  margin-bottom: 8px;
}}
.hero-card .card-value {{
  font-family: 'JetBrains Mono', monospace;
  font-size: 36px;
  font-weight: 700;
  line-height: 1;
}}
.hero-card .card-sub {{
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 6px;
  font-family: 'JetBrains Mono', monospace;
}}
.hero-card.total .card-value {{ color: var(--accent-cyan); }}
.hero-card.critical .card-value {{ color: var(--critical); text-shadow: {LEVEL_GLOW['critical']}; }}
.hero-card.error .card-value {{ color: var(--error); text-shadow: {LEVEL_GLOW['error']}; }}
.hero-card.warning .card-value {{ color: var(--warning); }}
.hero-card.frequent .card-value {{ color: var(--frequent); }}
/* Glow line at top of critical card */
.hero-card.critical::before {{
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, var(--critical), transparent);
  animation: pulse-line 2s ease-in-out infinite;
}}
@keyframes pulse-line {{
  0%, 100% {{ opacity: 0.5; }}
  50% {{ opacity: 1; }}
}}

/* Charts */
.charts-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-bottom: 12px; }}
.chart-box {{
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 20px;
  min-height: 380px;
}}
.chart-box.full {{ grid-column: 1 / -1; }}
.chart-container {{ width: 100%; height: 320px; }}
.rank-chart-box {{ min-height: 480px; }}
.rank-chart-box .chart-container {{ height: 420px; }}

.resource-chart-wrap {{
  display: flex;
  flex-direction: column;
  min-height: 380px;
}}
.resource-chart-wrap .chart-container {{
  height: calc(100% - 112px);
  min-height: 360px;
  flex: 1 1 auto;
}}
.resource-pareto-box .chart-container {{
  height: 100%;
  min-height: 520px;
}}
.resource-legend {{
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  grid-template-rows: repeat(3, 20px);
  gap: 4px 10px;
  padding: 8px 8px 0;
  min-height: 66px;
}}
.resource-legend-item {{
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  color: var(--text-secondary);
  font-size: 11px;
  line-height: 1;
}}
.resource-legend-dot {{
  width: 9px;
  height: 9px;
  border-radius: 2px;
  flex: 0 0 auto;
}}
.resource-legend-name {{
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}}
.resource-legend-pager {{
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  height: 24px;
  font-family: 'JetBrains Mono', monospace;
  color: var(--text-secondary);
  font-size: 12px;
}}
.resource-legend-pager button {{
  width: 24px;
  height: 22px;
  border: 1px solid var(--border-accent);
  background: var(--bg-card-hover);
  color: var(--accent-blue);
  border-radius: 6px;
  cursor: pointer;
}}
.resource-legend-pager button:disabled {{
  opacity: 0.35;
  cursor: not-allowed;
}}


/* Environment cards */
.env-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 12px; margin-bottom: 12px; }}
.env-card {{
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px 18px;
  transition: border-color 0.2s;
}}
.env-card:hover {{ border-color: var(--border-accent); }}
.env-card .env-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }}
.env-card .env-name {{ font-size: 13px; font-weight: 600; color: var(--text-primary); }}
.env-card .env-stats {{ display: flex; gap: 14px; font-size: 12px; font-family: 'JetBrains Mono', monospace; }}
.env-card .env-stats span {{ color: var(--text-muted); }}
.env-card .env-stats strong {{ color: var(--text-primary); }}
.env-card .level-bar {{ display: flex; height: 4px; border-radius: 2px; overflow: hidden; margin-bottom: 10px; background: var(--border); }}
.env-card .level-bar div {{ height: 100%; }}
.env-card .top-rules {{ font-size: 11px; color: var(--text-muted); list-style: none; }}
.env-card .top-rules li {{ padding: 2px 0; border-bottom: 1px solid var(--border); }}
.env-card .top-rules li:last-child {{ border-bottom: none; }}
.env-card .top-rules .rule-count {{ color: var(--text-secondary); font-family: 'JetBrains Mono', monospace; float: right; }}

/* Tables */
.table-section {{ margin-bottom: 12px; }}
/* Table column classes */
.col-id {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; color: var(--text-muted); }}
.col-env {{ white-space: nowrap; }}
.col-level {{ white-space: nowrap; }}
.col-rule {{ }}
.col-resource {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; max-width: 160px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.col-num {{ font-family: 'JetBrains Mono', monospace; color: var(--text-primary); text-align: right; }}
.col-time {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; white-space: nowrap; }}
.col-desc {{ max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.filter-bar {{
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 14px;
}}
.filter-bar span {{ font-size: 12px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; }}
.filter-bar select {{
  background: var(--bg-card);
  border: 1px solid var(--border-accent);
  color: var(--text-primary);
  padding: 6px 12px;
  border-radius: 6px;
  font-size: 12px;
  font-family: 'Inter', sans-serif;
}}
.table-wrap {{ max-height: 600px; overflow-y: auto; border-radius: 10px; border: 1px solid var(--border); }}
table {{ width: 100%; border-collapse: collapse; }}
th {{
  background: var(--th-bg);
  color: var(--text-muted);
  padding: 10px 14px;
  text-align: left;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1px;
  position: sticky;
  top: 0;
  border-bottom: 1px solid var(--th-border);
}}
td {{
  padding: 8px 14px;
  border-bottom: 1px solid var(--border);
  font-size: 12px;
  color: var(--text-secondary);
}}
tr:hover td {{ background: var(--hover-row); color: var(--text-primary); }}

/* Badges */
.badge {{
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  font-family: 'JetBrains Mono', monospace;
}}
.badge.critical {{ background: var(--badge-critical-bg); color: var(--critical); }}
.badge.error {{ background: var(--badge-error-bg); color: var(--error); }}
.badge.warning {{ background: var(--badge-warning-bg); color: var(--warning); }}
.badge.info {{ background: var(--badge-info-bg); color: var(--info); }}
.badge.frequent {{ background: var(--badge-frequent-bg); color: var(--frequent); }}

/* Pagination */
.pagination {{
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  margin: 12px 0 24px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
}}
.pagination .page-info {{ color: var(--text-muted); margin-right: 8px; }}
.pagination button {{
  background: var(--bg-card);
  border: 1px solid var(--border-accent);
  color: var(--text-secondary);
  min-width: 30px;
  height: 28px;
  padding: 0 8px;
  border-radius: 6px;
  cursor: pointer;
}}
.pagination button:hover:not(:disabled), .pagination button.active {{ border-color: var(--accent-blue); color: var(--accent-blue); }}
.pagination button:disabled {{ opacity: 0.35; cursor: not-allowed; }}

/* Fix sections */
.fix-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(600px, 1fr)); gap: 12px; margin-bottom: 12px; }}

/* Resource type list */
.res-list-box {{ padding: 16px; overflow-y: auto; }}
.res-list {{ display: flex; flex-direction: column; gap: 10px; }}
.res-item {{ display: grid; grid-template-columns: 120px 1fr 70px; align-items: center; gap: 8px; }}
.res-label {{ font-size: 12px; color: var(--text-secondary); display: flex; align-items: center; gap: 6px; }}
.res-rank {{ font-family: 'JetBrains Mono', monospace; font-size: 10px; color: var(--text-muted); width: 16px; text-align: right; }}
.res-bar-track {{ height: 6px; background: var(--border); border-radius: 3px; overflow: hidden; }}
.res-bar-fill {{ height: 100%; background: var(--accent-blue); border-radius: 3px; transition: width 0.6s ease-out; }}
.res-nums {{ display: flex; justify-content: space-between; font-family: 'JetBrains Mono', monospace; font-size: 11px; }}
.res-count {{ color: var(--text-primary); font-weight: 600; }}
.res-pct {{ color: var(--text-muted); }}
.fix-card {{
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 18px 20px;
}}
.fix-card h3 {{
  font-size: 13px;
  font-weight: 600;
  margin: 0 0 12px;
  color: var(--text-primary);
}}
.fix-card h3 .fix-meta {{ color: var(--text-muted); font-weight: 400; font-size: 11px; font-family: 'JetBrains Mono', monospace; }}
.fix-card .fix-cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
.fix-card .fix-col-title {{ font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: var(--text-muted); margin-bottom: 6px; }}
.fix-card ol, .fix-card ul {{ font-size: 12px; color: var(--text-secondary); line-height: 1.9; padding-left: 18px; }}
.fix-card li {{ margin-bottom: 1px; }}

/* Improvements */
.improvement-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 14px; margin-bottom: 40px; }}
.improvement-card {{
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 18px 20px;
  position: relative;
  overflow: hidden;
}}
.improvement-card::before {{ content: ''; position: absolute; top: 0; left: 0; width: 3px; height: 100%; background: var(--accent-blue); }}
.improvement-card.priority-p0::before {{ background: var(--critical); }}
.improvement-card.priority-p1::before {{ background: var(--error); }}
.improvement-card.priority-p2::before {{ background: var(--accent-blue); }}
.improvement-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 10px; }}
.improvement-title {{ font-size: 14px; font-weight: 700; color: var(--text-primary); line-height: 1.4; }}
.priority-badge {{ font-family: 'JetBrains Mono', monospace; font-size: 10px; padding: 3px 8px; border-radius: 999px; background: var(--border); color: var(--text-secondary); }}
.priority-badge.p0 {{ background: var(--badge-critical-bg); color: var(--critical); }}
.priority-badge.p1 {{ background: var(--badge-error-bg); color: var(--error); }}
.priority-badge.p2 {{ background: var(--badge-info-bg); color: var(--info); }}
.improvement-reason {{ color: var(--text-secondary); font-size: 12px; line-height: 1.7; margin-bottom: 12px; }}
.improvement-actions {{ color: var(--text-secondary); font-size: 12px; line-height: 1.8; padding-left: 18px; margin-bottom: 12px; }}
.improvement-expected {{ border-top: 1px solid var(--border); padding-top: 10px; color: var(--text-muted); font-size: 12px; line-height: 1.6; }}
.improvement-expected strong {{ color: var(--accent-cyan); }}

/* Section divider */
.section-divider {{ border: none; border-top: 1px solid var(--border); margin: 40px 0; }}

/* Scrollbar */
::-webkit-scrollbar {{ width: 6px; height: 6px; }}
::-webkit-scrollbar-track {{ background: var(--scrollbar-track); }}
::-webkit-scrollbar-thumb {{ background: var(--scrollbar-thumb); border-radius: 3px; }}
::-webkit-scrollbar-thumb:hover {{ background: var(--scrollbar-thumb-hover); }}

/* Entry animation */
@keyframes fade-up {{
  from {{ opacity: 0; transform: translateY(12px); }}
  to {{ opacity: 1; transform: translateY(0); }}
}}
.hero-card, .chart-box, .env-card, .fix-card {{ animation: fade-up 0.4s ease-out both; }}
.hero-card:nth-child(2) {{ animation-delay: 0.05s; }}
.hero-card:nth-child(3) {{ animation-delay: 0.1s; }}
.hero-card:nth-child(4) {{ animation-delay: 0.15s; }}
.hero-card:nth-child(5) {{ animation-delay: 0.2s; }}

/* Compare section */
.compare-strip {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 24px;
}}
.compare-card {{
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 18px 20px;
  position: relative;
  overflow: hidden;
}}
.compare-card:hover {{ border-color: var(--border-accent); }}
.compare-card .cc-label {{
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1px;
  color: var(--text-muted);
  margin-bottom: 6px;
}}
.compare-card .cc-row {{
  display: flex;
  align-items: baseline;
  gap: 12px;
}}
.compare-card .cc-value {{
  font-family: 'JetBrains Mono', monospace;
  font-size: 32px;
  font-weight: 700;
  line-height: 1;
  color: var(--accent-cyan);
}}
.compare-card .cc-trend {{
  display: flex;
  align-items: center;
  gap: 4px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 14px;
  font-weight: 600;
}}
.compare-card .cc-trend.up {{ color: var(--critical); }}
.compare-card .cc-trend.down {{ color: #34c759; }}
.compare-card .cc-trend.flat {{ color: var(--text-muted); }}
.compare-card .cc-sub {{
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 6px;
  font-family: 'JetBrains Mono', monospace;
}}
.compare-week-label {{
  font-size: 11px;
  color: var(--text-muted);
  margin-bottom: 12px;
  font-family: 'JetBrains Mono', monospace;
}}
.compare-week-label span {{ color: var(--text-secondary); font-weight: 600; }}

/* Compare table */
.compare-table-wrap {{ max-height: 400px; overflow-y: auto; border-radius: 10px; border: 1px solid var(--border); margin-bottom: 12px; }}
.compare-table-wrap table {{ width: 100%; border-collapse: collapse; }}
.compare-table-wrap th {{ text-align: left; }}
.compare-table-wrap td, .compare-table-wrap th {{ padding: 8px 14px; font-size: 12px; }}
.compare-delta {{ font-family: 'JetBrains Mono', monospace; font-weight: 600; }}
.compare-delta.up {{ color: var(--critical); }}
.compare-delta.down {{ color: #34c759; }}
.compare-delta.flat {{ color: var(--text-muted); }}
</style>
</head>
<body>
<div class="container">

{_render_header(a, time_range)}
{_render_summary_cards(a)}
{_render_compare_section(compare) if compare else ''}
{_render_level_chart(a)}
{_render_env_chart(a)}
{_render_resource_chart(a)}
{_render_top_charts(a)}
{_render_env_details(a)}
{_render_detail_table(a)}
{_render_frequent_events(a)}
{_render_fix_summary(a)}
{_render_improvements(a)}

</div>
<script>
{_render_chart_scripts(a, page_size, compare)}
</script>
</body>
</html>"""


def _render_header(a: dict, time_range: str) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    tr = time_range or "近30天"
    return f"""
<div class="header">
<div class="header-left">
<h1>ALARM OPS</h1>
<div class="subtitle">私有云容器集群 · 告警事件分析</div>
</div>
<div class="header-meta">
<div class="meta-item"><span class="meta-label">生成时间</span><span class="meta-value">{now}</span></div>
<div class="meta-item"><span class="meta-label">数据范围</span><span class="meta-value">{tr}</span></div>
<div class="meta-item"><span class="meta-label">环境</span><span class="meta-value">{a['env_count']}</span></div>
<button id="theme-toggle" onclick="toggleTheme()" title="切换明暗主题">
<svg id="icon-moon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>
<svg id="icon-sun" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="display:none"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
</button>
</div>
</div>
"""


def _render_summary_cards(a: dict) -> str:
    level_data = {item["name"]: item for item in a["by_level"]}
    freq_count = len(a.get("frequent_events", []))
    cards = [
        ("total", "事件总数", a["total_events"], f"告警 {a['total_alarms']} 次"),
        ("critical", "严重", level_data.get("critical", {}).get("events", 0), f"告警 {level_data.get('critical', {}).get('alarms', 0)} 次"),
        ("error", "错误", level_data.get("error", {}).get("events", 0), f"告警 {level_data.get('error', {}).get('alarms', 0)} 次"),
        ("warning", "警告", level_data.get("warning", {}).get("events", 0), f"告警 {level_data.get('warning', {}).get('alarms', 0)} 次"),
        ("frequent", "频繁事件", freq_count, "告警次数 > 10"),
    ]
    html_str = '<div class="summary-strip">'
    for cls, label, value, sub in cards:
        html_str += f'<div class="hero-card {cls}"><div class="card-label">{label}</div><div class="card-value">{value}</div><div class="card-sub">{sub}</div></div>'
    html_str += '</div>'
    return html_str


def _render_level_chart(a: dict) -> str:
    return """
<h2>告警级别分布</h2>
<div class="charts-grid">
<div class="chart-box"><div id="chart-level" class="chart-container"></div></div>
<div class="chart-box"><div id="chart-level-bar" class="chart-container"></div></div>
</div>
"""


def _render_env_chart(a: dict) -> str:
    return """
<h2>环境分布</h2>
<div class="charts-grid">
<div class="chart-box full"><div id="chart-env" class="chart-container"></div></div>
</div>
"""


def _render_resource_chart(a: dict) -> str:
    # Build data list for the right panel
    items = ""
    for i, item in enumerate(a["by_resource_type"]):
        bar_pct = item["pct"]
        items += f"""
<div class="res-item">
<div class="res-label"><span class="res-rank">{i+1}</span>{html.escape(item['name'])}</div>
<div class="res-bar-track"><div class="res-bar-fill" style="width:{bar_pct}%"></div></div>
<div class="res-nums"><span class="res-count">{item['count']}</span><span class="res-pct">{bar_pct}%</span></div>
</div>"""
    return f"""
<h2>资源类型分布</h2>
<div class="charts-grid" style="grid-template-columns:1fr 1fr 1fr">
<div class="chart-box resource-chart-wrap"><div id="chart-resource-ring" class="chart-container"></div><div id="resource-legend" class="resource-legend"></div><div id="resource-legend-pager" class="resource-legend-pager"></div></div>
<div class="chart-box resource-pareto-box"><div id="chart-resource-pareto" class="chart-container"></div></div>
<div class="chart-box res-list-box">
<div class="res-list">{items}</div>
</div>
</div>
"""


def _render_top_charts(a: dict) -> str:
    return """
<h2>事件 & 告警排行</h2>
<div class="charts-grid">
<div class="chart-box rank-chart-box"><div id="chart-event-top" class="chart-container"></div></div>
<div class="chart-box rank-chart-box"><div id="chart-alarm-top" class="chart-container"></div></div>
</div>
"""


def _render_env_details(a: dict) -> str:
    cards = ""
    for env in a["env_details"]:
        level_dist = env.get("level_dist", {})
        total = env["events"]
        bar_parts = ""
        for level in ["critical", "error", "warning", "info"]:
            cnt = level_dist.get(level, 0)
            if cnt:
                pct = cnt / total * 100
                bar_parts += f'<div style="width:{pct}%;background:{LEVEL_COLORS.get(level, "#5a6478")}"></div>'
        top_rules = ""
        for r in env.get("top_rules", []):
            top_rules += f'<li>{html.escape(r["name"])} <span class="rule-count">{r["count"]}</span></li>'
        cards += f"""
<div class="env-card">
<div class="env-header">
<div class="env-name">{html.escape(env['env'])}</div>
<div class="env-stats">
<span>事件 <strong>{env['events']}</strong></span>
<span>告警 <strong>{env['alarms']}</strong></span>
</div>
</div>
<div class="level-bar">{bar_parts}</div>
<ul class="top-rules">{top_rules}</ul>
</div>"""
    return f"""
<hr class="section-divider">
<h2>环境详情</h2>
<div class="env-grid">{cards}</div>
"""


def _render_detail_table(a: dict) -> str:
    rows = ""
    for d in a["event_details"]:
        level_cls = d["level"]
        level_label = LEVEL_LABELS.get(d["level"], d["level"])
        freq_badge = ' <span class="badge frequent">频繁</span>' if d["is_frequent"] else ""
        rows += f"""
<tr data-env="{html.escape(d['envCode'])}" data-level="{html.escape(d['level'])}">
<td class="col-id">{d['id']}</td>
<td class="col-env">{html.escape(d['env'])}</td>
<td class="col-level"><span class="badge {level_cls}">{level_label}</span>{freq_badge}</td>
<td class="col-rule">{html.escape(d['rule'])}</td>
<td class="col-resource" title="{html.escape(d['resource'])}">{html.escape(d['resource'])}</td>
<td class="col-num">{d['alarm_count']}</td>
<td class="col-num">{d['duration_hours']}h</td>
<td class="col-time">{d['create_time']}</td>
<td class="col-desc" title="{html.escape(d['describe'])}">{html.escape(d['describe'])[:50]}</td>
</tr>"""

    env_options = '<option value="">全部环境</option>'
    for env in a["by_env"]:
        env_code = ""
        for d in a["event_details"]:
            if d["env"] == env["name"]:
                env_code = d["envCode"]
                break
        env_options += f'<option value="{html.escape(env_code)}">{html.escape(env["name"])}</option>'

    return f"""
<hr class="section-divider">
<h2>事件详情</h2>
<div class="filter-bar">
<span>筛选</span>
<select id="filter-env" onchange="filterTable()">{env_options}</select>
<select id="filter-level" onchange="filterTable()">
<option value="">全部级别</option>
<option value="critical">严重</option>
<option value="error">错误</option>
<option value="warning">警告</option>
</select>
</div>
<div class="table-section">
<div class="table-wrap">
<table id="detail-table">
<colgroup>
<col style="width:60px">
<col style="width:14%">
<col style="width:72px">
<col style="width:18%">
<col style="width:12%">
<col style="width:56px">
<col style="width:56px">
<col style="width:130px">
<col>
</colgroup>
<thead><tr><th>ID</th><th>环境</th><th>级别</th><th>规则</th><th>资源</th><th>告警数</th><th>持续</th><th>首次创建</th><th>描述</th></tr></thead>
<tbody>{rows}</tbody>
</table>
</div>
<div id="pager-detail" class="pagination"></div>
</div>
"""


def _render_frequent_events(a: dict) -> str:
    if not a["frequent_events"]:
        return ""
    rows = ""
    for e in a["frequent_events"]:
        level_cls = e["level"]
        level_label = LEVEL_LABELS.get(e["level"], e["level"])
        rows += f"""
<tr>
<td class="col-id">{e['id']}</td>
<td class="col-env">{html.escape(e['env'])}</td>
<td class="col-level"><span class="badge {level_cls}">{level_label}</span></td>
<td class="col-rule">{html.escape(e['rule'])}</td>
<td class="col-resource" title="{html.escape(e['resource'])}">{html.escape(e['resource'])}</td>
<td class="col-num" style="color:var(--frequent);font-weight:700">{e['alarm_count']}</td>
<td class="col-desc" title="{html.escape(e['describe'])}">{html.escape(e['describe'])[:50]}</td>
</tr>"""
    return f"""
<hr class="section-divider">
<h2>频繁事件</h2>
<div class="table-section">
<div class="table-wrap">
<table id="frequent-table">
<colgroup>
<col style="width:60px">
<col style="width:16%">
<col style="width:72px">
<col style="width:20%">
<col style="width:14%">
<col style="width:64px">
<col>
</colgroup>
<thead><tr><th>ID</th><th>环境</th><th>级别</th><th>规则</th><th>资源</th><th>告警次数</th><th>描述</th></tr></thead>
<tbody>{rows}</tbody>
</table>
</div>
<div id="pager-frequent" class="pagination"></div>
</div>
"""


def _render_fix_summary(a: dict) -> str:
    sections = ""
    for item in a["fix_summary"]:
        s = item["suggestion"]
        diag_steps = "".join(f"<li>{html.escape(step)}</li>" for step in s.get("排查", []))
        fix_steps = "".join(f"<li>{html.escape(step)}</li>" for step in s.get("修复", []))
        sections += f"""
<div class="fix-card" data-page-item="fix">
<h3>{html.escape(item['rule'])} <span class="fix-meta">{item['event_count']} 事件 / {item['alarm_count']} 告警</span></h3>
<div class="fix-cols">
<div><div class="fix-col-title">排查步骤</div><ol>{diag_steps}</ol></div>
<div><div class="fix-col-title">修复方案</div><ul>{fix_steps}</ul></div>
</div>
</div>"""
    return f"""
<hr class="section-divider">
<h2>修复建议</h2>
<div class="fix-grid">{sections}</div>
<div id="pager-fix" class="pagination"></div>
"""


def _render_improvements(a: dict) -> str:
    items = a.get("ai_recommendations", [])
    if not items:
        return """
<hr class="section-divider">
<h2>AI 改进建议</h2>
<div class="improvement-grid">
<div class="improvement-card priority-p2">
<div class="improvement-head">
<div class="improvement-title">AI 改进建议未生成</div>
<span class="priority-badge p2">AI</span>
</div>
<div class="improvement-reason">当前报告只包含统计分析。运行告警 skill 时，由上层 Agent 基于 handoff 数据生成改进建议 JSON，再写入本区域。</div>
<div class="improvement-expected"><strong>下一步：</strong> 使用 --ai-handoff 生成提示词，再以 --ai-recommendations 写入建议 JSON。</div>
</div>
</div>
"""

    cards = ""
    for item in items:
        priority = str(item.get("priority", "P2")).upper()
        priority_class = priority.lower()
        actions = "".join(f"<li>{html.escape(str(action))}</li>" for action in item.get("actions", []))
        cards += f"""
<div class="improvement-card priority-{priority_class}">
<div class="improvement-head">
<div class="improvement-title">{html.escape(str(item.get('title', '改进建议')))}</div>
<span class="priority-badge {priority_class}">{html.escape(priority)}</span>
</div>
<div class="improvement-reason">{html.escape(str(item.get('reason', '')))}</div>
<ol class="improvement-actions">{actions}</ol>
<div class="improvement-expected"><strong>预期效果：</strong>{html.escape(str(item.get('expected', '')))}</div>
</div>"""

    return f"""
<hr class="section-divider">
<h2>AI 改进建议</h2>
<div class="improvement-grid">{cards}</div>
"""


def _trend_class(delta):
    if delta > 0:
        return "up"
    elif delta < 0:
        return "down"
    return "flat"


def _trend_arrow(delta):
    if delta > 0:
        return "↑"
    elif delta < 0:
        return "↓"
    return "→"


def _render_compare_section(compare: dict) -> str:
    s = compare["summary"]
    tw = compare["this_week"]
    lw = compare["last_week"]

    # Summary cards
    card_defs = [
        ("事件总数", "events", ""),
        ("告警总数", "alarms", ""),
        ("严重事件", "critical", ""),
        ("频繁事件", "frequent", "告警次数>10"),
    ]
    cards = ""
    for label, key, sub in card_defs:
        m = s[key]
        cls = _trend_class(m["delta"])
        arrow = _trend_arrow(m["delta"])
        sign = "+" if m["delta"] > 0 else ""
        pct_str = f'{sign}{m["pct"]}%' if m["last"] or m["this"] else "N/A"
        delta_str = f'{sign}{m["delta"]}'
        sub_text = sub if sub else f'上周 {m["last"]}'
        cards += f"""<div class="compare-card">
<div class="cc-label">{label}</div>
<div class="cc-row">
<div class="cc-value">{m['this']}</div>
<div class="cc-trend {cls}">{arrow} {pct_str}</div>
</div>
<div class="cc-sub">{sub_text} ({delta_str})</div>
</div>"""

    # Level compare table
    level_rows = ""
    for lc in compare["level_compare"]:
        label = LEVEL_LABELS.get(lc["name"], lc["name"])
        cls = _trend_class(lc["delta"])
        arrow = _trend_arrow(lc["delta"])
        sign = "+" if lc["delta"] > 0 else ""
        level_rows += f"""<tr>
<td><span class="badge {lc['name']}">{label}</span></td>
<td style="text-align:right;font-family:'JetBrains Mono',monospace">{lc['this']}</td>
<td style="text-align:right;font-family:'JetBrains Mono',monospace">{lc['last']}</td>
<td class="compare-delta {cls}" style="text-align:right">{arrow} {sign}{lc['delta']} ({sign}{lc['pct']}%)</td>
</tr>"""

    # Env compare table
    env_rows = ""
    for ec in compare["env_compare"]:
        cls = _trend_class(ec["delta"])
        arrow = _trend_arrow(ec["delta"])
        sign = "+" if ec["delta"] > 0 else ""
        env_rows += f"""<tr>
<td>{html.escape(ec['name'])}</td>
<td style="text-align:right;font-family:'JetBrains Mono',monospace">{ec['this_events']}</td>
<td style="text-align:right;font-family:'JetBrains Mono',monospace">{ec['last_events']}</td>
<td class="compare-delta {cls}" style="text-align:right">{arrow} {sign}{ec['delta']} ({sign}{ec['pct']}%)</td>
</tr>"""

    # Rule compare table
    rule_rows = ""
    for rc in compare["rule_compare"]:
        cls = _trend_class(rc["delta"])
        arrow = _trend_arrow(rc["delta"])
        sign = "+" if rc["delta"] > 0 else ""
        rule_rows += f"""<tr>
<td>{html.escape(rc['name'])}</td>
<td style="text-align:right;font-family:'JetBrains Mono',monospace">{rc['this']}</td>
<td style="text-align:right;font-family:'JetBrains Mono',monospace">{rc['last']}</td>
<td class="compare-delta {cls}" style="text-align:right">{arrow} {sign}{rc['delta']} ({sign}{rc['pct']}%)</td>
</tr>"""

    return f"""
<h2>周报对比</h2>
<div class="compare-week-label">本周 <span>{tw['start']} ~ {tw['end']}</span>　vs　上周 <span>{lw['start']} ~ {lw['end']}</span></div>
<div class="compare-strip">{cards}</div>
<div class="charts-grid">
<div class="chart-box"><div id="chart-compare-level" class="chart-container"></div></div>
<div class="chart-box"><div id="chart-compare-env" class="chart-container"></div></div>
</div>
<div class="charts-grid" style="grid-template-columns:1fr 1fr">
<div>
<h3 style="font-size:13px;font-weight:600;margin:0 0 10px;color:var(--text-secondary)">级别分布变化</h3>
<div class="compare-table-wrap"><table>
<thead><tr><th>级别</th><th style="text-align:right">本周</th><th style="text-align:right">上周</th><th style="text-align:right">环比</th></tr></thead>
<tbody>{level_rows}</tbody>
</table></div>
</div>
<div>
<h3 style="font-size:13px;font-weight:600;margin:0 0 10px;color:var(--text-secondary)">环境分布变化 (Top 8)</h3>
<div class="compare-table-wrap"><table>
<thead><tr><th>环境</th><th style="text-align:right">本周</th><th style="text-align:right">上周</th><th style="text-align:right">环比</th></tr></thead>
<tbody>{env_rows}</tbody>
</table></div>
</div>
</div>
<h3 style="font-size:13px;font-weight:600;margin:16px 0 10px;color:var(--text-secondary)">TOP 规则变化 (本周事件数)</h3>
<div class="compare-table-wrap"><table>
<thead><tr><th>规则</th><th style="text-align:right">本周</th><th style="text-align:right">上周</th><th style="text-align:right">环比</th></tr></thead>
<tbody>{rule_rows}</tbody>
</table></div>
"""


def _render_chart_scripts(a: dict, page_size: int = 20, compare: dict = None) -> str:
    level_data = a["by_level"]
    level_pie_data = []
    level_bar_events = []
    level_bar_alarms = []
    level_categories = []
    for item in level_data:
        label = LEVEL_LABELS.get(item["name"], item["name"])
        color = LEVEL_COLORS.get(item["name"], "#5a6478")
        level_pie_data.append(f"{{value: {item['events']}, name: '{label}', itemStyle: {{color: '{color}'}}}}")
        level_categories.append(f"'{label}'")
        level_bar_events.append(str(item["events"]))
        level_bar_alarms.append(str(item["alarms"]))

    env_names = [html.escape(e["name"]) for e in a["by_env"]]
    env_events = [str(e["events"]) for e in a["by_env"]]
    env_alarms = [str(e["alarms"]) for e in a["by_env"]]

    resource_data = []
    resource_palette = ["#5b7cdb", "#8fcf73", "#ffcf5a", "#f35f63", "#6ec1de", "#39a873", "#ff824a", "#a45bbd", "#d95fcb", "#f4d35e", "#7bdff2", "#f35f63"]
    for idx, item in enumerate(a["by_resource_type"]):
        color = resource_palette[idx % len(resource_palette)]
        resource_data.append(f"{{value: {item['count']}, name: '{html.escape(item['name'])}', itemStyle: {{color: '{color}'}}}}")

    event_top_names = [html.escape(t["name"]) for t in a["event_top10"]]
    event_top_values = [str(t["count"]) for t in a["event_top10"]]

    alarm_top_names = [html.escape(t["name"]) for t in a["alarm_top20"]]
    alarm_top_values = [str(t["count"]) for t in a["alarm_top20"]]

    # Compare charts data
    compare_js = ""
    if compare:
        cl = compare["level_compare"]
        cmp_level_cats = json.dumps([LEVEL_LABELS.get(l["name"], l["name"]) for l in cl], ensure_ascii=False)
        cmp_level_this = [str(l["this"]) for l in cl]
        cmp_level_last = [str(l["last"]) for l in cl]

        ce = compare["env_compare"]
        cmp_env_names = json.dumps([e["name"] for e in ce], ensure_ascii=False)
        cmp_env_this = [str(e["this_events"]) for e in ce]
        cmp_env_last = [str(e["last_events"]) for e in ce]

        compare_js = f"""
    // Compare: level distribution
    var cmpLvlC = echarts.init(document.getElementById('chart-compare-level'));
    cmpLvlC.setOption({{tooltip:Object.assign({{trigger:'axis'}},tt),legend:Object.assign({{data:['本周','上周']}},lg),xAxis:Object.assign({{type:'category',data:{cmp_level_cats}}},ax),yAxis:Object.assign({{type:'value'}},ax),series:[{{name:'本周',type:'bar',barWidth:24,data:[{','.join(cmp_level_this)}],itemStyle:{{color:c.cyan,borderRadius:[3,3,0,0]}}}},{{name:'上周',type:'bar',barWidth:24,data:[{','.join(cmp_level_last)}],itemStyle:{{color:c.label,borderRadius:[3,3,0,0],opacity:0.4}}}}],grid:{{left:50,right:20,top:36,bottom:40}}}});
    charts.push(cmpLvlC);

    // Compare: env distribution
    var cmpEnvC = echarts.init(document.getElementById('chart-compare-env'));
    cmpEnvC.setOption({{tooltip:Object.assign({{trigger:'axis'}},tt),legend:Object.assign({{data:['本周','上周']}},lg),xAxis:{{type:'category',data:{cmp_env_names},axisLabel:{{rotate:30,fontSize:10,color:c.label}},axisLine:{{lineStyle:{{color:c.axis}}}}}},yAxis:Object.assign({{type:'value'}},ax),series:[{{name:'本周',type:'bar',data:[{','.join(cmp_env_this)}],itemStyle:{{color:c.cyan,borderRadius:[3,3,0,0]}}}},{{name:'上周',type:'bar',data:[{','.join(cmp_env_last)}],itemStyle:{{color:c.label,borderRadius:[3,3,0,0],opacity:0.4}}}}],grid:{{left:50,right:20,top:36,bottom:80}}}});
    charts.push(cmpEnvC);
"""

    return f"""
// Theme toggle
function toggleTheme() {{
    var html = document.documentElement;
    var current = html.getAttribute('data-theme');
    var next = current === 'light' ? 'dark' : 'light';
    html.setAttribute('data-theme', next);
    localStorage.setItem('alarm-theme', next);
    document.getElementById('icon-moon').style.display = next === 'light' ? 'none' : '';
    document.getElementById('icon-sun').style.display = next === 'light' ? '' : 'none';
    initCharts();
}}
(function() {{
    var saved = localStorage.getItem('alarm-theme');
    if (saved) {{
        document.documentElement.setAttribute('data-theme', saved);
        document.getElementById('icon-moon').style.display = saved === 'light' ? 'none' : '';
        document.getElementById('icon-sun').style.display = saved === 'light' ? '' : 'none';
    }}
}})();

function getCC() {{
    var s = getComputedStyle(document.documentElement);
    var g = function(v) {{ return s.getPropertyValue(v).trim(); }};
    return {{ label: g('--chart-label'), axis: g('--chart-axis'), split: g('--chart-split'),
        tBg: g('--chart-tooltip-bg'), tBd: g('--chart-tooltip-border'), tT: g('--chart-tooltip-text'),
        pieBd: g('--chart-pie-border'), blue: g('--accent-blue'), cyan: g('--accent-cyan'),
        crit: g('--critical'), err: g('--error'), warn: g('--warning'), info: g('--info'),
        freq: g('--frequent') }};
}}

var charts = [];
function initCharts() {{
    charts.forEach(function(c) {{ c && c.dispose(); }});
    charts = [];
    var c = getCC();
    var ax = {{axisLine:{{lineStyle:{{color:c.axis}}}},axisLabel:{{color:c.label}},splitLine:{{lineStyle:{{color:c.split}}}}}};
    var tt = {{backgroundColor:c.tBg,borderColor:c.tBd,textStyle:{{color:c.tT,fontSize:12}}}};
    var lg = {{textStyle:{{color:c.label,fontSize:11}},right:10,top:0}};

    var c1 = echarts.init(document.getElementById('chart-level'));
    c1.setOption({{tooltip:Object.assign({{trigger:'item',formatter:'{{b}}: {{c}} ({{d}}%)'}},tt),legend:Object.assign({{data:['严重','错误','警告']}},lg),graphic:[{{type:'group',left:'center',top:'center',children:[{{type:'text',style:{{text:'{a["total_events"]}',fontSize:28,fontWeight:700,fontFamily:'JetBrains Mono',fill:c.label,textAlign:'center',y:0}}}},{{type:'text',style:{{text:'事件',fontSize:11,fill:c.label,textAlign:'center',y:28}}}}]}}],series:[{{type:'pie',radius:['45%','72%'],label:{{formatter:'{{b}}\\n{{c}}条',color:c.label,fontSize:11}},itemStyle:{{borderColor:c.pieBd,borderWidth:2}},data:[{','.join(level_pie_data)}]}}]}});
    charts.push(c1);

    var c2 = echarts.init(document.getElementById('chart-level-bar'));
    c2.setOption({{tooltip:Object.assign({{trigger:'axis'}},tt),legend:Object.assign({{data:['事件数','告警数']}},lg),xAxis:Object.assign({{type:'category',data:[{','.join(level_categories)}]}},ax),yAxis:Object.assign({{type:'value'}},ax),series:[{{name:'事件数',type:'bar',barWidth:20,data:[{','.join(level_bar_events)}],itemStyle:{{color:c.blue,borderRadius:[3,3,0,0]}}}},{{name:'告警数',type:'bar',barWidth:20,data:[{','.join(level_bar_alarms)}],itemStyle:{{color:c.crit,borderRadius:[3,3,0,0]}}}}],grid:{{left:50,right:20,top:30,bottom:40}}}});
    charts.push(c2);

    var c3 = echarts.init(document.getElementById('chart-env'));
    c3.setOption({{tooltip:Object.assign({{trigger:'axis'}},tt),legend:Object.assign({{data:['事件数','告警数']}},lg),xAxis:{{type:'category',data:{json.dumps(env_names, ensure_ascii=False)},axisLabel:{{rotate:30,fontSize:10,color:c.label}},axisLine:{{lineStyle:{{color:c.axis}}}}}},yAxis:Object.assign({{type:'value'}},ax),series:[{{name:'事件数',type:'bar',data:[{','.join(env_events)}],itemStyle:{{color:c.blue,borderRadius:[3,3,0,0]}}}},{{name:'告警数',type:'bar',data:[{','.join(env_alarms)}],itemStyle:{{color:c.crit,borderRadius:[3,3,0,0]}}}}],grid:{{left:50,right:20,top:30,bottom:80}}}});
    charts.push(c3);

    var c4 = echarts.init(document.getElementById('chart-resource-ring'));
    c4.setOption({{tooltip:Object.assign({{trigger:'item',formatter:'{{b}}: {{c}} ({{d}}%)'}},tt),graphic:[{{type:'group',left:'center',top:'center',children:[{{type:'text',style:{{text:'{a["total_events"]}',fontSize:28,fontWeight:700,fontFamily:'JetBrains Mono',fill:c.label,textAlign:'center',y:0}}}},{{type:'text',style:{{text:'事件',fontSize:12,fill:c.label,textAlign:'center',y:30}}}}]}}],series:[{{type:'pie',center:['50%','50%'],radius:['60%','84%'],avoidLabelOverlap:true,label:{{show:false}},emphasis:{{label:{{show:true,fontSize:12,fontWeight:'bold',color:c.label}}}},itemStyle:{{borderColor:c.pieBd,borderWidth:2}},data:[{','.join(resource_data)}]}}]}});
    charts.push(c4);



    var resourceLegendData = [{','.join(resource_data)}];
    var resourceLegendPage = 0;
    var resourceLegendPageSize = 18;
    function renderResourceLegend() {{
        var box = document.getElementById('resource-legend');
        var pager = document.getElementById('resource-legend-pager');
        if (!box || !pager) return;
        var totalPages = Math.max(1, Math.ceil(resourceLegendData.length / resourceLegendPageSize));
        resourceLegendPage = Math.min(resourceLegendPage, totalPages - 1);
        var start = resourceLegendPage * resourceLegendPageSize;
        var items = resourceLegendData.slice(start, start + resourceLegendPageSize);
        box.innerHTML = items.map(function(item) {{
            return '<div class="resource-legend-item" title="' + item.name + '"><span class="resource-legend-dot" style="background:' + item.itemStyle.color + '"></span><span class="resource-legend-name">' + item.name + '</span></div>';
        }}).join('');
        pager.innerHTML = '<button type="button" data-resource-page="prev" ' + (resourceLegendPage === 0 ? 'disabled' : '') + '>‹</button><span>' + (resourceLegendPage + 1) + '/' + totalPages + '</span><button type="button" data-resource-page="next" ' + (resourceLegendPage >= totalPages - 1 ? 'disabled' : '') + '>›</button>';
        pager.querySelectorAll('button[data-resource-page]').forEach(function(btn) {{
            btn.addEventListener('click', function() {{
                if (btn.dataset.resourcePage === 'prev') resourceLegendPage -= 1;
                if (btn.dataset.resourcePage === 'next') resourceLegendPage += 1;
                renderResourceLegend();
            }});
        }});
    }}
    renderResourceLegend();

    setTimeout(function() {{ charts.forEach(function(ch) {{ ch.resize(); }}); }}, 100);

    var resNames = resourceLegendData.map(function(item) {{ return item.name; }});
    var resCounts = resourceLegendData.map(function(item) {{ return item.value; }});

    var c4b = echarts.init(document.getElementById('chart-resource-pareto'));
    var totalRes = resCounts.reduce(function(sum, v) {{ return sum + v; }}, 0) || 1;
    var cumulative = [];
    resCounts.reduce(function(sum, v) {{
        var next = sum + v;
        cumulative.push(Number((next * 100 / totalRes).toFixed(1)));
        return next;
    }}, 0);
    c4b.setOption({{
        tooltip:Object.assign({{trigger:'axis'}},tt),
        legend:Object.assign({{data:['事件数','累计占比']}},lg),
        xAxis:{{type:'category',data:resNames,axisLabel:{{rotate:45,fontSize:10,color:c.label}},axisLine:{{lineStyle:{{color:c.axis}}}}}},
        yAxis:[Object.assign({{type:'value',name:'事件数'}},ax),Object.assign({{type:'value',name:'累计%',min:0,max:100,axisLabel:{{formatter:'{{value}}%'}}}},ax)],
        series:[
            {{name:'事件数',type:'bar',barWidth:14,data:resCounts,itemStyle:{{color:c.blue,borderRadius:[3,3,0,0]}}}},
            {{name:'累计占比',type:'line',yAxisIndex:1,data:cumulative,symbolSize:6,smooth:true,lineStyle:{{color:c.warn,width:2}},itemStyle:{{color:c.warn}},markLine:{{silent:true,symbol:'none',lineStyle:{{color:c.crit,type:'dashed',width:1}},data:[{{yAxis:80,label:{{formatter:'80%'}}}}]}}}}
        ],
        grid:{{left:12,right:42,top:44,bottom:72,containLabel:true}}
    }});
    charts.push(c4b);

    var c5 = echarts.init(document.getElementById('chart-event-top'));
    c5.setOption({{tooltip:Object.assign({{trigger:'axis'}},tt),xAxis:Object.assign({{type:'value'}},ax),yAxis:{{type:'category',data:{json.dumps(list(reversed(event_top_names)), ensure_ascii=False)},axisLabel:{{fontSize:11,color:c.label,margin:8}},axisLine:{{lineStyle:{{color:c.axis}}}}}},series:[{{type:'bar',barWidth:18,data:[{','.join(list(reversed(event_top_values)))}],itemStyle:{{color:c.blue,borderRadius:[0,4,4,0]}}}}],grid:{{left:8,right:12,top:8,bottom:18,containLabel:true}}}});
    charts.push(c5);

    var c6 = echarts.init(document.getElementById('chart-alarm-top'));
    c6.setOption({{tooltip:Object.assign({{trigger:'axis'}},tt),xAxis:Object.assign({{type:'value'}},ax),yAxis:{{type:'category',data:{json.dumps(list(reversed(alarm_top_names)), ensure_ascii=False)},axisLabel:{{fontSize:10,color:c.label,margin:8}},axisLine:{{lineStyle:{{color:c.axis}}}}}},series:[{{type:'bar',barWidth:10,data:[{','.join(list(reversed(alarm_top_values)))}],itemStyle:{{color:c.crit,borderRadius:[0,3,3,0]}}}}],grid:{{left:8,right:12,top:8,bottom:18,containLabel:true}}}});
    charts.push(c6);

{compare_js}
}}
initCharts();

// 分页
var pagers = {{}};
function makePager(name, rows, pagerId, pageSize) {{
    pagers[name] = {{rows: Array.from(rows), pager: document.getElementById(pagerId), page: 1, pageSize: pageSize || 20}};
    renderPager(name);
}}
function renderPager(name) {{
    var p = pagers[name];
    if (!p || !p.pager) return;
    var total = p.rows.length;
    var pages = Math.max(1, Math.ceil(total / p.pageSize));
    if (p.page > pages) p.page = pages;
    var start = (p.page - 1) * p.pageSize;
    var end = start + p.pageSize;
    p.rows.forEach(function(row, idx) {{ row.style.display = (idx >= start && idx < end) ? '' : 'none'; }});
    var buttons = '';
    buttons += '<button data-page="' + (p.page - 1) + '" ' + (p.page === 1 ? 'disabled' : '') + '>‹</button>';
    for (var i = 1; i <= pages; i++) {{
        if (i === 1 || i === pages || Math.abs(i - p.page) <= 2) {{
            buttons += '<button class="' + (i === p.page ? 'active' : '') + '" data-page="' + i + '">' + i + '</button>';
        }} else if (Math.abs(i - p.page) === 3) {{
            buttons += '<span class="page-info">…</span>';
        }}
    }}
    buttons += '<button data-page="' + (p.page + 1) + '" ' + (p.page === pages ? 'disabled' : '') + '>›</button>';
    p.pager.innerHTML = '<span class="page-info">' + total + ' 条 · ' + p.page + '/' + pages + '</span>' + buttons;
    p.pager.querySelectorAll('button[data-page]').forEach(function(btn) {{
        btn.addEventListener('click', function() {{ gotoPage(name, Number(btn.dataset.page)); }});
    }});
}}
function gotoPage(name, page) {{
    var p = pagers[name];
    if (!p) return;
    var pages = Math.max(1, Math.ceil(p.rows.length / p.pageSize));
    p.page = Math.min(Math.max(1, page), pages);
    renderPager(name);
}}
function initPagination() {{
    makePager('detail', document.querySelectorAll('#detail-table tbody tr'), 'pager-detail', Math.min({page_size}, 20));
    makePager('frequent', document.querySelectorAll('#frequent-table tbody tr'), 'pager-frequent', Math.min({page_size}, 20));
    makePager('fix', document.querySelectorAll('[data-page-item="fix"]'), 'pager-fix', 10);
}}

// 筛选
function filterTable() {{
    var env = document.getElementById('filter-env').value;
    var level = document.getElementById('filter-level').value;
    var allRows = Array.from(document.querySelectorAll('#detail-table tbody tr'));
    allRows.forEach(function(row) {{
        var show = true;
        if (env && row.dataset.env !== env) show = false;
        if (level && row.dataset.level !== level) show = false;
        row.dataset.filtered = show ? '1' : '0';
    }});
    pagers.detail.rows = allRows.filter(function(row) {{ return row.dataset.filtered !== '0'; }});
    allRows.forEach(function(row) {{ row.style.display = 'none'; }});
    pagers.detail.page = 1;
    renderPager('detail');
}}
initPagination();

// 自适应
window.addEventListener('resize', function() {{
    charts.forEach(function(c){{ c && c.resize(); }});
}});
"""
