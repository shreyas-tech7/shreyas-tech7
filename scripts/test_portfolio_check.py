import contextlib
import http.server
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import portfolio_check as pc  # noqa: E402

MIT_TEXT = "MIT License\n\nPermission is hereby granted, free of charge, to any person obtaining a copy.\n"
CHECK_KEYS = {
    "readme_heading",
    "quick_start",
    "ci",
    "links",
    "license",
    "agents_pair",
    "placeholders",
    "images",
}


class Handler(http.server.BaseHTTPRequestHandler):
    hits: dict[str, int] = {}

    def do_HEAD(self) -> None:  # noqa: N802
        Handler.hits[self.path] = Handler.hits.get(self.path, 0) + 1
        self.send_response(200 if self.path == "/ok" else 404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, fmt: str, *args: object) -> None:
        return


def readme_for(repo: str, ok_url: str, extra: str = "") -> str:
    return (
        f"# {repo}\n\n"
        "## Quick start\n\n"
        "```bash\n"
        f"python3 -m {repo} --help\n"
        "```\n\n"
        f"[ok]({ok_url})\n\n"
        "![logo](assets/logo.png)\n"
        f"{extra}"
    )


def make_tar(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo("shreyas-tech7-main/" + name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


class FakeTransport:
    def __init__(self, responder):
        self.responder = responder
        self.calls: list[tuple[str, str]] = []

    def request(self, method, url, headers, timeout):
        self.calls.append((method, url))
        return self.responder(method, url)


class StubClient:
    token = None

    def __init__(self, repos: dict[str, dict]):
        self.repos = repos

    def list_repos(self, owner):
        return [self.repos[name]["meta"] for name in self.repos]

    def repo_info(self, owner, repo):
        return self.repos[repo]["meta"]

    def download_tarball(self, owner, repo, ref):
        return make_tar(self.repos[repo]["files"])

    def latest_ci(self, owner, repo, branch):
        return self.repos[repo]["ci"]


class PortfolioCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.ok_url = f"http://127.0.0.1:{cls.port}/ok"
        cls.dead_url = f"http://127.0.0.1:{cls.port}/dead"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self) -> None:
        Handler.hits.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def snap(
        self,
        repo: str = "toolshape",
        readme: str | None = None,
        files: dict[str, bytes] | None = None,
        ci_state: str = "green",
        license_id: str | None = "MIT",
        agents: bool = True,
        license_file: bool = True,
        image: bool = True,
    ):
        repo_dir = self.root / repo
        if repo_dir.exists():
            for child in sorted(repo_dir.rglob("*"), reverse=True):
                if child.is_file():
                    child.unlink()
                elif child.is_dir():
                    child.rmdir()
        repo_dir.mkdir(parents=True, exist_ok=True)
        if readme is None:
            readme = readme_for(repo, self.ok_url)
        if readme != "":
            (repo_dir / "README.md").write_text(readme, encoding="utf-8")
        if agents:
            (repo_dir / "AGENTS.md").write_text("# AGENTS\n\nRepo rules.\n", encoding="utf-8")
        if license_file:
            (repo_dir / "LICENSE").write_text(MIT_TEXT, encoding="utf-8")
        (repo_dir / "docs").mkdir(exist_ok=True)
        (repo_dir / "docs" / "notes.md").write_text("Stack notes.\n", encoding="utf-8")
        if image:
            (repo_dir / "assets").mkdir(exist_ok=True)
            (repo_dir / "assets" / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\nfixture")
        for name, data in (files or {}).items():
            target = repo_dir / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        return pc.snapshot_from_dir(
            repo_dir, ci_state=ci_state, license_id=license_id
        )

    # Check 1: README exists and the first heading matches the repo name.
    def test_check1_heading_matches_and_mismatch(self) -> None:
        result = pc.evaluate_snapshot("toolshape", self.snap(), timeout=2)
        self.assertTrue(result["checks"]["readme_heading"]["ok"], result["reasons"])
        bad = self.snap(readme="# another-project\n\n## Quick start\n\n```bash\nrun\n```\n")
        result = pc.evaluate_snapshot("toolshape", bad, timeout=2)
        self.assertFalse(result["checks"]["readme_heading"]["ok"])
        self.assertEqual(result["verdict"], "needs-work")
        self.assertTrue(any("does not match" in reason for reason in result["reasons"]))

    # Check 2: quick start section with at least one runnable command block.
    def test_check2_quick_start_requires_runnable_block(self) -> None:
        good = pc.evaluate_snapshot("toolshape", self.snap(), timeout=2)
        self.assertTrue(good["checks"]["quick_start"]["ok"], good["reasons"])
        no_block = self.snap(readme=f"# toolshape\n\n## Quick start\n\nSee the docs.\n\n[ok]({self.ok_url})\n")
        result = pc.evaluate_snapshot("toolshape", no_block, timeout=2)
        self.assertFalse(result["checks"]["quick_start"]["ok"])
        self.assertEqual(result["verdict"], "needs-work")
        yaml_only = self.snap(
            readme=(
                "# toolshape\n\n## Quick start\n\n```yaml\nkey: value\n```\n\n"
                f"[ok]({self.ok_url})\n"
            )
        )
        result = pc.evaluate_snapshot("toolshape", yaml_only, timeout=2)
        self.assertFalse(result["checks"]["quick_start"]["ok"])
        self.assertTrue(any("runnable command block" in reason for reason in result["reasons"]))

    # Check 3: CI state on the default branch. No workflow is missing, not green.
    def test_check3_ci_missing_is_not_green(self) -> None:
        result = pc.evaluate_snapshot("toolshape", self.snap(ci_state="missing"), timeout=2)
        self.assertFalse(result["checks"]["ci"]["ok"])
        self.assertEqual(result["checks"]["ci"]["state"], "missing")
        self.assertEqual(result["verdict"], "needs-work")
        self.assertTrue(any("CI is missing" in reason for reason in result["reasons"]))
        result = pc.evaluate_snapshot("toolshape", self.snap(ci_state="failing"), timeout=2)
        self.assertEqual(result["checks"]["ci"]["state"], "failing")
        self.assertFalse(result["checks"]["ci"]["ok"])
        result = pc.evaluate_snapshot("toolshape", self.snap(ci_state="green"), timeout=2)
        self.assertTrue(result["checks"]["ci"]["ok"])

    def test_check3_reads_actions_api(self) -> None:
        calls: list[str] = []

        def responder(method, url):
            calls.append(url)
            if url.endswith("/repos/shreyas-tech7/toolshape"):
                return pc.HttpResult(
                    200,
                    {},
                    json.dumps(
                        {"default_branch": "main", "license": {"spdx_id": "MIT"}}
                    ).encode(),
                )
            if "/actions/runs" in url:
                return pc.HttpResult(
                    200,
                    {},
                    json.dumps(
                        {
                            "workflow_runs": [
                                {
                                    "name": "CI",
                                    "status": "completed",
                                    "conclusion": "success",
                                    "html_url": "https://example.test/run/1",
                                }
                            ]
                        }
                    ).encode(),
                )
            if "/tarball/" in url:
                files = {
                    "README.md": readme_for("toolshape", self.ok_url).encode(),
                    "AGENTS.md": b"# AGENTS\n",
                    "LICENSE": MIT_TEXT.encode(),
                    "assets/logo.png": b"\x89PNG\r\n",
                    "docs/notes.md": b"notes\n",
                }
                return pc.HttpResult(200, {}, make_tar(files))
            raise AssertionError("unexpected URL " + url)

        client = pc.GitHubClient(
            timeout=1,
            transport=FakeTransport(responder),
            sleep_fn=lambda seconds: None,
            retry_delay=0.01,
        )
        result = pc.check_one(client, "shreyas-tech7", "toolshape", timeout=2)
        self.assertEqual(result["verdict"], "ready", result["reasons"])
        self.assertEqual(result["checks"]["ci"]["state"], "green")
        self.assertTrue(any("/actions/runs" in url for url in calls))

    # Check 4: every README link opens with one HEAD request and a timeout.
    def test_check4_dead_link_reported_by_url(self) -> None:
        readme = readme_for("toolshape", self.ok_url, extra=f"[dead]({self.dead_url})\n")
        result = pc.evaluate_snapshot("toolshape", self.snap(readme=readme), timeout=2)
        links = result["checks"]["links"]
        self.assertFalse(links["ok"])
        self.assertEqual(links["dead"], [self.dead_url])
        self.assertEqual(links["checked"], 2)
        self.assertEqual(result["verdict"], "needs-work")
        self.assertTrue(any(self.dead_url in reason for reason in result["reasons"]))
        self.assertEqual(Handler.hits.get("/ok"), 1)
        self.assertEqual(Handler.hits.get("/dead"), 1)

    def test_check4_link_timeout_is_reported(self) -> None:
        def probe(url, timeout):
            return False, None, "TimeoutError: timed out"

        readme = readme_for("toolshape", self.ok_url)
        result = pc.evaluate_snapshot(
            "toolshape", self.snap(readme=readme), timeout=0.1, probe=probe
        )
        self.assertEqual(result["checks"]["links"]["dead"], [self.ok_url])
        self.assertFalse(result["checks"]["links"]["ok"])

    # Check 5: every public repo has a LICENSE file and the id is reported.
    def test_check5_license_file_and_id(self) -> None:
        good = pc.evaluate_snapshot(
            "toolshape", self.snap(license_id="MIT"), timeout=2
        )
        self.assertTrue(good["checks"]["license"]["ok"])
        self.assertEqual(good["checks"]["license"]["license_id"], "MIT")
        detected = pc.evaluate_snapshot(
            "toolshape", self.snap(license_id=None), timeout=2
        )
        self.assertEqual(detected["checks"]["license"]["license_id"], "MIT")
        missing = self.snap(license_file=False, license_id=None)
        result = pc.evaluate_snapshot("toolshape", missing, timeout=2)
        self.assertFalse(result["checks"]["license"]["ok"])
        self.assertEqual(result["checks"]["license"]["license_id"], "none")
        self.assertEqual(result["verdict"], "needs-work")
        self.assertTrue(any("no LICENSE file" in reason for reason in result["reasons"]))

    # Check 6: AGENTS.md and README.md come as a pair.
    def test_check6_agents_and_readme_pair(self) -> None:
        no_agents = self.snap(agents=False)
        result = pc.evaluate_snapshot("toolshape", no_agents, timeout=2)
        self.assertFalse(result["checks"]["agents_pair"]["ok"])
        self.assertEqual(result["checks"]["agents_pair"]["detail"], "README.md exists without AGENTS.md")
        self.assertEqual(result["verdict"], "needs-work")
        no_readme = self.snap(readme="")
        result = pc.evaluate_snapshot("toolshape", no_readme, timeout=2)
        self.assertFalse(result["checks"]["agents_pair"]["ok"])
        self.assertEqual(result["checks"]["agents_pair"]["detail"], "AGENTS.md exists without README.md")
        self.assertEqual(result["verdict"], "blocked")

    # Check 7: no draft markers in the README or docs.
    def test_check7_draft_markers_in_readme_and_docs(self) -> None:
        readme = readme_for("toolshape", self.ok_url, extra="\nplaceholder text\n")
        snap = self.snap(
            readme=readme,
            files={"docs/guide.md": b"lorem ipsum dolor sit amet\n"},
        )
        result = pc.evaluate_snapshot("toolshape", snap, timeout=2)
        found = result["checks"]["placeholders"]["found"]
        self.assertFalse(result["checks"]["placeholders"]["ok"])
        self.assertTrue(any(item.startswith("README.md:") for item in found), found)
        self.assertTrue(any(item.startswith("docs/guide.md:") for item in found), found)
        self.assertEqual(result["verdict"], "needs-work")

    # Check 8: every linked image path exists in the repo.
    def test_check8_missing_image_path(self) -> None:
        readme = readme_for(
            "toolshape",
            self.ok_url,
            extra="![missing](assets/missing.png)\n![remote](https://example.invalid/x.png)\n",
        )
        result = pc.evaluate_snapshot(
            "toolshape", self.snap(readme=readme), timeout=2, probe=lambda u, t: (True, 200, "")
        )
        self.assertFalse(result["checks"]["images"]["ok"])
        self.assertEqual(result["checks"]["images"]["missing"], ["assets/missing.png"])
        self.assertEqual(result["verdict"], "needs-work")

    # Missing README blocks the repo and is not ready.
    def test_blocked_when_readme_missing(self) -> None:
        result = pc.evaluate_snapshot("toolshape", self.snap(readme=""), timeout=2)
        self.assertEqual(result["verdict"], "blocked")
        self.assertTrue(any(reason.startswith("check 1") for reason in result["reasons"]))
        self.assertIn("readme_heading", result["failed_checks"])

    # Every repo gets one verdict: ready, needs-work or blocked.
    def test_three_verdicts(self) -> None:
        ready = pc.evaluate_snapshot("toolshape", self.snap(), timeout=2)
        needs_work = pc.evaluate_snapshot("toolshape", self.snap(ci_state="missing"), timeout=2)
        blocked = pc.evaluate_snapshot("toolshape", self.snap(readme=""), timeout=2)
        self.assertEqual(ready["verdict"], "ready")
        self.assertEqual(needs_work["verdict"], "needs-work")
        self.assertEqual(blocked["verdict"], "blocked")
        self.assertEqual(set(ready["checks"]), CHECK_KEYS)
        self.assertEqual(ready["reasons"], [])
        self.assertTrue(needs_work["reasons"])
        self.assertTrue(blocked["reasons"])

    # Rate limit: sleep and retry once on 403, then use the result.
    def test_rate_limit_retries_once_then_succeeds(self) -> None:
        calls: list[str] = []

        def responder(method, url):
            calls.append(url)
            if len(calls) == 1:
                return pc.HttpResult(403, {}, b"{}")
            return pc.HttpResult(200, {}, json.dumps({"ok": True}).encode())

        sleeps: list[float] = []
        client = pc.GitHubClient(
            timeout=1,
            transport=FakeTransport(responder),
            sleep_fn=sleeps.append,
            retry_delay=0.01,
        )
        self.assertEqual(client.get_json("https://api.github.com/x"), {"ok": True})
        self.assertEqual(len(calls), 2)
        self.assertEqual(sleeps, [0.01])

    # Rate limit: after the retry fails, record rate-limited and continue.
    def test_rate_limit_recorded_and_run_continues(self) -> None:
        calls: list[str] = []

        def responder(method, url):
            calls.append(url)
            return pc.HttpResult(403, {}, b"{}")

        sleeps: list[float] = []
        client = pc.GitHubClient(
            timeout=1,
            transport=FakeTransport(responder),
            sleep_fn=sleeps.append,
            retry_delay=0.01,
        )
        results = pc.run_checks(
            client,
            "shreyas-tech7",
            ["one", "two"],
            timeout=1,
            public_names={"one", "two"},
            token_present=False,
        )
        self.assertEqual(len(results), 2)
        self.assertEqual(sleeps, [0.01])
        self.assertEqual(len(calls), 2)
        for result in results:
            self.assertEqual(result["verdict"], "blocked")
            self.assertTrue(any("rate-limited" in reason for reason in result["reasons"]))
        self.assertTrue(
            any(
                result["checks"]["readme_heading"].get("state") == "rate-limited"
                for result in results
            )
        )

    def test_private_repo_without_token_is_blocked(self) -> None:
        client = pc.GitHubClient(timeout=1, sleep_fn=lambda s: None)

        class Boom:
            def request(self, *args, **kwargs):
                raise AssertionError("no API call needed for a non-public queue row")

        client.transport = Boom()
        results = pc.run_checks(
            client,
            "shreyas-tech7",
            ["secret-repo"],
            timeout=1,
            public_names={"toolshape"},
            token_present=False,
        )
        self.assertEqual(results[0]["verdict"], "blocked")
        self.assertIn("not in the public repo list", results[0]["reasons"][0])

    def test_queue_mode_lists_every_repo_and_public_readiness(self) -> None:
        good_files = {
            "README.md": readme_for("toolshape", self.ok_url).encode(),
            "AGENTS.md": b"# AGENTS\n",
            "LICENSE": MIT_TEXT.encode(),
            "assets/logo.png": b"\x89PNG\r\n",
            "docs/notes.md": b"notes\n",
        }
        stub = StubClient(
            {
                "toolshape": {
                    "meta": {"name": "toolshape", "default_branch": "main", "license": {"spdx_id": "MIT"}},
                    "files": good_files,
                    "ci": ("green", "CI passed"),
                }
            }
        )
        rows = [
            {"order": 1, "repo": "toolshape", "tier": 1, "pass": "deep", "verdict": None, "session_slot": 1, "state": "pending"},
            {"order": 2, "repo": "aero", "tier": 2, "pass": "light", "verdict": None, "session_slot": 2, "state": "pending"},
            {"order": 3, "repo": "rw", "tier": 3, "pass": "light", "verdict": None, "session_slot": 3, "state": "pending"},
        ]
        queue_file = self.root / "queue.json"
        queue_file.write_text(json.dumps(rows), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = pc.main(
                ["--all", "--queue", str(queue_file), "--json", "--timeout", "2"],
                client=stub,
            )
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual([row["repo"] for row in payload["repos"]], ["toolshape", "aero", "rw"])
        self.assertEqual(payload["repos"][0]["verdict"], "ready", payload["repos"][0]["reasons"])
        self.assertEqual(payload["repos"][1]["verdict"], "blocked")
        self.assertEqual(payload["repos"][2]["verdict"], "blocked")
        written = json.loads(queue_file.read_text(encoding="utf-8"))
        self.assertEqual(len(written), 3)
        self.assertEqual(written[0]["verdict"], "ready")
        self.assertEqual(written[1]["state"], "checked")
        self.assertIsNotNone(written[1]["verdict"])
        self.assertIsNotNone(written[2]["verdict"])
        out_text = io.StringIO()
        queue_file.write_text(json.dumps(rows), encoding="utf-8")
        with contextlib.redirect_stdout(out_text):
            code = pc.main(["--all", "--queue", str(queue_file), "--timeout", "2"], client=stub)
        self.assertEqual(code, 0)
        self.assertIn("PUBLIC-READINESS aero: blocked", out_text.getvalue())
        self.assertIn("PUBLIC-READINESS rw: blocked", out_text.getvalue())

    def test_dry_run_lists_repos_and_writes_nothing(self) -> None:
        rows = [
            {"order": 1, "repo": "toolshape", "tier": 1, "pass": "deep", "verdict": None, "session_slot": 1, "state": "pending"},
            {"order": 2, "repo": "aero", "tier": 2, "pass": "light", "verdict": None, "session_slot": 2, "state": "pending"},
        ]
        queue_file = self.root / "queue.json"
        original = json.dumps(rows, indent=2)
        queue_file.write_text(original, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = pc.main(["--all", "--queue", str(queue_file), "--dry-run", "--json"], client=object())
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertTrue(payload["dry_run"])
        self.assertEqual([row["repo"] for row in payload["repos"]], ["toolshape", "aero"])
        self.assertEqual(queue_file.read_text(encoding="utf-8"), original)

    def test_cli_help_lists_flags(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "portfolio_check.py"), "--help"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for flag in ("--all", "--json", "--dry-run", "--queue", "--timeout"):
            self.assertIn(flag, proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
