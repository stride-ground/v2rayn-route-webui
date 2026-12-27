"""HTTP API 集成测试（T-0601..T-0605）：真实起服务、走 JSON 端点。"""

import json
import sys
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as app_mod
import fixtures
import locations as loc_mod
import routing_store as rs


def call(url, method, body=None):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read().decode("utf-8"))
        except Exception:
            payload = {}
        finally:
            e.close()
        return e.code, payload


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.root = root
        gui = root / "v2rayN-a" / "guiConfigs"
        gui.mkdir(parents=True)
        cls.db = gui / "guiNDB.db"
        fixtures.create_db(cls.db, variant="new")

        cls.real_store = app_mod.store
        app_mod.store = loc_mod.LocationStore(data_dir=root / "data")
        cls.real_running_check = rs.is_v2rayn_running
        rs.is_v2rayn_running = lambda: False
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app_mod.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        app_mod.store = cls.real_store
        rs.is_v2rayn_running = cls.real_running_check
        cls.tmp.cleanup()

    def url(self, path):
        return self.base + path

    def test_t0704_bind_localhost_only(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_t0601_state_shape(self):
        status, data = call(self.url("/api/state"), "GET")
        self.assertEqual(status, 200)
        for key in ("locations", "last_location_id", "v2rayn_running", "last_backup_at"):
            self.assertIn(key, data)

    def test_t0602_location_crud(self):
        status, data = call(self.url("/api/locations"), "POST",
                            {"name": "测试A", "input_path": str(self.root / "v2rayN-a")})
        self.assertEqual(status, 200, data)
        loc = data["location"]
        self.assertIn("guiNDB.db", loc["resolved_db_path"])

        status, data = call(self.url("/api/locations"), "GET")
        self.assertTrue(any(l["id"] == loc["id"] for l in data["locations"]))

        status, data = call(self.url("/api/locations/" + loc["id"]), "PUT", {"name": "改名A"})
        self.assertEqual(data["location"]["name"], "改名A")

        status, data = call(self.url("/api/locations/" + loc["id"] + "/select"), "POST", {})
        self.assertEqual(status, 200)

        raw = (self.root / "data" / "config.json").read_bytes()
        self.assertIn(loc["id"].encode(), raw)

        status, data = call(self.url("/api/locations/" + loc["id"]), "DELETE")
        self.assertEqual(status, 200)
        status, data = call(self.url("/api/locations"), "GET")
        self.assertFalse(any(l["id"] == loc["id"] for l in data["locations"]))

    def test_verify_endpoint(self):
        status, data = call(self.url("/api/locations/verify"), "POST",
                            {"input_path": str(self.root / "v2rayN-a")})
        self.assertEqual(status, 200)
        self.assertIn("guiNDB.db", data["resolved_db_path"])
        status, data = call(self.url("/api/locations/verify"), "POST", {"input_path": str(self.root / "不存在")})
        self.assertEqual(status, 400)
        self.assertEqual(data["code"], "not_found")

    def _make_location(self):
        status, data = call(self.url("/api/locations"), "POST",
                            {"name": "集成", "input_path": str(self.root / "v2rayN-a")})
        self.assertEqual(status, 200, data)
        return data["location"]["id"]

    def test_t0603_inspect_no_sensitive_tables(self):
        loc_id = self._make_location()
        try:
            status, data = call(self.url("/api/inspect"), "POST", {"location_id": loc_id})
            self.assertEqual(status, 200, data)
            self.assertTrue(data["profiles"])
            source = [p for p in data["profiles"] if p["id"] == fixtures.SOURCE_ID]
            self.assertEqual(len(source), 1)
            self.assertNotIn("SubItem", json.dumps(data))

            status, data = call(self.url("/api/inspect"), "POST",
                                {"location_id": loc_id, "profile_id": fixtures.SOURCE_ID})
            detail = data["detail"]
            self.assertTrue(detail["rules"])
            categories = {r["category"] for r in detail["rules"]}
            self.assertIn("inherited", categories)
        finally:
            call(self.url("/api/locations/" + loc_id), "DELETE")

    def test_t0604_apply_validation(self):
        loc_id = self._make_location()
        try:
            status, data = call(self.url("/api/apply"), "POST", {"location_id": loc_id})
            self.assertEqual(status, 400)
            self.assertEqual(data["code"], "missing_input")

            status, data = call(self.url("/api/apply"), "POST", {
                "location_id": loc_id, "source_profile_id": fixtures.SOURCE_ID, "sites": ["example.com"],
            })
            self.assertEqual(status, 400)
            self.assertEqual(data["code"], "confirm_required")

            status, data = call(self.url("/api/apply"), "POST", {
                "location_id": loc_id, "source_profile_id": fixtures.SOURCE_ID, "sites": "not-a-list",
                "confirm": True,
            })
            self.assertEqual(status, 400)
            self.assertEqual(data["code"], "invalid_sites")
        finally:
            call(self.url("/api/locations/" + loc_id), "DELETE")

    def test_t0605_restore_requires_choice(self):
        loc_id = self._make_location()
        try:
            status, data = call(self.url("/api/restore"), "POST", {
                "location_id": loc_id, "source_profile_id": fixtures.SOURCE_ID, "confirm": True,
            })
            self.assertEqual(status, 400)
            self.assertEqual(data["code"], "choice_required")
        finally:
            call(self.url("/api/locations/" + loc_id), "DELETE")

    def test_apply_blocked_when_v2rayn_running(self):
        loc_id = self._make_location()
        rs.is_v2rayn_running = lambda: True
        try:
            status, data = call(self.url("/api/apply"), "POST", {
                "location_id": loc_id, "source_profile_id": fixtures.SOURCE_ID,
                "sites": ["example.com"], "confirm": True,
            })
            self.assertEqual(status, 400)
            self.assertEqual(data["code"], "v2rayn_running")
            self.assertIn("我已了解风险", data["message"])

            status, data = call(self.url("/api/apply"), "POST", {
                "location_id": loc_id, "source_profile_id": fixtures.SOURCE_ID,
                "sites": ["example.com"], "confirm": True, "risk_acknowledged": True,
            })
            self.assertEqual(status, 200, data)

            status, data = call(self.url("/api/restore"), "POST", {
                "location_id": loc_id, "source_profile_id": fixtures.SOURCE_ID,
                "delete_managed": True, "confirm": True,
            })
            self.assertEqual(status, 400)
            self.assertEqual(data["code"], "v2rayn_running")
        finally:
            rs.is_v2rayn_running = lambda: False
            call(self.url("/api/locations/" + loc_id), "DELETE")
            fixtures.create_db(self.db, variant="new")

    def test_apply_restore_end_to_end(self):
        loc_id = self._make_location()
        try:
            status, data = call(self.url("/api/apply"), "POST", {
                "location_id": loc_id, "source_profile_id": fixtures.SOURCE_ID,
                "sites": ["example.com", "https://example.org/a"], "confirm": True,
            })
            self.assertEqual(status, 200, data)
            self.assertEqual(data["domains"], ["example.com", "example.org"])
            self.assertTrue(Path(data["backup_path"]).is_file())

            status, detail_data = call(self.url("/api/inspect"), "POST",
                                       {"location_id": loc_id, "profile_id": fixtures.SOURCE_ID})
            detail = detail_data["detail"]
            self.assertTrue(detail["is_managed_copy"])
            self.assertEqual(sorted(detail["script_domains"]), ["example.com", "example.org"])
            categories = {r["category"] for r in detail["rules"]}
            self.assertIn("script", categories)
            self.assertIn("inherited", categories)

            status, data = call(self.url("/api/restore"), "POST", {
                "location_id": loc_id, "source_profile_id": fixtures.SOURCE_ID,
                "delete_managed": True, "confirm": True,
            })
            self.assertEqual(status, 200, data)
            self.assertTrue(data["managed_deleted"])
        finally:
            call(self.url("/api/locations/" + loc_id), "DELETE")

    def test_static_index_no_external_resources(self):
        req = urllib.request.Request(self.base + "/")
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode("utf-8")
        self.assertIn("v2rayN", body)
        lowered = body.lower()
        self.assertNotIn("cdn", lowered)
        self.assertNotIn('src="http', lowered)
        self.assertNotIn('href="http', lowered)

    def test_shutdown_endpoint_stops_server(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), app_mod.Handler)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        app_mod._server = srv
        try:
            port = srv.server_address[1]
            status, data = call(f"http://127.0.0.1:{port}/api/shutdown", "POST", {})
            self.assertEqual(status, 200, data)
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive(), "服务线程未在 shutdown 后退出")
        finally:
            app_mod._server = None
            srv.server_close()

    def test_probe_existing(self):
        self.assertTrue(app_mod._probe_existing(self.port))
        dead = ThreadingHTTPServer(("127.0.0.1", 0), app_mod.Handler)
        dead_port = dead.server_address[1]
        dead.server_close()
        self.assertFalse(app_mod._probe_existing(dead_port))

    def test_404(self):
        status, data = call(self.url("/api/nonexistent"), "GET")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
