"""启动入口、HTTP 服务与 JSON API。

只绑定 127.0.0.1，启动后自动打开浏览器。不直接拼接 SQL，
不输出敏感信息，不执行进程 kill/restart。
"""

import json
import os
import sys
import threading
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import locations as loc_mod
import routing_store as rs

WEB_DIR = Path(__file__).resolve().parent / "web"
DEFAULT_PORT = 8321

_server = None

store = loc_mod.LocationStore()


class ApiError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def _err(code, message, status=400):
    return status, {"code": code, "message": message}


def _ok(payload):
    return 200, payload


def _convert_error(e):
    if isinstance(e, (loc_mod.LocationError, rs.RoutingError)):
        return _err(e.code, e.message)
    if isinstance(e, ApiError):
        return _err(e.code, e.message, e.status)
    return _err("internal", f"内部错误：{type(e).__name__}: {e}", 500)


# ---------- 业务编排 ----------

def api_state():
    config = store.load()
    last_id = config["last_location_id"]
    last_backup = None
    if last_id:
        last_backup = rs.latest_backup_time(store.backup_root, last_id)
    return _ok({
        "locations": config["locations"],
        "last_location_id": last_id,
        "v2rayn_running": rs.is_v2rayn_running(),
        "last_backup_at": last_backup,
        "data_dir": str(store.data_dir),
    })


def api_locations_list():
    return _ok({"locations": store.list_locations()})


def api_location_create(body):
    name = body.get("name")
    input_path = body.get("input_path")
    if not input_path or not str(input_path).strip():
        raise ApiError("missing_input", "请填写 v2rayN 位置路径")
    entry = store.add_location(name, str(input_path))
    return _ok({"location": entry})


def api_location_update(location_id, body):
    entry = store.update_location(
        location_id,
        name=body.get("name"),
        input_path=body.get("input_path"),
    )
    return _ok({"location": entry})


def api_location_delete(location_id):
    store.delete_location(location_id)
    return _ok({"deleted": True})


def api_location_select(location_id):
    entry = store.select_location(location_id)
    return _ok({"location": entry})


def api_scan_common():
    found = loc_mod.scan_common_locations()
    return _ok({"candidates": found})


def _load_profiles(db_path):
    conn = rs.connect_ro(db_path)
    try:
        rows = rs.fetch_routing_rows(conn)
    finally:
        conn.close()
    profiles = []
    for row in rows:
        try:
            rules = rs.parse_ruleset(row)
            parse_error = None
        except rs.RoutingError as e:
            rules = []
            parse_error = e.message
        remarks = row.get("Remarks") or ""
        profiles.append({
            "id": str(row.get("Id") or ""),
            "remarks": remarks,
            "rule_num_reported": row.get("RuleNum"),
            "rule_count": len(rules),
            "is_active": row.get("IsActive") not in (0, None, "0", ""),
            "is_managed_copy": remarks.endswith(rs.MANAGED_SUFFIX),
            "parse_error": parse_error,
            "_row": row,
            "_rules": rules,
        })
    return profiles


