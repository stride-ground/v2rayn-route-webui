"""v2rayN 位置解析与工具自身配置持久化。

只负责位置管理与 config.json CRUD，不读取路由规则内容，不全盘扫描磁盘。
所有文件读写显式 UTF-8，配置写入原子化。
"""

import functools
import json
import os
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

DB_FILENAME = "guiNDB.db"
CONFIG_VERSION = 1


class LocationError(Exception):
    """位置相关错误，message 为面向用户的中文描述。"""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def _now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def default_data_dir():
    override = os.environ.get("V2RAYN_ROUTE_WEBUI_DATA_DIR")
    if override:
        return Path(override)
    local = os.environ.get("LOCALAPPDATA")
    if local:
        return Path(local) / "v2rayn-route-webui"
    return Path.home() / ".v2rayn-route-webui"


def resolve_db_path(input_path):
    """把用户输入解析到唯一 guiNDB.db；无法唯一解析时抛出 LocationError。

    候选顺序：
      <input>/guiNDB.db
      <input>/guiConfigs/guiNDB.db
      <input> 本身即 guiNDB.db
      <input> 的父目录/guiConfigs/guiNDB.db（输入 v2rayN.exe 时）
    """
    if not input_path or not str(input_path).strip():
        raise LocationError("empty_input", "路径为空，请输入或选择 v2rayN 位置")
    raw = str(input_path).strip().strip('"')
    p = Path(os.path.expanduser(raw))
    if not p.exists():
        raise LocationError("not_found", f"路径不存在：{raw}")

    candidates = []
    if p.is_dir():
        candidates.append(p / DB_FILENAME)
        candidates.append(p / "guiConfigs" / DB_FILENAME)
    else:
        if p.name.lower() == DB_FILENAME.lower():
            candidates.append(p)
        candidates.append(p.parent / "guiConfigs" / DB_FILENAME)

    hits = []
    seen = set()
    for c in candidates:
        try:
            key = str(c.resolve()).lower()
        except OSError:
            key = str(c).lower()
        if key in seen:
            continue
        seen.add(key)
        if c.is_file():
            hits.append(c)

    if len(hits) == 1:
        return str(hits[0].resolve())
    if not hits:
        raise LocationError(
            "no_db",
            f"在 {raw} 及其 guiConfigs 子目录中都没有找到 {DB_FILENAME}；"
            "请确认这是 v2rayN 程序目录、数据目录、guiConfigs 目录或数据库文件本身",
        )
    raise LocationError(
        "ambiguous",
        f"{raw} 下找到多个可能的 {DB_FILENAME}，无法唯一确定，请直接指定数据库文件或 guiConfigs 目录",
    )


def default_scan_candidates():
    """扫描常见位置的候选清单：只含明确小范围候选，不全盘扫描。"""
    candidates = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(Path(local) / "v2rayN" / "guiConfigs" / DB_FILENAME)
    return candidates


def scan_common_locations(extra_candidates=None):
    """检查明确候选列表，返回存在的 db 路径列表。extra_candidates 用于测试注入。"""
    candidates = extra_candidates if extra_candidates is not None else default_scan_candidates()
    found = []
    for c in candidates:
        c = Path(c)
        if c.is_file():
            found.append(str(c.resolve()))
    return found


def _locked(fn):
    @functools.wraps(fn)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return fn(self, *args, **kwargs)
    return wrapper


