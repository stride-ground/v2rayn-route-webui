"""v2rayN RoutingItem 读取、托管副本写入、备份与恢复。

把全部 SQLite 写入风险集中在该模块：运行时 schema introspection、
事务、写后验证、中文错误。不处理 HTTP，不渲染 UI，
不读取节点/订阅等其他表的敏感内容。
"""

import hashlib
import json
import os
import re
import sqlite3
import subprocess
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

SCRIPT_RULE_REMARKS = "WebUI-自定义直连站点"
MANAGED_SUFFIX = "-WebUI托管"

REQUIRED_COLUMNS = ("Id", "RuleSet")


class RoutingError(Exception):
    """路由读写错误，message 为面向用户的中文描述。"""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


class DomainError(Exception):
    """域名规范化错误，message 为面向用户的中文描述。"""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


# ---------- 域名规范化 ----------

_ADVANCED_PREFIX = re.compile(r"^(geosite|geoip|regexp|full|keyword|domain)\s*:", re.I)
_LABEL_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")


def normalize_domain(raw):
    """把域名/URL 输入规范化为小写 ASCII 主机名；非法输入抛 DomainError。"""
    if raw is None:
        raise DomainError("empty", "输入为空")
    text = str(raw).strip()
    if not text:
        raise DomainError("empty", "输入为空或只含空白字符")
    if any(ch.isspace() for ch in text):
        raise DomainError("whitespace", f"输入含空白字符：{text!r}，请检查是否多输了空格")
    if _ADVANCED_PREFIX.match(text):
        raise DomainError(
            "advanced_rule",
            f"v1 只接受域名或 URL，不支持高级规则输入：{text!r}",
        )
    if text.startswith("*."):
        text = text[2:]

    candidate = text if "://" in text else "http://" + text
    try:
        parts = urlsplit(candidate)
        host = parts.hostname
    except ValueError:
        raise DomainError("invalid", f"无法解析输入：{text!r}，请输入域名或完整 URL")
    if not host:
        raise DomainError("invalid", f"无法从输入中提取主机名：{text!r}")

    host = host.rstrip(".")
    if not host:
        raise DomainError("invalid", f"主机名为空：{text!r}")
    try:
        ascii_host = host.encode("idna").decode("ascii")
    except (UnicodeError, ValueError):
        raise DomainError("invalid", f"主机名无法转换为合法形式：{host!r}")
    ascii_host = ascii_host.lower()

    if len(ascii_host) > 253 or "." not in ascii_host:
        raise DomainError("invalid", f"不是有效主机名（需为含点的域名）：{ascii_host!r}")
    for label in ascii_host.split("."):
        if not _LABEL_RE.match(label):
            raise DomainError("invalid", f"主机名含非法字符或格式：{ascii_host!r}")
    return ascii_host


# ---------- SQLite 访问基础 ----------

def connect_ro(db_path):
    uri = "file:" + str(db_path).replace("\\", "/") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def connect_rw(db_path):
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def table_columns(conn):
    cur = conn.execute("PRAGMA table_info(RoutingItem)")
    cols = [row[1] for row in cur.fetchall()]
    if not cols:
        raise RoutingError("no_table", "数据库中没有 RoutingItem 表；请确认这是 v2rayN 的 guiNDB.db")
    missing = [c for c in REQUIRED_COLUMNS if c not in cols]
    if missing:
        raise RoutingError(
            "schema_missing",
            f"RoutingItem 表缺少关键列 {', '.join(missing)}；该 v2rayN 版本可能不受支持",
        )
    return cols


def _quote(col):
    return '"' + col.replace('"', '""') + '"'


def fetch_routing_rows(conn):
    cols = table_columns(conn)
    sql = "SELECT " + ",".join(_quote(c) for c in cols) + " FROM RoutingItem"
    cur = conn.execute(sql)
    rows = []
    for tup in cur.fetchall():
        rows.append(dict(zip(cols, tup)))
    return rows


def parse_ruleset(row):
    """解析一行的 RuleSet JSON；非法 JSON 抛 RoutingError 并定位方案。"""
    remarks = row.get("Remarks") or "(未命名方案)"
    raw = row.get("RuleSet")
    if raw is None or str(raw).strip() == "":
        return []
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        raise RoutingError("ruleset_corrupt", f"路由方案「{remarks}」的 RuleSet 不是合法 JSON，无法读取")
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise RoutingError("ruleset_corrupt", f"路由方案「{remarks}」的 RuleSet 结构异常（非规则数组）")
    return data


def dump_ruleset(rules):
    return json.dumps(rules, ensure_ascii=False, separators=(",", ":"))


# ---------- 规则键风格 ----------