def api_inspect(body):
    location_id = body.get("location_id")
    if not location_id:
        raise ApiError("missing_input", "缺少 location_id")
    loc = store.require_location(location_id)
    db_path = loc["resolved_db_path"]
    if not Path(db_path).is_file():
        raise ApiError("db_missing", f"数据库文件不存在：{db_path}；该位置可能已移动，请编辑位置路径")

    profiles = _load_profiles(db_path)
    managed_map = store.find_managed_by_location(location_id)
    managed_ids = {v.get("managed_profile_id") for v in managed_map.values()}
    for p in profiles:
        if p["id"].lower() in {str(m).lower() for m in managed_ids if m}:
            p["is_managed_copy"] = True

    detail = None
    profile_id = body.get("profile_id")
    if profile_id:
        target = None
        for p in profiles:
            if p["id"].lower() == str(profile_id).lower():
                target = p
                break
        if target is None:
            raise ApiError("profile_missing", "指定的路由方案不存在，请刷新后重试")

        if not target["is_managed_copy"]:
            info = managed_map.get(store.managed_key(location_id, target["id"]))
            managed_id = (info or {}).get("managed_profile_id")
            candidates = []
            for p in profiles:
                if managed_id and p["id"].lower() == str(managed_id).lower():
                    candidates.append(p)
                    break
            if not candidates:
                expected = target["remarks"] + rs.MANAGED_SUFFIX
                candidates = [p for p in profiles if p["remarks"] == expected]
            if len(candidates) == 1:
                target = candidates[0]

        source_rules = []
        managed_rule_id = None
        source_remarks = None
        for key, info in managed_map.items():
            if str(info.get("managed_profile_id") or "").lower() == target["id"].lower():
                managed_rule_id = info.get("managed_rule_id")
                source_remarks = info.get("source_remarks")
                src_id = key.split(":", 1)[1]
                for p in profiles:
                    if p["id"].lower() == src_id.lower():
                        source_rules = p["_rules"]
                        break
                break
        if not source_rules and target["is_managed_copy"]:
            expected_source = target["remarks"][:-len(rs.MANAGED_SUFFIX)] if target["remarks"].endswith(rs.MANAGED_SUFFIX) else None
            if expected_source:
                for p in profiles:
                    if p["remarks"] == expected_source:
                        source_rules = p["_rules"]
                        source_remarks = source_remarks or p["remarks"]
                        break
        if not source_rules and not target["is_managed_copy"]:
            source_rules = target["_rules"]

        classified = rs.classify_rules(target["_rules"], source_rules, managed_rule_id)
        rules_view = []
        script_domains = []
        for item in classified:
            rule = item["rule"]
            domains = rs.rule_get(rule, "domain") or []
            ips = rs.rule_get(rule, "ip") or rs.rule_get(rule, "Ip") or []
            if item["category"] == "script":
                script_domains = [d.split(":", 1)[1] if isinstance(d, str) and d.startswith("domain:") else d for d in domains]
            rules_view.append({
                "category": item["category"],
                "remarks": rs.rule_get(rule, "remarks"),
                "outboundTag": rs.rule_get(rule, "outboundTag"),
                "enabled": rs.rule_get(rule, "enabled"),
                "domain_summary": ", ".join(str(d) for d in domains[:6]) + ("…" if len(domains) > 6 else ""),
                "ip_summary": ", ".join(str(d) for d in ips[:6]) + ("…" if len(ips) > 6 else ""),
                "domain_count": len(domains),
            })
        detail = {
            "profile_id": target["id"],
            "remarks": target["remarks"],
            "is_managed_copy": target["is_managed_copy"],
            "source_remarks": source_remarks,
            "rules": rules_view,
            "script_domains": script_domains,
        }

    for p in profiles:
        p.pop("_row", None)
        p.pop("_rules", None)
    return _ok({
        "location": loc,
        "db_path": db_path,
        "v2rayn_running": rs.is_v2rayn_running(),
        "profiles": profiles,
        "detail": detail,
    })


def api_apply(body):
    location_id = body.get("location_id")
    source_profile_id = body.get("source_profile_id")
    sites = body.get("sites")
    if not location_id or not source_profile_id:
        raise ApiError("missing_input", "缺少位置或源路由方案，请先在页面上选择")
    if not isinstance(sites, list) or any(not isinstance(s, str) for s in sites):
        raise ApiError("invalid_sites", "sites 必须是字符串数组")
    if body.get("confirm") is not True:
        raise ApiError("confirm_required", "写入真实 v2rayN 数据库前必须确认目标与后果")
    if rs.is_v2rayn_running() and body.get("risk_acknowledged") is not True:
        raise ApiError(
            "v2rayn_running",
            "检测到 v2rayN 正在运行。建议先关闭 v2rayN 再写入；如确需继续，请勾选“我已了解风险”后重试",
        )
    loc = store.require_location(location_id)
    result = rs.apply_sites(
        loc["resolved_db_path"], store, location_id, source_profile_id, sites, store.backup_root
    )
    result["restart_notice"] = "写入完成。需要重启 v2rayN 或在 v2rayN 中重新切换路由方案后才会生效。"
    return _ok(result)


def api_restore(body):
    location_id = body.get("location_id")
    source_profile_id = body.get("source_profile_id")
    if not location_id or not source_profile_id:
        raise ApiError("missing_input", "缺少位置或原路由方案，无法恢复")
    if "delete_managed" not in body or not isinstance(body.get("delete_managed"), bool):
        raise ApiError("choice_required", "必须明确选择删除或保留托管副本后才能恢复")
    if body.get("confirm") is not True:
        raise ApiError("confirm_required", "恢复会修改真实 v2rayN 数据库，必须先确认")
    if rs.is_v2rayn_running() and body.get("risk_acknowledged") is not True:
        raise ApiError(
            "v2rayn_running",
            "检测到 v2rayN 正在运行。建议先关闭 v2rayN 再操作；如确需继续，请勾选“我已了解风险”后重试",
        )
    loc = store.require_location(location_id)
    result = rs.restore_baseline(
        loc["resolved_db_path"], store, location_id, source_profile_id,
        body["delete_managed"], store.backup_root,
    )
    result["restart_notice"] = "恢复完成。需要重启 v2rayN 或在 v2rayN 中重新切换路由方案后才会生效。"
    return _ok(result)


