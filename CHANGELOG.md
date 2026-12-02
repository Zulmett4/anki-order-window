# Changelog

## 1.0.0 — 2026-12-03

- 首个版本：独立窗口修改 dsh-anki 私有牌库的牌组配置（收集顺序、排序方式、复习顺序、新卡/复习上限）。
- 写入前自动 SQLite 在线备份到 `anki-workspace/backups/order-window-<时间戳>.anki2`。
- 自动暂停 dsh-anki 后台 worker 解决牌库独占锁问题，写完由 dsh-anki 自动重启。
- 单实例保护、60 秒请求超时与友好错误提示。
- `install.ps1` / `uninstall.ps1`：桌面快捷方式、开机自启服务、Anki 页面「排序窗口」按钮注入。
