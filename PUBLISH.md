# 发布清单（GitHub）

仓库已在本机初始化并打好 tag，只差「能连上 GitHub」这一步。

- 当前 HEAD：`16046d1 feat: 知识点排序窗口 1.0.0`
- tag：`v1.0.0`
- 发布包：`dist/anki-order-window-1.0.0.zip`（由 `git archive` 生成，含 `docs/screenshot.png`）
- 校验：`dist/SHA256SUMS.txt`

## 先决条件

这台机器访问 `github.com` 连接超时（DNS 解析到 199.59.148.9，但 HTTPS 全 0，系统无代理、7890/1080 等端口未监听）。
先开启任意可用代理（Clash/v2ray/公司代理），或在能上网的机器上执行下面的命令。

## 一条命令推送（推荐）

```powershell
.\push.ps1 -Repo https://github.com/<你的账号>/anki-order-window -Token ghp_xxxxxxxx -Proxy http://127.0.0.1:7890
```

- 没有代理就省略 `-Proxy`；不想把 token 写进命令就用 `$env:GITHUB_TOKEN`。
- token 只需 `repo` 权限；用完可在 GitHub 设置里撤销。
- 脚本会：`git branch -M main` → 设置 origin → 推 main → 推 tags → 把 origin 还原成无 token 地址。

## 手动等价命令

```bash
cd /g/AI/anki-order-window
git branch -M main
git remote add origin https://github.com/<你的账号>/anki-order-window.git
git push -u origin main
git push origin --tags
```

## 建议的仓库设置

- 描述：`Windows 小工具：修改 dsh-anki 私有牌库的知识点出现顺序与每日上限，自动备份`
- Topics：`anki` `dsh` `deck-config` `fsrs` `windows` `python` `study`
- 勾选 Issues；不需要 Actions。

## Release v1.0.0

标题：`v1.0.0 首个版本`

正文：

```markdown
首个版本：给 dsh-anki 私有牌库改「知识点出现顺序」和每日上限的 Windows 小窗口。

- 收集顺序 / 排序方式 / 复习顺序 / 新卡-复习每日上限，一次改完
- 写入前自动 SQLite 在线备份到 anki-workspace/backups/order-window-<时间戳>.anki2
- 自动暂停并等 dsh-anki 重启 worker，解决牌库独占锁
- install.ps1：桌面快捷方式 + 开机自启服务 + Anki 页面「排序窗口」按钮
- 单实例保护、60 秒超时、中文错误提示
```

附件上传：`dist/anki-order-window-1.0.0.zip`。

## 发布后自检

1. 全新目录 `git clone` → 双击 `install.ps1` → 桌面出现「知识点排序窗口」。
2. 打开窗口能读到 26 个牌组、Default 配置、40/400。
3. 改一次顺序 → 页面顶部提示里出现备份文件名 → DSH 的 Anki 页面仍能正常复习。