# ---------- HTTP 层 ----------

class Handler(BaseHTTPRequestHandler):
    server_version = "v2rayn-route-webui/0.1"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        try:
            if sys.stderr is not None:
                sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))
        except Exception:
            pass

    def _send_json(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_static(self, path):
        mapping = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/favicon.ico": ("favicon.ico", "image/x-icon"),
        }
        item = mapping.get(path)
        if item is None:
            self._send_json(404, {"code": "not_found", "message": "页面不存在"})
            return
        target = WEB_DIR / item[0]
        try:
            data = target.read_bytes()
        except OSError:
            self._send_json(404, {"code": "not_found", "message": "静态资源缺失"})
            return
        self.send_response(200)
        self.send_header("Content-Type", item[1])
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ApiError("bad_json", "请求体不是合法 JSON")

    def _dispatch(self, method, path, body=None):
        if method == "GET" and path == "/api/state":
            return api_state()
        if method == "GET" and path == "/api/locations":
            return api_locations_list()
        if method == "POST" and path == "/api/locations":
            return api_location_create(body)
        if method == "POST" and path == "/api/locations/scan-common":
            return api_scan_common()
        if method == "POST" and path == "/api/locations/verify":
            return _ok({"resolved_db_path": loc_mod.resolve_db_path((body or {}).get("input_path"))})
        if path.startswith("/api/locations/"):
            rest = path[len("/api/locations/"):]
            if rest.endswith("/select") and method == "POST":
                return api_location_select(rest[:-len("/select")])
            if method == "PUT":
                return api_location_update(rest, body)
            if method == "DELETE":
                return api_location_delete(rest)
        if method == "POST" and path == "/api/inspect":
            return api_inspect(body)
        if method == "POST" and path == "/api/apply":
            return api_apply(body)
        if method == "POST" and path == "/api/restore":
            return api_restore(body)
        if method == "POST" and path == "/api/shutdown":
            return api_shutdown()
        return _err("not_found", "接口不存在", 404)

    def _handle_api(self, method):
        path = self.path.split("?", 1)[0]
        try:
            body = self._read_body() if method in ("POST", "PUT") else {}
            status, payload = self._dispatch(method, path, body)
        except Exception as e:
            status, payload = _convert_error(e)
        self._send_json(status, payload)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path.startswith("/api/"):
            self._handle_api("GET")
        else:
            self._send_static(path)

    def do_POST(self):
        self._handle_api("POST")

    def do_PUT(self):
        self._handle_api("PUT")

    def do_DELETE(self):
        self._handle_api("DELETE")


def api_shutdown():
    if _server is None:
        raise ApiError("shutdown_unavailable", "服务实例不可用，无法通过接口关闭")
    threading.Timer(0.4, _server.shutdown).start()
    return _ok({"message": "后台服务正在关闭"})


def _probe_existing(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return isinstance(data, dict) and "locations" in data and "data_dir" in data
    except Exception:
        return False


def main():
    global _server
    # pythonw.exe 无控制台：stdout/stderr 为 None，请求日志与 print 必须先重定向，
    # 否则处理器线程在写日志时崩溃、连接空响应。
    for stream_name in ("stdout", "stderr"):
        if getattr(sys, stream_name) is None:
            setattr(sys, stream_name, open(os.devnull, "w", encoding="utf-8", errors="replace"))
    # 先探测后绑定：Windows 上 SO_REUSEADDR 允许重复绑定同一端口，
    # 依靠 bind 失败判断单例在本平台不可靠。
    if _probe_existing(DEFAULT_PORT):
        url = f"http://127.0.0.1:{DEFAULT_PORT}/"
        print(f"服务已在运行：{url}，不重复启动，直接打开页面。")
        webbrowser.open(url)
        return 0
    try:
        server = ThreadingHTTPServer(("127.0.0.1", DEFAULT_PORT), Handler)
    except OSError as e:
        print(f"无法绑定本地端口 {DEFAULT_PORT}：{e}；端口可能被其他程序占用。", file=sys.stderr)
        return 1
    _server = server
    host, port = server.server_address[:2]
    url = f"http://127.0.0.1:{port}/"
    print(f"v2rayN 路由管理 WebUI 已启动：{url}")
    print("按 Ctrl+C 停止服务。")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        server.server_close()
        _server = None
    return 0


if __name__ == "__main__":
    sys.exit(main())