def detect_key_style(rules):
    for rule in rules:
        if isinstance(rule, dict):
            if "outboundTag" in rule:
                return "camel"
            if "OutboundTag" in rule:
                return "pascal"
    return "camel"


_KEY_MAPS = {
    "camel": {"id": "id", "remarks": "remarks", "outboundTag": "outboundTag", "domain": "domain", "enabled": "enabled"},
    "pascal": {"id": "Id", "remarks": "Remarks", "outboundTag": "OutboundTag", "domain": "Domain", "enabled": "Enabled"},
}


def rule_get(rule, logical):
    keys = []
    for m in _KEY_MAPS.values():
        if logical in m:
            keys.append(m[logical])
    keys.append(logical)
    keys.append(logical[:1].upper() + logical[1:])
    seen = set()
    for key in keys:
        if key in seen:
            continue
        seen.add(key)
        if key in rule:
            return rule[key]
    return None


def make_script_rule(domains, style, rule_id=None):
    keys = _KEY_MAPS[style]
    return {
        keys["id"]: rule_id or uuid.uuid4().hex,
        keys["remarks"]: SCRIPT_RULE_REMARKS,
        keys["outboundTag"]: "direct",
        keys["domain"]: ["domain:" + d for d in domains],
        keys["enabled"]: True,
    }


def is_script_rule(rule, managed_rule_id=None):
    rid = rule_get(rule, "id")
    remarks = rule_get(rule, "remarks") or ""
    if managed_rule_id and rid and str(rid).lower() == str(managed_rule_id).lower():
        return True
    return str(remarks).startswith(SCRIPT_RULE_REMARKS)


def find_script_rule_index(rules, managed_rule_id=None):
    for i, rule in enumerate(rules):
        if isinstance(rule, dict) and is_script_rule(rule, managed_rule_id):
            return i
    return -1


def _is_block_first_rule(rule):
    if not isinstance(rule, dict):
        return False
    outbound = rule_get(rule, "outboundTag")
    return isinstance(outbound, str) and outbound.lower() == "block"


def upsert_script_rule(rules, domains, style, managed_rule_id=None):
    """在规则列表中原地更新/插入/删除脚本规则；返回 (rules, rule_id)。"""
    idx = find_script_rule_index(rules, managed_rule_id)
    existing_id = None
    if idx >= 0:
        existing_id = rule_get(rules[idx], "id")
    rule_id = managed_rule_id or existing_id or uuid.uuid4().hex

    if not domains:
        if idx >= 0:
            rules = rules[:idx] + rules[idx + 1:]
        return rules, rule_id

    rule = make_script_rule(domains, style, rule_id)
    if idx >= 0:
        rules = rules[:idx] + [rule] + rules[idx + 1:]
        return rules, rule_id
    insert_at = 1 if rules and _is_block_first_rule(rules[0]) else 0
    return rules[:insert_at] + [rule] + rules[insert_at:], rule_id


# ---------- 规则分类 ----------

def _canonical(rule):
    try:
        return json.dumps(rule, sort_keys=True, ensure_ascii=False)
    except (TypeError, ValueError):
        return repr(rule)


def classify_rules(rules, source_rules, managed_rule_id=None):
    """把规则分为 script / inherited / manual 三类。"""
    baseline = {_canonical(r) for r in source_rules}
    out = []
    for rule in rules:
        if isinstance(rule, dict) and is_script_rule(rule, managed_rule_id):
            category = "script"
        elif _canonical(rule) in baseline:
            category = "inherited"
        else:
            category = "manual"
        out.append({"rule": rule, "category": category})
    return out


# ---------- 备份 ----------

def backup_routing_table(db_path, backup_root, location_id):
    conn = connect_ro(db_path)
    try:
        cols = table_columns(conn)
        rows = fetch_routing_rows(conn)
    finally:
        conn.close()
    payload = {
        "version": 1,
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "db_path_sha256": hashlib.sha256(str(db_path).encode("utf-8")).hexdigest(),
        "location_id": location_id,
        "columns": cols,
        "rows": rows,
    }
    target_dir = Path(backup_root) / location_id
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    target = target_dir / f"routing-{stamp}.json"
    tmp = target.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, target)
    return str(target)


def latest_backup_time(backup_root, location_id):
    target_dir = Path(backup_root) / str(location_id)
    if not target_dir.is_dir():
        return None
    files = sorted(target_dir.glob("routing-*.json"))
    if not files:
        return None
    return datetime.fromtimestamp(files[-1].stat().st_mtime).astimezone().isoformat(timespec="seconds")


# ---------- 进程检测 ----------

def is_v2rayn_running():
    if os.name != "nt":
        return False
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq v2rayN.exe", "/NH"],
            capture_output=True,
            timeout=10,
            # CREATE_NO_WINDOW：服务以 pythonw 无控制台运行时，
            # 不带此标志每个控制台子进程都会弹出一个可见黑窗。
            creationflags=0x08000000,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return b"v2rayn.exe" in result.stdout.lower()


