"""Project-scoped configuration in the workflow and its offline helpers."""
import os
import re
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github/workflows/agent-testers.yml").read_text(encoding="utf-8")


def job(name):
    """Text of one job of the workflow, up to the next job (no YAML parser on the CI's Python)."""
    return re.search(rf"\n  {name}:\n(.*?)(?=\n  [a-z-]+:\n|\Z)", WORKFLOW, re.S).group(1)


def step(job_name, step_name):
    """Text of one step of a job, up to the next step."""
    body = job(job_name)
    found = re.search(rf"\n      - name: {re.escape(step_name)}\n(.*?)(?=\n      - |\n      #|\Z)", body, re.S)
    if not found:
        raise AssertionError(f"no step {step_name!r} in {job_name}")
    return found.group(1)


def field(text, key):
    """Value of a one-line `key: value` of a step (if, or one env entry)."""
    found = re.search(rf"^ +{key}: (.*)$", text, re.M)
    return found.group(1).strip() if found else None


def run_script(text):
    """The `run: |` block of a step, dedented."""
    return textwrap.dedent(text.split("run: |\n", 1)[1])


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
        block = WORKFLOW.split("    inputs:\n", 1)[1].split("\npermissions:", 1)[0]
        inputs = re.findall(r"^      ([a-z_]+):$", block, re.M)
        self.assertGreater(len(inputs), 20)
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
        self.assertEqual(field(on, "ENABLED"), "${{ vars[format('{0}_PROJECT', steps.key.outputs.key)] }}")
        script = run_script(on)
        for value, want in (("true", "project=SENTINEL\n"), ("", ""), ("false", "")):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / "out"
                output.touch()
                out = run_bash("-e", "-c", script, KEY="SENTINEL", ENABLED=value, GITHUB_OUTPUT=str(output))
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertEqual(output.read_text(), want)
        self.assertIn("      project: ${{ steps.project.outputs.project }}\n", job("plan"))

    def test_shared_build_args_and_scheme_only_without_project(self):
        p = "needs.plan.outputs.project"
        android = step("build-android", "Build APK (any framework, log kept private)")
        ios = step("build-ios", "Build Simulator .app (any framework, arm64, unsigned, log kept private)")
        build_args = (f"${{{{ {p} == '' && secrets.BUILD_ARGS || {p} != '' && "
                      f"secrets[format('{{0}}_BUILD_ARGS', {p})] || '' }}}}")
        for text in (android, ios):
            self.assertEqual(field(text, "BUILD_ARGS_SECRET"), build_args)
        self.assertEqual(field(ios, "IOS_SCHEME"),
                         f"${{{{ {p} == '' && vars.IOS_SCHEME || {p} != '' && "
                         f"vars[format('{{0}}_IOS_SCHEME', {p})] || '' }}}}")

    def test_project_brief_replaces_only_the_default_brief(self):
        want = ("${{ inputs.bug_report == '' && inputs.brief == 'AGENT_BRIEF.md' && steps.project.outputs.brief"
                " || (inputs.bug_report != '' && inputs.brief == 'AGENT_BRIEF.md' && 'briefs/reproduce.md'"
                " || inputs.brief) }}")
        self.assertEqual(field(step("android", "Emulator + agent"), "BRIEF"), want)
        self.assertEqual(field(step("ios", "Agent"), "BRIEF"), want)

    def test_project_steps_gated_on_project(self):
        for platform in ("android", "ios"):
            for job_name, name in (
                (f"build-{platform}", "App files"),
                (platform, "Tailscale subnet route"),
                (platform, "App server reachable"),
                (platform, "Project files"),
            ):
                with self.subTest(job=job_name, step=name):
                    self.assertTrue(field(step(job_name, name), "if").startswith("needs.plan.outputs.project != ''"))
        for name in ("Tailscale", "Dev server over the tailnet"):
            with self.subTest(step=name):
                self.assertEqual(field(step("ios", name), "if"), "needs.plan.outputs.project == ''")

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
        for account, brief in (("a", "b"), ("a", ""), ("", "b"), ("", "")):
            with self.subTest(account=account, brief=brief), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                output = root / "output"
                out = run_bash(str(ROOT / "scripts/project-files.sh"), cwd=root,
                               TEST_ACCOUNT=account, PROJECT_BRIEF=brief, GITHUB_OUTPUT=str(output))
                self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertEqual(out.stdout + out.stderr, "")
                if account:
                    self.assertEqual((root / "briefs/test-account.md").read_text(), "# Test account\n\na\n")
                else:
                    self.assertFalse((root / "briefs/test-account.md").exists())
                if brief:
                    self.assertEqual((root / "briefs/project.md").read_text(), "b\n")
                    self.assertEqual(output.read_text(), "brief=briefs/project.md\n")
                else:
                    self.assertFalse((root / "briefs/project.md").exists())
                    self.assertFalse(output.exists() and output.read_text())


if __name__ == "__main__":
    unittest.main()
