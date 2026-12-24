"""域名规范化、schema 漂移、托管副本、upsert、分类、备份恢复测试。"""

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fixtures
import locations as loc_mod
import routing_store as rs


class NormalizeTest(unittest.TestCase):
    def test_t0101_plain_domain(self):
        self.assertEqual(rs.normalize_domain("example.com"), "example.com")

    def test_t0102_https_url(self):
        self.assertEqual(rs.normalize_domain("https://example.com/path?q=1"), "example.com")

    def test_t0103_port_url(self):
        self.assertEqual(rs.normalize_domain("http://example.com:8080/a"), "example.com")

    def test_t0104_uppercase(self):
        self.assertEqual(rs.normalize_domain("EXAMPLE.COM"), "example.com")

    def test_t0105_wildcard(self):
        self.assertEqual(rs.normalize_domain("*.example.com"), "example.com")

    def test_t0106_chinese_domain(self):
        result = rs.normalize_domain("中文.example.com")
        self.assertTrue(result.startswith("xn--"), result)
        self.assertTrue(result.endswith(".example.com"), result)

    def test_t0107_trailing_dot(self):
        self.assertEqual(rs.normalize_domain("example.com."), "example.com")

    def test_t0108_userinfo(self):
        self.assertEqual(rs.normalize_domain("https://user@example.com/a"), "example.com")

    def test_t0109_blank(self):
        for bad in ("", "   ", None):
            with self.assertRaises(rs.DomainError):
                rs.normalize_domain(bad)

    def test_t0110_whitespace_inside(self):
        with self.assertRaises(rs.DomainError) as ctx:
            rs.normalize_domain("exam ple.com")
        self.assertEqual(ctx.exception.code, "whitespace")

    def test_t0111_invalid_host(self):
        for bad in ("not-a-host", "-bad-.example.com", "bad_host.com"):
            with self.assertRaises(rs.DomainError, msg=bad):
                rs.normalize_domain(bad)

    def test_t0112_advanced_rules_rejected(self):
        for bad in ("geosite:cn", "regexp:*", "full:example.com", "domain:example.com"):
            with self.assertRaises(rs.DomainError, msg=bad) as ctx:
                rs.normalize_domain(bad)
            self.assertEqual(ctx.exception.code, "advanced_rule")


class ApplyTestBase(unittest.TestCase):
    variant = "new"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = self.root / "guiNDB.db"
        fixtures.create_db(self.db, variant=self.variant)
        self.store = loc_mod.LocationStore(data_dir=self.root / "data")
        self.backup_root = self.root / "backups"
        self.location_id = "loc-test-1"

    def tearDown(self):
        self.tmp.cleanup()

    def apply(self, sites):
        return rs.apply_sites(
            str(self.db), self.store, self.location_id, fixtures.SOURCE_ID, sites, self.backup_root
        )


class SchemaVariantTest(ApplyTestBase):
    def test_t0202_new_schema_apply(self):
        result = self.apply(["example.com"])
        rows = fixtures.read_rows(self.db)
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]]
        self.assertEqual(len(copy), 1)
        self.assertEqual(copy[0].get("RuleVersion"), 2)
        self.assertEqual(copy[0].get("FinalOutboundTag"), "proxy")

    def test_t0203_missing_critical_column(self):
        conn = sqlite3.connect(str(self.db))
        conn.execute("ALTER TABLE RoutingItem RENAME TO RoutingItemBackup")
        conn.execute("CREATE TABLE RoutingItem (Id TEXT PRIMARY KEY, Remarks TEXT)")
        conn.commit()
        conn.close()
        with self.assertRaises(rs.RoutingError) as ctx:
            self.apply(["example.com"])
        self.assertEqual(ctx.exception.code, "schema_missing")

    def test_t0204_corrupt_ruleset(self):
        conn = sqlite3.connect(str(self.db))
        conn.execute("UPDATE RoutingItem SET RuleSet = 'not-json' WHERE Id = ?", [fixtures.SOURCE_ID])
        conn.commit()
        conn.close()
        with self.assertRaises(rs.RoutingError) as ctx:
            self.apply(["example.com"])
        self.assertEqual(ctx.exception.code, "ruleset_corrupt")
        self.assertIn(fixtures.SOURCE_REMARKS, ctx.exception.message)


class OldSchemaTest(ApplyTestBase):
    variant = "old"

    def test_t0201_old_schema_apply(self):
        result = self.apply(["example.com"])
        rows = fixtures.read_rows(self.db)
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]]
        self.assertEqual(len(copy), 1)
        self.assertIn("Locked", copy[0])
        self.assertNotIn("RuleVersion", copy[0])