# ---------- 写入主流程 ----------

def _row_id(row):
    return str(row.get("Id") or "")


def _find_row(rows, profile_id):
    pid = str(profile_id).lower()
    for row in rows:
        if _row_id(row).lower() == pid:
            return row
    return None


def _find_managed_row(rows, source_row, managed_profile_id=None):
    if managed_profile_id:
        row = _find_row(rows, managed_profile_id)
        if row is not None:
            return row
    expected = (source_row.get("Remarks") or "") + MANAGED_SUFFIX
    matches = [r for r in rows if (r.get("Remarks") or "") == expected]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise RoutingError(
            "managed_ambiguous",
            f"存在多个名为「{expected}」的托管副本，无法唯一确定；请在 v2rayN 中手动整理后重试",
        )
    return None


def apply_sites(db_path, store, location_id, source_profile_id, raw_sites, backup_root):
    """把 sites 作为脚本管理域名的完整目标状态写入托管副本。"""
    if not os.path.isfile(db_path):
        raise RoutingError("db_missing", f"数据库文件不存在：{db_path}；请检查 v2rayN 位置是否移动或删除")

    domains = []
    invalid = []
    for item in raw_sites:
        try:
            host = normalize_domain(item)
        except DomainError as e:
            invalid.append(f"{item!r}：{e.message}")
            continue
        if host not in domains:
            domains.append(host)
    if invalid:
        raise RoutingError("invalid_sites", "以下输入无法识别为有效域名：\n" + "\n".join(invalid))

    backup_path = backup_routing_table(db_path, backup_root, location_id)

    conn = connect_rw(db_path)
    try:
        try:
            conn.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as e:
            raise _locked_or(e, db_path)

        try:
            cols = table_columns(conn)
            rows = fetch_routing_rows(conn)
            source = _find_row(rows, source_profile_id)
            if source is None:
                raise RoutingError(
                    "source_missing",
                    "找不到指定的源路由方案；它可能在 v2rayN 中被删除或改名，请重新 inspect 后选择",
                )

            meta = store.get_managed(location_id, source_profile_id) or {}
            managed = _find_managed_row(rows, source, meta.get("managed_profile_id"))

            source_rules = parse_ruleset(source)
            style = detect_key_style(source_rules)

            if managed is None:
                new_id = uuid.uuid4().hex
                base_rules = json.loads(json.dumps(source_rules))
                new_rules, rule_id = upsert_script_rule(base_rules, domains, style, meta.get("managed_rule_id"))
                record = {}
                for c in cols:
                    record[c] = source.get(c)
                record["Id"] = new_id
                if "Remarks" in cols:
                    record["Remarks"] = (source.get("Remarks") or "") + MANAGED_SUFFIX
                if "Sort" in cols:
                    sorts = [r.get("Sort") for r in rows if isinstance(r.get("Sort"), (int, float))]
                    record["Sort"] = (max(sorts) + 1) if sorts else 0
                if "IsActive" in cols:
                    record["IsActive"] = 0
                record["RuleSet"] = dump_ruleset(new_rules)
                if "RuleNum" in cols:
                    record["RuleNum"] = len(new_rules)
                placeholders = ",".join("?" for _ in cols)
                sql = "INSERT INTO RoutingItem (" + ",".join(_quote(c) for c in cols) + ") VALUES (" + placeholders + ")"
                conn.execute(sql, [record[c] for c in cols])
                managed_id = new_id
            else:
                managed_id = _row_id(managed)
                existing_rules = parse_ruleset(managed)
                reuse_style = detect_key_style(existing_rules) or style
                new_rules, rule_id = upsert_script_rule(
                    existing_rules, domains, reuse_style, meta.get("managed_rule_id")
                )
                sets = []
                params = []
                if "RuleSet" in cols:
                    sets.append('"RuleSet" = ?')
                    params.append(dump_ruleset(new_rules))
                if "RuleNum" in cols:
                    sets.append('"RuleNum" = ?')
                    params.append(len(new_rules))
                params.append(managed_id)
                conn.execute(f"UPDATE RoutingItem SET {', '.join(sets)} WHERE \"Id\" = ?", params)

            if "IsActive" in cols:
                conn.execute("UPDATE RoutingItem SET \"IsActive\" = 0 WHERE \"IsActive\" != 0")
                conn.execute("UPDATE RoutingItem SET \"IsActive\" = 1 WHERE \"Id\" = ?", [managed_id])

            _verify_after_apply(conn, managed_id, domains)
        except Exception:
            conn.rollback()
            raise
        conn.commit()
    except sqlite3.OperationalError as e:
        raise _locked_or(e, db_path)
    finally:
        conn.close()

    store.set_managed(location_id, source_profile_id, {
        "managed_profile_id": managed_id,
        "managed_rule_id": rule_id,
        "source_remarks": source.get("Remarks") or "",
        "created_at": meta.get("created_at") or datetime.now().astimezone().isoformat(timespec="seconds"),
    })
    return {
        "managed_profile_id": managed_id,
        "managed_remarks": (source.get("Remarks") or "") + MANAGED_SUFFIX,
        "domains": domains,
        "backup_path": backup_path,
    }


