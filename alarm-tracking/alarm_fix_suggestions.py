"""告警修复建议库"""

SUGGESTIONS = {
    "节点磁盘使用率过高": {
        "排查": [
            "1. SSH 到节点，`df -h` 确认各挂载点使用率",
            "2. `du -sh /* | sort -rh | head -20` 定位大目录",
            "3. 检查日志文件：`find /var/log -size +100M`",
            "4. 检查容器残留：`docker system df`",
        ],
        "修复": [
            "• 清理过期日志：`find /var/log -name '*.log' -mtime +7 -delete`",
            "• 清理 Docker：`docker system prune -af`",
            "• 扩容磁盘：联系基础设施团队扩容 /data 分区",
            "• 配置 logrotate 防止日志无限增长",
        ],
    },
    "节点内存使用率增长过快": {
        "排查": [
            "1. `free -h` 确认内存使用",
            "2. `ps aux --sort=-%mem | head -20` 定位高内存进程",
            "3. `dmesg | grep -i oom` 检查 OOM 记录",
            "4. 检查 Pod 资源限制是否设置",
        ],
        "修复": [
            "• 为 Pod 设置 requests/limits 内存限制",
            "• 扩容节点内存或增加节点数",
            "• 排查内存泄漏：检查应用日志和 pprof",
            "• 考虑启用 swap（谨慎，K8s 默认禁用）",
        ],
    },
    "节点负载过高": {
        "排查": [
            "1. `uptime` / `top` 确认负载和 CPU 使用",
            "2. `ps aux --sort=-%cpu | head -20` 定位高 CPU 进程",
            "3. 检查是否有突发流量或定时任务",
            "4. 检查节点 CPU 核数是否匹配负载",
        ],
        "修复": [
            "• 扩容：增加节点数分担负载",
            "• 限流：对高负载服务配置 rate limit",
            "• 优化：检查慢查询、低效算法",
            "• 调度：使用 node affinity 分散负载",
        ],
    },
    "mysql查询缓存使用率过高": {
        "排查": [
            "1. `SHOW STATUS LIKE 'Qcache%';` 查看缓存状态",
            "2. `SHOW PROCESSLIST;` 检查慢查询",
            "3. 检查 query_cache_size 配置",
            "4. 分析慢查询日志",
        ],
        "修复": [
            "• 增大 query_cache_size（注意：MySQL 8.0 已移除查询缓存）",
            "• 优化频繁全表扫描的 SQL",
            "• 添加合适索引",
            "• 考虑引入外部缓存（Redis）",
        ],
    },
    "Pod重启次数过多": {
        "排查": [
            "1. `kubectl describe pod <pod>` 查看 Restart Count 和 Last State",
            "2. `kubectl logs <pod> --previous` 查看上次崩溃日志",
            "3. 检查 OOMKilled、CrashLoopBackOff 原因",
            "4. 检查健康检查配置是否合理",
        ],
        "修复": [
            "• OOMKilled：增大内存 limits",
            "• CrashLoopBackOff：修复应用启动错误",
            "• 健康检查失败：调整 initialDelaySeconds / timeoutSeconds",
            "• 镜像拉取失败：检查镜像地址和拉取凭证",
        ],
    },
    "CPU使用率过高": {
        "排查": [
            "1. `top -p <pid>` 确认进程 CPU 使用",
            "2. 检查是否有死循环或计算密集任务",
            "3. 检查 GC 频率（Java/Go 应用）",
        ],
        "修复": [
            "• 增大 CPU limits",
            "• 优化代码：减少计算密集操作",
            "• 水平扩容：增加 Pod 副本数",
        ],
    },
}

DEFAULT_SUGGESTION = {
    "排查": [
        "1. 查看告警描述中的具体指标和当前值",
        "2. 登录监控平台确认告警状态",
        "3. 检查相关资源最近变更记录",
    ],
    "修复": [
        "• 根据告警描述定位具体问题",
        "• 参考运维知识库中对应场景的处理方案",
        "• 如无法解决，升级到基础设施团队",
    ],
}


def get_suggestion(alarm_rule_name: str) -> dict:
    """根据告警规则名匹配修复建议"""
    for key, value in SUGGESTIONS.items():
        if key in alarm_rule_name:
            return value
    return DEFAULT_SUGGESTION