class ManagedCopyTest(ApplyTestBase):
    def test_t0301_first_apply_creates_copy(self):
        result = self.apply(["example.com"])
        rows = fixtures.read_rows(self.db)
        source = [r for r in rows if r["Id"] == fixtures.SOURCE_ID][0]
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]][0]
        source_rules = json.loads(source["RuleSet"])
        self.assertEqual(len(source_rules), len(fixtures.BASE_RULES))
        self.assertNotIn("example.com", source["RuleSet"])
        self.assertNotEqual(copy["Id"], fixtures.SOURCE_ID)
        self.assertEqual(copy["Remarks"], fixtures.SOURCE_REMARKS + rs.MANAGED_SUFFIX)
        copy_rules = json.loads(copy["RuleSet"])
        self.assertEqual(len(copy_rules), len(fixtures.BASE_RULES) + 1)

    def test_t0302_repeat_apply_no_duplicates(self):
        self.apply(["example.com"])
        result2 = self.apply(["example.com", "example.org"])
        rows = fixtures.read_rows(self.db)
        copies = [r for r in rows if (r.get("Remarks") or "").endswith(rs.MANAGED_SUFFIX)]
        self.assertEqual(len(copies), 1)
        rules = json.loads(copies[0]["RuleSet"])
        script_count = sum(1 for r in rules if (r.get("remarks") or "").startswith(rs.SCRIPT_RULE_REMARKS))
        self.assertEqual(script_count, 1)
        self.assertEqual(result2["domains"], ["example.com", "example.org"])

    def test_t0303_single_active(self):
        result = self.apply(["example.com"])
        rows = fixtures.read_rows(self.db)
        actives = [r for r in rows if r.get("IsActive") not in (0, None)]
        self.assertEqual(len(actives), 1)
        self.assertEqual(actives[0]["Id"], result["managed_profile_id"])

    def test_t0304_insert_after_block_rule(self):
        result = self.apply(["example.com"])
        rows = fixtures.read_rows(self.db)
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]][0]
        rules = json.loads(copy["RuleSet"])
        self.assertEqual(rules[0].get("outboundTag"), "block")
        self.assertTrue((rules[1].get("remarks") or "").startswith(rs.SCRIPT_RULE_REMARKS))

    def test_t0304b_insert_at_head_without_block(self):
        rules = [r for r in fixtures.BASE_RULES if r.get("outboundTag") != "block"]
        fixtures.create_db(self.db, variant=self.variant, rules=rules)
        result = self.apply(["example.com"])
        rows = fixtures.read_rows(self.db)
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]][0]
        copy_rules = json.loads(copy["RuleSet"])
        self.assertTrue((copy_rules[0].get("remarks") or "").startswith(rs.SCRIPT_RULE_REMARKS))

    def test_t0306_t0307_add_and_dedupe(self):
        result = self.apply(["example.com", "https://example.com/path", "EXAMPLE.COM", "example.org"])
        self.assertEqual(result["domains"], ["example.com", "example.org"])

    def test_t0308_removal_via_apply(self):
        self.apply(["example.com", "example.org"])
        result = self.apply(["example.org"])
        rows = fixtures.read_rows(self.db)
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]][0]
        rules = json.loads(copy["RuleSet"])
        idx = rs.find_script_rule_index(rules)
        self.assertGreaterEqual(idx, 0)
        self.assertEqual(rs.rule_get(rules[idx], "domain"), ["domain:example.org"])

    def test_t0309_empty_sites_removes_rule(self):
        self.apply(["example.com"])
        result = self.apply([])
        rows = fixtures.read_rows(self.db)
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]][0]
        rules = json.loads(copy["RuleSet"])
        self.assertEqual(rs.find_script_rule_index(rules), -1)

    def test_t0310_rulenum_consistent(self):
        result = self.apply(["example.com"])
        rows = fixtures.read_rows(self.db)
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]][0]
        rules = json.loads(copy["RuleSet"])
        self.assertEqual(copy["RuleNum"], len(rules))

    def test_invalid_sites_rejected(self):
        with self.assertRaises(rs.RoutingError) as ctx:
            self.apply(["exam ple.com"])
        self.assertEqual(ctx.exception.code, "invalid_sites")


class PascalStyleTest(ApplyTestBase):
    def test_t0305_pascal_key_style(self):
        fixtures.create_db(self.db, variant=self.variant, rules=fixtures.PASCAL_RULES)
        result = self.apply(["example.com"])
        rows = fixtures.read_rows(self.db)
        copy = [r for r in rows if r["Id"] == result["managed_profile_id"]][0]
        rules = json.loads(copy["RuleSet"])
        idx = rs.find_script_rule_index(rules)
        self.assertGreaterEqual(idx, 0)
        self.assertIn("OutboundTag", rules[idx])
        self.assertIn("Domain", rules[idx])