class LocationStore:
    """工具自身 config.json 的读写与位置/managed_profiles 管理。"""

    def __init__(self, data_dir=None):
        self.data_dir = Path(data_dir) if data_dir else default_data_dir()
        self.config_path = self.data_dir / "config.json"
        self.backup_root = self.data_dir / "backups"
        # ThreadingHTTPServer 并发请求下的 read-modify-write 竞态防护：
        # 任何 mutator 必须持锁横跨 load->修改->save 全程，否则并发写会丢数据。
        self._lock = threading.RLock()

    def _empty_config(self):
        return {
            "version": CONFIG_VERSION,
            "last_location_id": None,
            "locations": [],
            "managed_profiles": {},
        }

    def load(self):
        if not self.config_path.is_file():
            return self._empty_config()
        try:
            with open(self.config_path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            raise LocationError("config_corrupt", f"工具配置文件损坏或不可读：{self.config_path}（{e}）")
        config = self._empty_config()
        config.update({k: v for k, v in data.items() if k in config})
        return config

    def save(self, config):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix="config-", suffix=".tmp", dir=str(self.data_dir))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
                f.write("\n")
            os.replace(tmp, self.config_path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def list_locations(self):
        return list(self.load()["locations"])

    def get_location(self, location_id):
        for loc in self.load()["locations"]:
            if loc["id"] == location_id:
                return loc
        return None

    def require_location(self, location_id):
        loc = self.get_location(location_id)
        if loc is None:
            raise LocationError("location_missing", "指定的 v2rayN 位置不存在或已被删除，请重新选择")
        return loc

    @_locked
    def add_location(self, name, input_path):
        resolved = resolve_db_path(input_path)
        config = self.load()
        for loc in config["locations"]:
            if loc["resolved_db_path"].lower() == resolved.lower():
                raise LocationError("duplicate", f"该路径已保存为位置「{loc['name']}」，请在列表中直接选择它，无需重复添加")
        now = _now_iso()
        entry = {
            "id": uuid.uuid4().hex,
            "name": (name or "").strip() or Path(resolved).parent.parent.name or "v2rayN 位置",
            "input_path": str(input_path).strip().strip('"'),
            "resolved_db_path": resolved,
            "created_at": now,
            "updated_at": now,
            "last_used_at": None,
        }
        config["locations"].append(entry)
        config["last_location_id"] = entry["id"]
        entry["last_used_at"] = now
        self.save(config)
        return entry

    @_locked
    def update_location(self, location_id, name=None, input_path=None):
        config = self.load()
        target = None
        for loc in config["locations"]:
            if loc["id"] == location_id:
                target = loc
                break
        if target is None:
            raise LocationError("location_missing", "指定的 v2rayN 位置不存在或已被删除")
        if input_path is not None and str(input_path).strip():
            resolved = resolve_db_path(input_path)
            for loc in config["locations"]:
                if loc["id"] != location_id and loc["resolved_db_path"].lower() == resolved.lower():
                    raise LocationError("duplicate", f"该路径已保存为位置「{loc['name']}」，不能把当前位置改成同一目标")
            target["input_path"] = str(input_path).strip().strip('"')
            target["resolved_db_path"] = resolved
        if name is not None and str(name).strip():
            target["name"] = str(name).strip()
        target["updated_at"] = _now_iso()
        self.save(config)
        return target

    @_locked
    def delete_location(self, location_id):
        config = self.load()
        before = len(config["locations"])
        config["locations"] = [l for l in config["locations"] if l["id"] != location_id]
        if len(config["locations"]) == before:
            raise LocationError("location_missing", "指定的 v2rayN 位置不存在或已被删除")
        if config["last_location_id"] == location_id:
            config["last_location_id"] = config["locations"][0]["id"] if config["locations"] else None
        prefix = f"{location_id}:"
        config["managed_profiles"] = {
            k: v for k, v in config["managed_profiles"].items() if not k.startswith(prefix)
        }
        self.save(config)

    @_locked
    def select_location(self, location_id):
        config = self.load()
        found = None
        for loc in config["locations"]:
            if loc["id"] == location_id:
                found = loc
                break
        if found is None:
            raise LocationError("location_missing", "指定的 v2rayN 位置不存在或已被删除")
        config["last_location_id"] = location_id
        found["last_used_at"] = _now_iso()
        self.save(config)
        return found

    @staticmethod
    def managed_key(location_id, source_profile_id):
        return f"{location_id}:{source_profile_id}"

    def get_managed(self, location_id, source_profile_id):
        return self.load()["managed_profiles"].get(self.managed_key(location_id, source_profile_id))

    @_locked
    def set_managed(self, location_id, source_profile_id, info):
        config = self.load()
        config["managed_profiles"][self.managed_key(location_id, source_profile_id)] = info
        self.save(config)

    def find_managed_by_location(self, location_id):
        prefix = f"{location_id}:"
        return {
            k: v for k, v in self.load()["managed_profiles"].items() if k.startswith(prefix)
        }
