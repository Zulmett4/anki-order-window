# 知识点出现顺序 · dsh-anki 控制窗口

> Windows 小工具：给 dsh-anki 的私有牌库改「知识点出现顺序」和每日上限，改前自动备份。
> A tiny Windows companion for dsh-anki: edit deck-config new-card gathering / sorting / review order and per-day limits, with automatic backups.

![窗口截图](docs/screenshot.png)

一个本地小窗口，用来改 dsh-anki 私有牌库的「知识点出现顺序」和每日上限。
不改插件安装文件，不碰 DSH 本体，只读写 `collection.anki2`。

## 打开

双击 `open.cmd`（会用 Edge 的应用窗口模式打开，看起来像独立窗口）。

- 首次启动会在后台隐藏拉起本地服务 `http://127.0.0.1:8765/`（日志写 `server.log` / `server.err.log`）。
- 再点一次只会开新窗口，不会重复起服务。
- 不想要 Edge 应用模式：直接用浏览器打开上面的地址即可。

## 能改什么

| 分组 | 含义 |
| --- | --- |
| 收集顺序 `newGatherPriority` | 新卡从牌组里按什么顺序被抽出来：牌组顺序 / 位置升/降 / 随机笔记 / 完全随机 |
| 排序方式 `newSortOrder` | 抽出来后再怎么排：模板顺序 / 不排序 / 模板内随机 / 随机笔记 / 完全随机 |
| 复习顺序 `reviewOrder` | 复习卡顺序：到期、牌组优先、间隔、难度、可提取性、随机、添加顺序等 |
| 新卡 / 天、复习上限 / 天 | 写入 `new.perDay` / `rev.perDay` |

排序按「牌组配置」生效；当前牌库只有 `Default` 一个配置，26 个牌组全用它。
若以后新建了配置，窗口顶部会列出全部配置，可逐个设置。

## 安全与副作用

- 每次「应用修改」前自动备份：`anki-workspace\backups\order-window-<时间戳>.anki2`（SQLite 在线备份，可整库回滚）。
- dsh-anki 的后台 worker 会独占牌库，窗口在读写前会临时停止该 worker（仅限 `dsh-anki\runtime\python.exe` 进程），
  页面下次操作时 dsh-anki 会自动重启它。
- 写入走真实 Anki 核心（`update_config`），`mtime`/`usn` 由核心维护，开 AnkiWeb 同步时能正常上传。

## 文件

- `server.py` — 本地服务 + Anki 核心读写（标准库，无第三方依赖）
- `index.html` — 窗口界面
- `open.cmd` — 启动器（调用 `launch.ps1`）
- `launch.ps1` — 探测端口、起服务、开 Edge 应用窗口
- `patch-anki-ui.mjs` — 给 dsh-anki 的 Anki 页面注入「排序窗口」按钮（幂等）
- `install.ps1` / `uninstall.ps1` — 安装/卸载快捷方式与页面按钮
- `capture.ps1` / `reload.ps1` / `click.ps1` / `dsh-reload.ps1` — 开发用：截图、刷新、点击

## 安装到其他电脑 / 分享给别人

1. 把整个 `anki-order-window` 文件夹复制过去（或解压 `dist\anki-order-window.zip`）。
2. 右键 `install.ps1` →「使用 PowerShell 运行」，它会：
   - 在桌面创建「知识点排序窗口」快捷方式；
   - 在启动项放一个后台服务快捷方式（开机自动起服务，浏览器按钮点开即用）；
   - 给 `dsh-anki` 的 Anki 页面头部注入「排序窗口」按钮（需要 DSH 里 `node` 可用；不想要可加 `-NoPatch`）。
3. 打开 DSH（或刷新页面）后，Anki 面板顶部会出现「排序窗口」按钮。

卸载：`uninstall.ps1` 会删快捷方式、还原 `client.js`、停掉本地服务。

> 插件升级后 `client.js` 会被覆盖，重跑一次 `node patch-anki-ui.mjs` 即可恢复按钮。

## 排错

- 提示「找不到 Anki 运行时」：设置环境变量 `DSH_ANKI_PLUGIN` 指向插件目录。
- 提示「牌库被占用」：关掉正在复习的 Anki 页面后重试，或直接在窗口点「重新读取」。
- 端口被占：`set ANKI_ORDER_PORT=8766` 后再双击 `open.cmd`（窗口内仍是 8765 以外的端口自动生效）。
- 打不开页面：先看 `server.err.log`；也可以手动跑
  `"%USERPROFILE%\.dsh\profiles\desktop\node_modules\@nanoshiki\dsh-anki\runtime\python.exe" server.py --port 8765`。
- 只允许一个服务实例；重复双击不会起第二个（重复实例会抢牌库锁，导致「牌库被占用」）。
