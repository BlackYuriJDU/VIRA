"""Guided setup self-test used by the dashboard."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from vira import doctor, errors
from vira.auth import auth, database
from vira.auth.principals import UserPrincipal
from vira.setup_check import run_self_test


class SetupSelfTestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(self.tmp.name) / "setup.sqlite3"
        database.init_db()
        auth.create_admin("owner", "ownerpass1")
        self.user_id = 1

    def tearDown(self):
        self.tmp.cleanup()

    def test_self_test_reports_real_tool_and_database_checks(self):
        ok = lambda name, summary: doctor.Check(name, "ok", summary)
        with mock.patch.object(doctor, "check_ollama", return_value=ok("ollama", "reachable")), \
             mock.patch.object(doctor, "check_model", return_value=ok("model", "ready")), \
             mock.patch.object(doctor, "check_database", return_value=ok("database", "writable")), \
             mock.patch.object(doctor, "check_master_key", return_value=ok("master_key", "found")):
            report = run_self_test(self.user_id)

        checks = {check["name"]: check for check in report["checks"]}
        self.assertTrue(report["ok"], report)
        self.assertEqual(checks["server"]["status"], "ok")
        self.assertEqual(checks["tool_runtime"]["status"], "ok")
        self.assertEqual(checks["database_boundary"]["status"], "ok")
        self.assertIn("checks", report)
        self.assertIn("next_step", report)
        for check in report["checks"]:
            self.assertIn(check["status"], {"ok", "warn", "fail", "skip"})
            self.assertTrue(check["summary"])

    def test_endpoint_requires_admin_and_returns_the_report(self):
        from vira.api.routes_setup import build_setup_router

        admin = UserPrincipal(
            user_id=1, username="owner", roles=("admin",),
            session_id="s", public_id="p",
        )
        member = UserPrincipal(
            user_id=2, username="member", roles=("user",),
            session_id="s2", public_id="p2",
        )
        current = {"user": admin}
        app = FastAPI()
        app.add_exception_handler(
            errors.Forbidden,
            lambda request, exc: JSONResponse(status_code=403, content={"detail": str(exc)}),
        )
        app.include_router(build_setup_router(lambda: current["user"]))
        client = TestClient(app)

        with mock.patch(
            "vira.api.routes_setup.run_self_test",
            return_value={"ok": True, "status": "ok", "checks": []},
        ):
            response = client.get("/api/v1/setup/self-test")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["ok"])

        current["user"] = member
        response = client.get("/api/v1/setup/self-test")
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