def _verify_after_apply(conn, managed_id, domains):
    rows = fetch_routing_rows(conn)
    managed = _find_row(rows, managed_id)
    if managed is None:
        raise RoutingError("verify_failed", "写后验证失败：托管副本不存在，写入未生效")
    rules = parse_ruleset(managed)
    if "RuleNum" in managed and managed.get("RuleNum") is not None:
        if int(managed["RuleNum"]) != len(rules):
            raise RoutingError("verify_failed", "写后验证失败：RuleNum 与实际规则数不一致")
    idx = find_script_rule_index(rules)
    if domains:
        if idx < 0:
            raise RoutingError("verify_failed", "写后验证失败：脚本规则不存在")
        actual = rule_get(rules[idx], "domain") or []
        expected = ["domain:" + d for d in domains]
        if sorted(actual) != sorted(expected):
            raise RoutingError("verify_failed", "写后验证失败：脚本域名集合与目标不一致")
    elif idx >= 0:
        raise RoutingError("verify_failed", "写后验证失败：空集合下脚本规则应被移除")
    actives = [r for r in rows if r.get("IsActive") not in (0, None, "0", "")]
    if len(actives) != 1 or _row_id(actives[0]).lower() != str(managed_id).lower():
        raise RoutingError("verify_failed", "写后验证失败：active 方案不唯一或未指向托管副本")


def restore_baseline(db_path, store, location_id, source_profile_id, delete_managed, backup_root):
    """一键恢复初始化：切回原方案，按选择删除或保留托管副本。"""
    if not os.path.isfile(db_path):
        raise RoutingError("db_missing", f"数据库文件不存在：{db_path}")

    backup_path = backup_routing_table(db_path, backup_root, location_id)

    conn = connect_rw(db_path)
    try:
        try:
            conn.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as e:
            raise _locked_or(e, db_path)
        try:
            rows = fetch_routing_rows(conn)
            source = _find_row(rows, source_profile_id)
            if source is None:
                raise RoutingError(
                    "source_missing",
                    "找不到原路由方案，禁止猜测；请在 inspect 中手动确认原方案后重试",
                )
            meta = store.get_managed(location_id, source_profile_id) or {}
            managed = _find_managed_row(rows, source, meta.get("managed_profile_id"))

            conn.execute("UPDATE RoutingItem SET \"IsActive\" = 0 WHERE \"IsActive\" != 0")
            conn.execute("UPDATE RoutingItem SET \"IsActive\" = 1 WHERE \"Id\" = ?", [_row_id(source)])
            if managed is not None and delete_managed:
                conn.execute("DELETE FROM RoutingItem WHERE \"Id\" = ?", [_row_id(managed)])

            rows_after = fetch_routing_rows(conn)
            actives = [r for r in rows_after if r.get("IsActive") not in (0, None, "0", "")]
            if len(actives) != 1 or _row_id(actives[0]).lower() != _row_id(source).lower():
                raise RoutingError("verify_failed", "写后验证失败：恢复后 active 未正确指向原方案")
            if delete_managed and managed is not None and _find_row(rows_after, _row_id(managed)) is not None:
                raise RoutingError("verify_failed", "写后验证失败：托管副本应已删除但仍然存在")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
    except sqlite3.OperationalError as e:
        raise _locked_or(e, db_path)
    finally:
        conn.close()

    if delete_managed:
        config_key_info = store.get_managed(location_id, source_profile_id)
        if config_key_info is not None:
            config = store.load()
            config["managed_profiles"].pop(store.managed_key(location_id, source_profile_id), None)
            store.save(config)
    return {
        "restored_profile_id": _row_id(source),
        "restored_remarks": source.get("Remarks") or "",
        "managed_deleted": bool(delete_managed and managed is not None),
        "backup_path": backup_path,
    }


def _locked_or(err, db_path):
    text = str(err).lower()
    if "locked" in text:
        return RoutingError(
            "db_locked",
            "数据库正被占用（database is locked）。请先在 v2rayN 中退出程序或等待其释放后重试；"
            "写入完成后需要重启 v2rayN 或重新切换路由方案才会生效",
        )
    return RoutingError("sqlite_error", f"数据库操作失败：{err}（{db_path}）")
