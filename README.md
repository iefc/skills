# Skills

可复用技能集合。入口为各技能目录下的 `SKILL.md`。

## 技能索引

| 技能 | 路径 | 说明 |
|---|---|---|
| [通用文生视频提示词](text-to-video-prompts/SKILL.md) | `text-to-video-prompts/`（仓库根目录） | 不绑定模型或题材；模糊需求澄清、节拍预算、锚人物、结果证据、时间轴、运镜、设定锁、音源约束与反馈修订 |
| [告警追踪](alarm-tracking/SKILL.md) | `alarm-tracking/`（仓库根目录） | 从本地 Prometheus（默认 `http://127.0.0.1:9090`）拉取告警并生成分析 HTML 报告。触发包括「告警追踪」「prometheus 告警」 |

## 目录约定

- `text-to-video-prompts` 放在**项目根目录**，不要放进嵌套的 `skills/` 子目录。
- 后续若新增其他技能，优先同样采用「根目录下独立文件夹 + `SKILL.md`」；除非另有明确约定。
