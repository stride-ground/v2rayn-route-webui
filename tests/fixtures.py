"""测试夹具：动态构造无凭据 v2rayN 风格 SQLite 数据库。

不使用真实 v2rayN 数据库、真实节点 URI 或订阅内容。
"""

import json
import sqlite3
import uuid
from pathlib import Path

OLD_SCHEMA_COLUMNS = [
    ("Id", "TEXT PRIMARY KEY"),
    ("Remarks", "TEXT"),
    ("RuleSet", "TEXT"),
    ("RuleNum", "INTEGER"),
    ("IsActive", "INTEGER"),
    ("Sort", "INTEGER"),
    ("Locked", "INTEGER"),
]

NEW_SCHEMA_COLUMNS = [
    ("Id", "TEXT PRIMARY KEY"),
    ("Remarks", "TEXT"),
    ("RuleSet", "TEXT"),
    ("RuleNum", "INTEGER"),
    ("IsActive", "INTEGER"),
    ("Sort", "INTEGER"),
    ("RuleVersion", "INTEGER"),
    ("FinalOutboundTag", "TEXT"),
]

BASE_RULES = [
    {"id": "base-block", "remarks": "内置阻断UDP443", "outboundTag": "block", "port": "443", "enabled": True},
    {"id": "base-ip", "remarks": "绕过大陆IP", "outboundTag": "direct", "ip": ["geoip:cn"], "enabled": True},
    {"id": "base-domain", "remarks": "绕过大陆域名", "outboundTag": "direct", "domain": ["geosite:cn"], "enabled": True},
    {"id": "base-proxy", "remarks": "默认代理", "outboundTag": "proxy", "enabled": True},
]

PASCAL_RULES = [
    {"Id": "base-block", "Remarks": "内置阻断UDP443", "OutboundTag": "block", "Port": "443", "Enabled": True},
    {"Id": "base-ip", "Remarks": "绕过大陆IP", "OutboundTag": "direct", "Ip": ["geoip:cn"], "Enabled": True},
]

SOURCE_REMARKS = "V4-绕过大陆(Whitelist)"
SOURCE_ID = "src-bypass-cn-001"


def build_schema_columns(variant):
    if variant == "old":
        return OLD_SCHEMA_COLUMNS
    if variant == "new":
        return NEW_SCHEMA_COLUMNS
    raise ValueError("unknown variant: " + variant)


def create_db(db_path, variant="new", rules=None, source_id=SOURCE_ID):
    """在指定路径创建最小 v2rayN 风格数据库，返回源方案 Id。"""
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    cols = build_schema_columns(variant)
    col_sql = ", ".join(f'"{name}" {ctype}' for name, ctype in cols)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(f"CREATE TABLE RoutingItem ({col_sql})")
        conn.execute('CREATE TABLE SubItem (Id TEXT PRIMARY KEY, Remarks TEXT)')
        conn.execute('INSERT INTO SubItem (Id, Remarks) VALUES (?, ?)', ("sub-1", "占位订阅"))
        use_rules = rules if rules is not None else json.loads(json.dumps(BASE_RULES))
        record = {
            "Id": source_id,
            "Remarks": SOURCE_REMARKS,
            "RuleSet": json.dumps(use_rules, ensure_ascii=False),
            "RuleNum": len(use_rules),
            "IsActive": 1,
            "Sort": 1,
            "Locked": 0,
            "RuleVersion": 2,
            "FinalOutboundTag": "proxy",
        }
        names = [name for name, _ in cols]
        placeholders = ",".join("?" for _ in names)
        sql = "INSERT INTO RoutingItem (" + ",".join(f'"{n}"' for n in names) + ") VALUES (" + placeholders + ")"
        conn.execute(sql, [record.get(n) for n in names])
        conn.commit()
    finally:
        conn.close()
    return source_id


def read_rows(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.execute("PRAGMA table_info(RoutingItem)")
        cols = [r[1] for r in cur.fetchall()]
        cur = conn.execute("SELECT " + ",".join(f'"{c}"' for c in cols) + " FROM RoutingItem")
        return [dict(zip(cols, tup)) for tup in cur.fetchall()]
    finally:
        conn.close()


def read_subitem(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        return list(conn.execute("SELECT * FROM SubItem").fetchall())
    finally:
        conn.close()


def new_guid():
    return uuid.uuid4().hex
