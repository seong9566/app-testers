"""Project-scoped configuration in the workflow and its offline helpers."""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github/workflows/agent-testers.yml").read_text(encoding="utf-8")


def job(name):
    """Parse the steps and env of one workflow job."""
    body = re.search(rf"\n  {name}:\n(.*?)(?=\n  [a-z-]+:\n|\Z)", WORKFLOW, re.S).group(1)
    return yaml.safe_load(body)


def step(job_name, step_name):
    return next(item for item in job(job_name)["steps"] if item.get("name") == step_name)


def run_bash(*args, cwd=ROOT, **env):
    return subprocess.run(["bash", *args], cwd=cwd, env=dict(os.environ, **env),
                          capture_output=True, text=True)


class ProjectKey(unittest.TestCase):
    def test_no_alt_or_single_app_secrets_left(self):
        for old in ("ALT_SOURCE_REPO", "ANDROID_GOOGLE_SERVICES_JSON",
                    "ANDROID_SECRETS_PROPERTIES", "secrets.TEST_ACCOUNT",
                    "SERVER_PROBE_URL", "ANDROID_TAILNET"):
            with self.subTest(old=old):
                self.assertNotIn(old, WORKFLOW)

    def test_dispatch_inputs_stay_within_githubs_limit_of_25(self):
        # PyYAML's YAML 1.1 resolver parses an unquoted "on" as True.
        workflow = yaml.safe_load(WORKFLOW)
        triggers = workflow.get("on", workflow.get(True))
        inputs = triggers["workflow_dispatch"]["inputs"]
        self.assertLessEqual(len(inputs), 25)
        self.assertNotIn("project", inputs)

    def test_project_key_from_repo_name(self):
        for repo, key in (("S-Tec-System-R-D/stec_sentinel_aos", "STEC_SENTINEL_AOS"),
                          ("S-Tec-System-R-D/s_agent_mobile", "S_AGENT_MOBILE"),
                          ("you/my-app.v2", "MY_APP_V2"),
                          ("you/2048", "R_2048"),
                          ("you/github-bot", "R_GITHUB_BOT"),
                          ("", "")):
            with self.subTest(repo=repo):
                out = run_bash("scripts/project-key.sh", SOURCE_REPO=repo)
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertEqual(out.stdout.strip(), key)

    def test_per_project_secrets_only_with_the_project_variable(self):
        on = step("plan", "Per-project secrets")
        self.assertEqual(on["env"]["ENABLED"], "${{ vars[format('{0}_PROJECT', steps.key.outputs.key)] }}")
        script = on["run"]
        for value, want in (("true", "project=SENTINEL\n"), ("", ""), ("false", "")):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / "out"
                output.touch()
                out = run_bash("-e", "-c", script, KEY="SENTINEL", ENABLED=value, GITHUB_OUTPUT=str(output))
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertEqual(output.read_text(), want)
        self.assertEqual(yaml.safe_load(WORKFLOW)["jobs"]["plan"]["outputs"]["project"],
                         "${{ steps.project.outputs.project }}")

    def test_shared_build_args_and_scheme_only_without_project(self):
        android = step("build-android", "Build APK (any framework, log kept private)")["env"]
        ios = step("build-ios", "Build Simulator .app (any framework, arm64, unsigned, log kept private)")["env"]
        build_args = "${{ needs.plan.outputs.project == '' && secrets.BUILD_ARGS || secrets[format('{0}_BUILD_ARGS', needs.plan.outputs.project)] }}"
        for env in (android, ios):
            self.assertEqual(env["BUILD_ARGS_SECRET"], build_args)
        self.assertEqual(ios["IOS_SCHEME"],
                         "${{ needs.plan.outputs.project == '' && vars.IOS_SCHEME || vars[format('{0}_IOS_SCHEME', needs.plan.outputs.project)] }}")

    def test_project_steps_gated_on_project(self):
        for platform in ("android", "ios"):
            for job_name, name in (
                (f"build-{platform}", "App files"),
                (platform, "Tailscale subnet route"),
                (platform, "App server reachable"),
                (platform, "Project files"),
            ):
                with self.subTest(job=job_name, step=name):
                    self.assertTrue(step(job_name, name)["if"].startswith("needs.plan.outputs.project != ''"))
        for name in ("Tailscale", "Dev server over the tailnet"):
            with self.subTest(step=name):
                self.assertEqual(step("ios", name)["if"], "needs.plan.outputs.project == ''")

    def test_probe_failure_prints_nothing_but_the_error(self):
        out = run_bash("scripts/probe-server.sh", PROBE="http://127.0.0.1:9/",
                       PROBE_RETRY="0", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
        self.assertEqual(out.returncode, 1)
        output = out.stdout + out.stderr
        self.assertNotIn("127.0.0.1", output)
        error = "::error::The app's server is out of reach from this runner"
        self.assertIn(output.splitlines(), ([error], ["App server: HTTP 000", error]))

        out = run_bash("scripts/probe-server.sh", PROBE="")
        self.assertEqual(out.returncode, 0)
        self.assertEqual(out.stdout + out.stderr, "")

    def test_project_files_writes_account_and_brief(self):
        for account, brief in (("a", "b"), ("", "")):
            with self.subTest(account=account, brief=brief), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                output = root / "output"
                out = run_bash(str(ROOT / "scripts/project-files.sh"), cwd=root,
                               TEST_ACCOUNT=account, PROJECT_BRIEF=brief, GITHUB_OUTPUT=str(output))
                self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertEqual(out.stdout + out.stderr, "")
                if account:
                    self.assertEqual((root / "briefs/test-account.md").read_text(), "# Test account\n\na\n")
                    self.assertEqual((root / "briefs/project.md").read_text(), "b\n")
                    self.assertEqual(output.read_text(), "brief=briefs/project.md\n")
                else:
                    self.assertFalse((root / "briefs/test-account.md").exists())
                    self.assertFalse((root / "briefs/project.md").exists())
                    self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
