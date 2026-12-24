"""路径解析与位置持久化测试（T-0001..T-0008 及配置 CRUD）。"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import locations as loc_mod


class ResolveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        gui = self.root / "guiConfigs"
        gui.mkdir()
        (gui / "guiNDB.db").write_bytes(b"fixture")

    def tearDown(self):
        self.tmp.cleanup()

    def test_t0001_db_file_itself(self):
        db = self.root / "guiConfigs" / "guiNDB.db"
        self.assertEqual(loc_mod.resolve_db_path(str(db)), str(db.resolve()))

    def test_t0002_guiconfigs_dir(self):
        gui = self.root / "guiConfigs"
        self.assertEqual(
            loc_mod.resolve_db_path(str(gui)),
            str((gui / "guiNDB.db").resolve()),
        )

    def test_t0003_data_root(self):
        self.assertEqual(
            loc_mod.resolve_db_path(str(self.root)),
            str((self.root / "guiConfigs" / "guiNDB.db").resolve()),
        )

    def test_t0005_exe_file(self):
        exe = self.root / "v2rayN.exe"
        exe.write_bytes(b"fixture")
        self.assertEqual(
            loc_mod.resolve_db_path(str(exe)),
            str((self.root / "guiConfigs" / "guiNDB.db").resolve()),
        )

    def test_t0006_invalid_path(self):
        with self.assertRaises(loc_mod.LocationError) as ctx:
            loc_mod.resolve_db_path(str(self.root / "不存在"))
        self.assertEqual(ctx.exception.code, "not_found")
        empty = self.root / "empty-dir"
        empty.mkdir()
        with self.assertRaises(loc_mod.LocationError) as ctx2:
            loc_mod.resolve_db_path(str(empty))
        self.assertEqual(ctx2.exception.code, "no_db")

    def test_t0007_ambiguous(self):
        (self.root / "guiNDB.db").write_bytes(b"fixture")
        with self.assertRaises(loc_mod.LocationError) as ctx:
            loc_mod.resolve_db_path(str(self.root))
        self.assertEqual(ctx.exception.code, "ambiguous")

    def test_empty_input(self):
        with self.assertRaises(loc_mod.LocationError):
            loc_mod.resolve_db_path("")


class ScanTest(unittest.TestCase):
    def test_t0008_scan_only_checks_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hit = root / "a" / "guiNDB.db"
            hit.parent.mkdir()
            hit.write_bytes(b"fixture")
            miss = root / "b" / "guiNDB.db"
            found = loc_mod.scan_common_locations(extra_candidates=[hit, miss])
            self.assertEqual(found, [str(hit.resolve())])
            self.assertEqual(loc_mod.scan_common_locations(extra_candidates=[]), [])


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data_dir = self.root / "data"
        for tag in ("v2rayN-a", "v2rayN-b"):
            gui = self.root / tag / "guiConfigs"
            gui.mkdir(parents=True)
            (gui / "guiNDB.db").write_bytes(b"fixture")
        self.input_path = str(self.root / "v2rayN-a")
        self.input_path_b = str(self.root / "v2rayN-b")
        self.store = loc_mod.LocationStore(data_dir=self.data_dir)

    def tearDown(self):
        self.tmp.cleanup()

    def test_crud_flow(self):
        entry = self.store.add_location("测试位置", self.input_path)
        self.assertTrue(entry["id"])
        self.assertIn("guiNDB.db", entry["resolved_db_path"].replace("/", "\\") or entry["resolved_db_path"])
        self.assertEqual(self.store.load()["last_location_id"], entry["id"])

        updated = self.store.update_location(entry["id"], name="改名")
        self.assertEqual(updated["name"], "改名")

        other = self.store.add_location("第二位置", self.input_path_b)
        self.assertNotEqual(other["id"], entry["id"])

        with self.assertRaises(loc_mod.LocationError) as ctx:
            self.store.add_location("重复", self.input_path)
        self.assertEqual(ctx.exception.code, "duplicate")

        with self.assertRaises(loc_mod.LocationError) as ctx2:
            self.store.update_location(other["id"], input_path=self.input_path)
        self.assertEqual(ctx2.exception.code, "duplicate")
        self.assertNotEqual(self.store.get_location(other["id"])["resolved_db_path"],
                            entry["resolved_db_path"])

        self.store.delete_location(entry["id"])
        self.assertIsNone(self.store.get_location(entry["id"]))
        remaining = self.store.list_locations()
        self.assertEqual(len(remaining), 1)

    def test_config_file_is_valid_utf8_json(self):
        self.store.add_location("测试位置", self.input_path)
        raw = (self.data_dir / "config.json").read_bytes()
        data = json.loads(raw.decode("utf-8"))
        self.assertEqual(data["version"], 1)
        self.assertEqual(len(data["locations"]), 1)

    def test_concurrent_writes_no_loss(self):
        # ThreadingHTTPServer 并发请求场景的竞态回归：并发 add 不得丢条目
        import threading
        paths = []
        for i in range(6):
            gui = self.root / f"v2rayN-c{i}" / "guiConfigs"
            gui.mkdir(parents=True)
            (gui / "guiNDB.db").write_bytes(b"fixture")
            paths.append(str(self.root / f"v2rayN-c{i}"))
        errors = []

        def worker(p):
            try:
                self.store.add_location("并发", p)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=worker, args=(p,)) for p in paths]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(len(self.store.list_locations()), len(paths))

    def test_select_updates_last_used(self):
        entry = self.store.add_location("测试位置", self.input_path)
        selected = self.store.select_location(entry["id"])
        self.assertIsNotNone(selected["last_used_at"])

    def test_managed_profile_roundtrip(self):
        entry = self.store.add_location("测试位置", self.input_path)
        self.store.set_managed(entry["id"], "src-1", {"managed_profile_id": "m-1", "managed_rule_id": "r-1"})
        info = self.store.get_managed(entry["id"], "src-1")
        self.assertEqual(info["managed_profile_id"], "m-1")
        by_loc = self.store.find_managed_by_location(entry["id"])
        self.assertEqual(len(by_loc), 1)
        self.store.delete_location(entry["id"])
        self.assertEqual(self.store.load()["managed_profiles"], {})

    def test_missing_config_returns_empty(self):
        config = self.store.load()
        self.assertEqual(config["locations"], [])


if __name__ == "__main__":
    unittest.main()
