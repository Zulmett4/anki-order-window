"""知识点出现顺序 · dsh-anki 控制窗口（本地服务端）

用法：python server.py --port 8765
- GET  /api/state   读取当前牌组配置
- POST /api/apply   写入排序与每日上限（写入前自动备份）
- GET  /            控制面板页面

说明：dsh-anki 的 Python worker 会独占打开牌库，因此本程序在读写前会
临时停止该 worker（仅限插件自带 runtime/python.exe 进程），随后 dsh-anki
会在页面下次操作时自动重启它。
"""

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- 路径解析
def resolve_plugin():
    env = os.environ.get("DSH_ANKI_PLUGIN")
    if env and os.path.isdir(env):
        return env
    candidates = [
        os.path.join(os.environ.get("USERPROFILE", ""), ".dsh", "profiles", "desktop",
                     "node_modules", "@nanoshiki", "dsh-anki"),
        r"C:\Users\Administrator\.dsh\profiles\desktop\node_modules\@nanoshiki\dsh-anki",
    ]
    for path in candidates:
        if os.path.isdir(os.path.join(path, "core", "anki")):
            return path
    raise SystemExit("找不到 dsh-anki 插件目录，请设置环境变量 DSH_ANKI_PLUGIN")


PLUGIN = resolve_plugin()
CORE = os.path.join(PLUGIN, "core")
RUNTIME = os.path.join(PLUGIN, "runtime", "python.exe")
PROFILE_DATA = os.environ.get("DSH_ANKI_DATA") or os.path.join(
    os.path.dirname(os.path.dirname(PLUGIN)), "..", "data", "anki-workspace")
WORKSPACE = os.path.abspath(PROFILE_DATA)
COLLECTION = os.path.join(WORKSPACE, "collection.anki2")
BACKUPS = os.path.join(WORKSPACE, "backups")

sys.path.insert(0, CORE)

# ---------------------------------------------------------------- 枚举映射
GATHER = [
    (0, "按牌组顺序（默认，同笔记的卡相邻）"),
    (1, "按卡片位置升序（位置小的先出现）"),
    (2, "按卡片位置降序（位置大的先出现）"),
    (5, "按牌组顺序，各牌组内随机笔记"),
    (3, "随机笔记（全库随机挑笔记，同笔记相邻）"),
    (4, "完全随机（每张卡独立随机）"),
]
SORT = [
    (0, "按模板顺序（默认）"),
    (1, "不排序（保持收集顺序）"),
    (2, "模板顺序，同模板内随机"),
    (3, "随机笔记顺序，笔记内按模板"),
    (4, "完全随机"),
]
REVIEW = [
    (0, "按到期顺序（默认）"),
    (1, "按到期，同天按牌组"),
    (2, "牌组优先，再按到期"),
    (3, "间隔升序（短间隔先出现）"),
    (4, "间隔降序（长间隔先出现）"),
    (5, "难度升序（容易的先出现）"),
    (6, "难度降序（难的后出现）"),
    (7, "可提取性升序（FSRS）"),
    (11, "可提取性降序（FSRS）"),
    (12, "相对逾期程度"),
    (8, "随机"),
    (9, "按添加顺序"),
    (10, "按添加逆序"),
]
ALLOWED = {
    "newGatherPriority": {v for v, _ in GATHER},
    "newSortOrder": {v for v, _ in SORT},
    "reviewOrder": {v for v, _ in REVIEW},
    "newPerDay": set(range(0, 100000)),
    "revPerDay": set(range(0, 100000)),
}
DEFAULTS = {"newGatherPriority": 0, "newSortOrder": 0, "reviewOrder": 0}

_lock = threading.RLock()

# ---------------------------------------------------------------- worker 控制
def worker_pids():
    if not os.path.exists(RUNTIME):
        return []
    script = (
        "Get-Process python -ErrorAction SilentlyContinue | "
        "Where-Object { $_.Path -eq '%s' } | ForEach-Object { $_.Id }" % RUNTIME
    )
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                             capture_output=True, text=True, timeout=25)
        return [int(x) for x in out.stdout.split() if x.strip().isdigit()]
    except Exception:
        return []


def stop_workers(force=False):
    """停止插件 worker；返回被停止的 pid 列表（不含本进程）。"""
    stopped = []
    for pid in worker_pids():
        if pid == os.getpid():
            continue
        try:
            subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Stop-Process -Id %d -Force" % pid],
                           capture_output=True, text=True, timeout=20)
            stopped.append(pid)
        except Exception:
            pass
    return stopped


def _open_collection():
    from anki.collection import Collection
    from anki._backend import RustBackend
    return Collection(COLLECTION, backend=RustBackend(langs=["zh", "en"]))


class CollectionBusy(Exception):
    pass


def with_collection(fn, attempts=8):
    """在独占打开牌库的前提下执行 fn(col)，自动让出被 worker 占用的锁。"""
    with _lock:
        last = None
        for _ in range(attempts):
            col = None
            try:
                col = _open_collection()
            except Exception as exc:  # "Anki already open, or media currently syncing."
                last = exc
                stop_workers()
                time.sleep(0.5)
                continue
            try:
                return fn(col)
            finally:
                try:
                    col.close()
                except Exception:
                    pass
        raise CollectionBusy(str(last) if last else "无法打开牌库")


