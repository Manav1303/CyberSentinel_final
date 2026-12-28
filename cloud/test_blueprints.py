"""Offline checks for the two staging deployment options. No provider access."""
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


class BlueprintTests(unittest.TestCase):
    def test_staging(self):
        for name in ("render.yaml", "cloud/render-persistent.yaml"):
            with self.subTest(blueprint=name):
                spec = yaml.safe_load((ROOT / name).read_text(encoding="utf8"))
                services = {s["name"]: s for s in spec["services"]}
                api = services["cybersentinel-api"]
                web = services["cybersentinel-web"]
                for service in (api, web):
                    self.assertTrue((ROOT / service["dockerfilePath"]).is_file())
                    self.assertTrue((ROOT / service["dockerContext"]).is_dir())
                self.assertEqual(api["healthCheckPath"], "/api/v1/health")
                self.assertEqual(web["healthCheckPath"], "/")
                env = {v["key"]: v for v in api["envVars"]}
                self.assertEqual(env["APP_ENV"]["value"], "staging")
                self.assertEqual(env["KILL_SWITCH_ACTIVE"]["value"], "true")
                self.assertEqual(env["LOCAL_DOCKER_DASHBOARD"]["value"], "false")
                for key in ("ACCESS_ACCOUNTS", "CORS_ORIGINS", "GEMINI_API_KEY"):
                    self.assertEqual(env[key], {"key": key, "sync": False})
                self.assertEqual(web["envVars"], [{"key": "VITE_API_BASE_URL", "sync": False}])
                db = spec["databases"][0]
                self.assertEqual(db["name"], env["DATABASE_URL"]["fromDatabase"]["name"])
                self.assertEqual(db["ipAllowList"], [])
                ref = env["REDIS_URL"]["fromService"]
                cache = services[ref["name"]]
                self.assertEqual(ref["type"], cache["type"])
                self.assertEqual(cache["type"], "keyvalue")
                self.assertEqual(cache["ipAllowList"], [])
                if name == "render.yaml":
                    self.assertNotIn("disk", api)
                else:
                    mount = api["disk"]["mountPath"]
                    self.assertEqual(mount, "/var/data")
                    self.assertEqual(env["REPORTS_DIR"]["value"], mount + "/reports")
                    self.assertEqual(env["EVIDENCE_DIR"]["value"], mount + "/evidence")