class ClassifyTest(unittest.TestCase):
    def test_t0401_t0404_classification(self):
        source_rules = fixtures.BASE_RULES
        script = rs.make_script_rule(["example.com"], "camel", "rule-x")
        manual = {"id": "m1", "remarks": "手动规则", "outboundTag": "direct", "domain": ["domain:manual.example.com"]}
        rules = [source_rules[0], script, source_rules[1], manual]
        out = rs.classify_rules(rules, source_rules, "rule-x")
        categories = [item["category"] for item in out]
        self.assertEqual(categories, ["inherited", "script", "inherited", "manual"])
        by_remarks = rs.classify_rules(rules, source_rules, None)
        self.assertEqual(by_remarks[1]["category"], "script")


class BackupTest(ApplyTestBase):
    def test_t0501_backup_content(self):
        result = self.apply(["example.com"])
        backup_path = Path(result["backup_path"])
        self.assertTrue(backup_path.is_file())
        data = json.loads(backup_path.read_text(encoding="utf-8"))
        self.assertIn("columns", data)
        self.assertIn("rows", data)
        self.assertIn("created_at", data)
        self.assertIn("db_path_sha256", data)
        self.assertEqual(len(data["rows"]), 1)
        self.assertIn("RuleSet", data["columns"])
        self.assertNotIn("SubItem", str(data["columns"]))


class TransactionTest(ApplyTestBase):
    def test_t0502_failure_rolls_back(self):
        before = fixtures.read_rows(self.db)
        original_verify = rs._verify_after_apply

        def boom(conn, managed_id, domains):
            raise rs.RoutingError("verify_failed", "模拟验证失败")

        rs._verify_after_apply = boom
        try:
            with self.assertRaises(rs.RoutingError):
                self.apply(["example.com"])
        finally:
            rs._verify_after_apply = original_verify
        after = fixtures.read_rows(self.db)
        self.assertEqual(len(before), len(after))
        self.assertEqual(before[0]["RuleSet"], after[0]["RuleSet"])

    def test_t0503_database_locked(self):
        holder = sqlite3.connect(str(self.db), timeout=1.0)
        holder.execute("BEGIN IMMEDIATE")
        holder.execute("UPDATE RoutingItem SET Sort = Sort WHERE Id = ?", [fixtures.SOURCE_ID])
        try:
            with self.assertRaises(rs.RoutingError) as ctx:
                self.apply(["example.com"])
            self.assertEqual(ctx.exception.code, "db_locked")
            self.assertIn("v2rayN", ctx.exception.message)
        finally:
            holder.rollback()
            holder.close()


class RestoreTest(ApplyTestBase):
    def test_t0504_restore_switches_back(self):
        self.apply(["example.com"])
        result = rs.restore_baseline(
            str(self.db), self.store, self.location_id, fixtures.SOURCE_ID, True, self.backup_root
        )
        self.assertTrue(result["managed_deleted"])
        rows = fixtures.read_rows(self.db)
        actives = [r for r in rows if r.get("IsActive") not in (0, None)]
        self.assertEqual(len(actives), 1)
        self.assertEqual(actives[0]["Id"], fixtures.SOURCE_ID)
        copies = [r for r in rows if (r.get("Remarks") or "").endswith(rs.MANAGED_SUFFIX)]
        self.assertEqual(len(copies), 0)

    def test_t0506_keep_copy(self):
        self.apply(["example.com"])
        result = rs.restore_baseline(
            str(self.db), self.store, self.location_id, fixtures.SOURCE_ID, False, self.backup_root
        )
        self.assertFalse(result["managed_deleted"])
        rows = fixtures.read_rows(self.db)
        copies = [r for r in rows if (r.get("Remarks") or "").endswith(rs.MANAGED_SUFFIX)]
        self.assertEqual(len(copies), 1)
        self.assertEqual(copies[0]["IsActive"], 0)

    def test_t0507_other_tables_untouched(self):
        self.apply(["example.com"])
        rs.restore_baseline(
            str(self.db), self.store, self.location_id, fixtures.SOURCE_ID, True, self.backup_root
        )
        self.assertEqual(fixtures.read_subitem(self.db), [("sub-1", "占位订阅")])

    def test_t0508_missing_source_rejected(self):
        with self.assertRaises(rs.RoutingError) as ctx:
            rs.restore_baseline(
                str(self.db), self.store, self.location_id, "nonexistent-id", True, self.backup_root
            )
        self.assertEqual(ctx.exception.code, "source_missing")


if __name__ == "__main__":
    unittest.main()
