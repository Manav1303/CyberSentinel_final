"""Offline checks for the two staging deployment options. No provider access."""
import json
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]


class BlueprintTests(unittest.TestCase):
    def test_release_check_tracks_ci_step_names(self):
        with patch.object(sys, "path", [str(ROOT / "monitoring"), *sys.path]):
            from check_release_ci import REQUIRED

        jobs = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf8"))["jobs"]
        for job, names in REQUIRED.items():
            actual = [step.get("name") for step in jobs[job]["steps"]]
            for name in names:
                with self.subTest(job=job, step=name):
                    self.assertEqual(actual.count(name), 1)

    def test_release_revision_on_runtime_images(self):
        services = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf8"))["services"]
        workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf8"))
        job = workflow["jobs"]["frontend"]
        self.assertEqual(job["env"]["RELEASE_REVISION"], "${{ github.sha }}")
        for name in ("backend", "frontend"):
            with self.subTest(service=name):
                build = services[name]["build"]
                self.assertEqual(build["args"]["RELEASE_REVISION"], "${RELEASE_REVISION:-unknown}")
                dockerfile = ROOT / build["context"] / build["dockerfile"]
                runtime = dockerfile.read_text().rsplit("FROM ", 1)[-1].splitlines()
                arg = runtime.index("ARG RELEASE_REVISION=unknown")
                label = runtime.index('LABEL org.opencontainers.image.revision="${RELEASE_REVISION}"')
                self.assertLess(arg, label)

    def test_grafana_provisioning(self):
        services = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf8"))["services"]
        grafana = services["grafana"]
        config = ROOT / "monitoring"
        source, = yaml.safe_load((config / "datasource.yml").read_text())["datasources"]
        provider, = yaml.safe_load((config / "dashboards.yml").read_text())["providers"]
        self.assertEqual(source["type"], "prometheus")
        self.assertEqual(source["url"], "http://prometheus:9090")
        self.assertIs(source["isDefault"], True)
        self.assertIn("prometheus", grafana["depends_on"])
        self.assertEqual(provider["type"], "file")
        directory = provider["options"]["path"]
        for mount in (
            "datasource.yml:/etc/grafana/provisioning/datasources/cybersentinel.yml:ro",
            "dashboards.yml:/etc/grafana/provisioning/dashboards/cybersentinel.yml:ro",
            f"grafana-dashboard.json:{directory}/overview.json:ro",
        ):
            self.assertIn("./monitoring/" + mount, grafana["volumes"])

    def test_prometheus_provisioning(self):
        services = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf8"))["services"]
        config = ROOT / "monitoring"
        spec = yaml.safe_load((config / "prometheus.yml").read_text())
        self.assertIn("backend", services["prometheus"]["depends_on"])
        job, = [s for s in spec["scrape_configs"] if s["job_name"] == "cybersentinel-api"]
        self.assertEqual(job["metrics_path"], "/metrics")
        self.assertIn("backend:8000", job["static_configs"][0]["targets"])
        self.assertIn("alerts.yml", spec["rule_files"])
        for name in ("prometheus.yml", "alerts.yml"):
            self.assertIn(f"./monitoring/{name}:/etc/prometheus/{name}:ro",
                          services["prometheus"]["volumes"])
        groups = yaml.safe_load((config / "alerts.yml").read_text())["groups"]
        alerts = {rule["alert"] for group in groups for rule in group["rules"]}
        self.assertTrue({"CyberSentinelApiDown", "CyberSentinelFindingsSpike"} <= alerts)

    def test_release_configuration(self):
        with patch.object(sys, "path", [str(ROOT / "backend"), *sys.path]):
            from verify_release import check

        for name in ("render.yaml", "cloud/render-persistent.yaml"):
            with self.subTest(blueprint=name), TemporaryDirectory() as tmp:
                spec = yaml.safe_load((ROOT / name).read_text(encoding="utf8"))
                api = next(s for s in spec["services"] if s["name"] == "cybersentinel-api")
                env = {entry["key"]: entry.get("value", "") for entry in api["envVars"]}
                values = {
                    "ACCESS_ACCOUNTS": json.dumps([
                        {"name": "Fixture", "role": "admin", "google_sub": "1234"}
                    ]),
                    "CORS_ORIGINS": '["https://dashboard.example"]',
                    "OIDC_CLIENT_ID": "fixture.apps.googleusercontent.com",
                    "OIDC_ISSUER_URL": "https://accounts.google.com",
                    "DATABASE_URL": "postgresql://db.internal/project",
                    "REDIS_URL": "redis://cache.internal:6379",
                }
                self.assertTrue(values.keys() <= env.keys())
                env.update(values)
                persistent = "disk" in api
                if persistent:
                    for key in ("REPORTS_DIR", "EVIDENCE_DIR"):
                        env[key] = str(Path(tmp) / Path(env[key]).name)
                with patch.dict(os.environ, env, clear=True):
                    self.assertEqual(check(google=True, persistent=persistent,
                                           dashboard_origin="https://dashboard.example"), [])
                    self.assertTrue(check(google=True, persistent=persistent,
                                          dashboard_origin="https://previous.example"))
                    os.environ["ACCESS_ACCOUNTS"] = "[]"
                    self.assertTrue(check(google=True, persistent=persistent))
                self.assertEqual(list(Path(tmp).iterdir()), [])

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
                for key in ("ACCESS_ACCOUNTS", "CORS_ORIGINS", "GEMINI_API_KEY",
                            "OIDC_CLIENT_ID", "OIDC_ISSUER_URL"):
                    self.assertEqual(env[key], {"key": key, "sync": False})
                self.assertCountEqual(web["envVars"], [
                    {"key": "VITE_API_BASE_URL", "sync": False},
                    {"key": "REQUIRE_HOSTED_API", "value": "true"},
                ])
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