# ---------------------------------------------------------------- 业务逻辑
def configs_payload(col):
    configs = []
    for conf in col.decks.all_config():
        configs.append({
            "id": conf["id"],
            "name": conf["name"],
            "newPerDay": conf["new"].get("perDay"),
            "revPerDay": conf["rev"].get("perDay"),
            "newGatherPriority": conf.get("newGatherPriority"),
            "newSortOrder": conf.get("newSortOrder"),
            "reviewOrder": conf.get("reviewOrder"),
        })
    decks = {}
    for deck in col.decks.all():
        cid = deck.get("conf")
        decks.setdefault(str(cid), []).append(deck["name"])
    for conf in configs:
        conf["decks"] = decks.get(str(conf["id"]), [])
    return configs


def read_state():
    payload = with_collection(lambda col: {
        "collection": COLLECTION,
        "configs": configs_payload(col),
    })
    payload.update({
        "options": {
            "newGatherPriority": GATHER,
            "newSortOrder": SORT,
            "reviewOrder": REVIEW,
        },
        "defaults": DEFAULTS,
    })
    return payload


def backup_collection():
    os.makedirs(BACKUPS, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(BACKUPS, "order-window-%s.anki2" % stamp)
    src = sqlite3.connect(COLLECTION, timeout=15)
    try:
        dst = sqlite3.connect(dest)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    return dest


def apply_settings(body):
    updates = {}
    for key in ("newGatherPriority", "newSortOrder", "reviewOrder", "newPerDay", "revPerDay"):
        if key in body and body[key] is not None and body[key] != "":
            value = int(body[key])
            if value not in ALLOWED[key]:
                raise ValueError("非法取值：%s=%s" % (key, value))
            updates[key] = value
    if not updates:
        raise ValueError("没有需要修改的项目")
    target = body.get("configId", "all")
    if target != "all":
        target = int(target)

    backup = backup_collection()

    def mutate(col):
        changed = []
        for conf in col.decks.all_config():
            if target != "all" and conf["id"] != target:
                continue
            before = {k: conf.get(k) for k in ("newGatherPriority", "newSortOrder", "reviewOrder")}
            before["newPerDay"] = conf["new"].get("perDay")
            before["revPerDay"] = conf["rev"].get("perDay")
            if "newGatherPriority" in updates:
                conf["newGatherPriority"] = updates["newGatherPriority"]
            if "newSortOrder" in updates:
                conf["newSortOrder"] = updates["newSortOrder"]
            if "reviewOrder" in updates:
                conf["reviewOrder"] = updates["reviewOrder"]
            if "newPerDay" in updates:
                conf["new"]["perDay"] = updates["newPerDay"]
            if "revPerDay" in updates:
                conf["rev"]["perDay"] = updates["revPerDay"]
            col.decks.update_config(conf)
            changed.append({"id": conf["id"], "name": conf["name"], "before": before})
        return changed

    changed = with_collection(mutate)
    state = read_state()
    return {"backup": backup, "changed": changed, "state": state}


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "AnkiOrderWindow/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            try:
                with open(os.path.join(HERE, "index.html"), "rb") as fh:
                    self._send(200, fh.read(), "text/html; charset=utf-8")
            except OSError as exc:
                self._send(500, {"error": str(exc)})
            return
        if path == "/api/state":
            try:
                self._send(200, read_state())
            except CollectionBusy as exc:
                self._send(503, {"error": "牌库被占用：%s" % exc})
            except Exception as exc:
                self._send(500, {"error": "%s: %s" % (type(exc).__name__, exc)})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/apply":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            self._send(400, {"error": "请求体不是合法 JSON"})
            return
        try:
            self._send(200, apply_settings(body))
        except ValueError as exc:
            self._send(400, {"error": str(exc)})
        except CollectionBusy as exc:
            self._send(503, {"error": "牌库被占用：%s" % exc})
        except Exception as exc:
            self._send(500, {"error": "%s: %s" % (type(exc).__name__, exc)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=int(os.environ.get("ANKI_ORDER_PORT", 8765)))
    parser.add_argument("--open-browser", action="store_true")
    args = parser.parse_args()
    if not os.path.exists(COLLECTION):
        raise SystemExit("找不到牌库：%s" % COLLECTION)
    import socket
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        probe.bind(("127.0.0.1", args.port))
    except OSError:
        print("端口 %d 已被占用（窗口已在运行），直接打开页面。" % args.port, flush=True)
        if args.open_browser:
            import webbrowser
            webbrowser.open("http://127.0.0.1:%d/" % args.port)
        return
    finally:
        probe.close()

    class Server(ThreadingHTTPServer):
        allow_reuse_address = False

    httpd = Server(("127.0.0.1", args.port), Handler)
    url = "http://127.0.0.1:%d/" % args.port
    print("知识点出现顺序窗口已启动：%s" % url, flush=True)
    if args.open_browser:
        import webbrowser
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
