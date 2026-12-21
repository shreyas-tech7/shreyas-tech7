#!/usr/bin/env python3
"""Portfolio readiness checker for public GitHub repos.

Uses the Python standard library only. No token is needed for public reads.
The only network calls are GitHub API reads and one HEAD request per README
link. A token, when present in GITHUB_TOKEN or GH_TOKEN, is optional and only
raises the API rate limit. The token is never printed or written.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

DEFAULT_OWNER = "shreyas-tech7"
API_BASE = "https://api.github.com"
API_HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "portfolio-check/1.0",
    "X-GitHub-Api-Version": "2022-11-28",
}
LINK_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
DEFAULT_TIMEOUT = 5.0
RETRY_DELAY = 2.0
MAX_TARBALL_BYTES = 40 * 1024 * 1024
TEXT_EXTS = {".md", ".mdx", ".markdown", ".txt", ".rst", ".adoc"}
SHELL_LANGS = {
    "",
    "bash",
    "sh",
    "shell",
    "zsh",
    "console",
    "shellsession",
    "powershell",
    "ps1",
    "cmd",
    "bat",
}
TRIGGER_RE = re.compile(
    r"\bTODO\b|\bFIXME\b|placeholder|lorem ipsum|your-name-here", re.IGNORECASE
)
LICENSE_NAME_RE = re.compile(r"^(licen[cs]e|copying|unlicense)(\..*)?$", re.IGNORECASE)
FENCE_RE = re.compile(r"```.*?```|~~~.*?~~~", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
MD_TARGET = r"(<[^>]*>|[^)\s]+)"
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*" + MD_TARGET + r"(?:\s+[\"'(][^)]*)?\s*\)")
REF_DEF_RE = re.compile(r"^\s*\[([^\]]+)\]:\s*(\S+)", re.MULTILINE)
AUTOLINK_RE = re.compile(r"<((?:https?)://[^>\s]+)>", re.IGNORECASE)
HTML_URL_RE = re.compile(r"(?:href|src)\s*=\s*[\"']([^\"']+)[\"']", re.IGNORECASE)
MD_IMAGE_RE = re.compile(
    r"!\[[^\]]*\]\(\s*" + MD_TARGET + r"(?:\s+[\"'][^\"']*[\"'])?\s*\)"
)
MD_REF_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\[([^\]]*)\]")
HTML_IMAGE_RE = re.compile(r"<img\b[^>]*\bsrc\s*=\s*[\"']([^\"']+)[\"']", re.IGNORECASE)


class ApiError(Exception):
    def __init__(self, status: int, url: str) -> None:
        super().__init__(f"HTTP {status} for {url}")
        self.status = status
        self.url = url


class NotFound(ApiError):
    pass


class RateLimited(ApiError):
    def __init__(self, url: str) -> None:
        super().__init__(403, url)


@dataclass
class Snapshot:
    repo: str
    files: dict[str, bytes]
    default_branch: str = "main"
    license_id: str | None = None
    ci_state: str = "missing"
    ci_detail: str = ""
    source: str = "github"

    def text(self, name: str) -> str:
        return self.files.get(name, b"").decode("utf-8", errors="replace")


@dataclass
class HttpResult:
    status: int
    headers: dict[str, str]
    body: bytes


class UrllibTransport:
    """One request with no retry. Redirects are followed by urllib."""

    def request(
        self, method: str, url: str, headers: dict[str, str], timeout: float
    ) -> HttpResult:
        req = urllib.request.Request(url, method=method, headers=dict(headers))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = b""
                if method != "HEAD":
                    body = resp.read(MAX_TARBALL_BYTES + 1)
                return HttpResult(resp.status, dict(resp.headers.items()), body)
        except urllib.error.HTTPError as exc:
            body = b""
            if method != "HEAD":
                try:
                    body = exc.read(MAX_TARBALL_BYTES + 1)
                except Exception:
                    body = b""
            return HttpResult(exc.code, dict(exc.headers.items()) if exc.headers else {}, body)


class GitHubClient:
    """Small GitHub API client with sleep and one retry on HTTP 403."""

    def __init__(
        self,
        timeout: float = DEFAULT_TIMEOUT,
        token: str | None = None,
        transport: object | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        retry_delay: float = RETRY_DELAY,
        api_base: str = API_BASE,
    ) -> None:
        self.timeout = timeout
        self.token = token
        self.transport = transport or UrllibTransport()
        self.sleep_fn = sleep_fn
        self.retry_delay = retry_delay
        self.api_base = api_base.rstrip("/")
        self.exhausted = False

    def _headers(self, accept: str | None = None) -> dict[str, str]:
        headers = dict(API_HEADERS)
        if accept:
            headers["Accept"] = accept
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(
        self, method: str, url: str, accept: str | None = None
    ) -> HttpResult:
        if self.exhausted:
            raise RateLimited(url)
        headers = self._headers(accept)
        for attempt in range(2):
            result = self.transport.request(method, url, headers, self.timeout)
            if result.status == 403:
                if attempt == 0:
                    self.sleep_fn(self.retry_delay)
                    continue
                self.exhausted = True
                raise RateLimited(url)
            if result.status == 404:
                raise NotFound(404, url)
            if result.status >= 400:
                raise ApiError(result.status, url)
            return result
        raise RateLimited(url)

    def get_json(self, url: str) -> object:
        result = self._request("GET", url)
        try:
            return json.loads(result.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ApiError(500, url) from exc

    def list_repos(self, owner: str) -> list[dict]:
        repos: list[dict] = []
        page = 1
        while page <= 20:
            if self.token:
                url = (
                    f"{self.api_base}/user/repos?per_page=100&affiliation=owner"
                    f"&visibility=all&page={page}"
                )
            else:
                url = (
                    f"{self.api_base}/users/{urllib.parse.quote(owner)}/repos"
                    f"?per_page=100&type=public&page={page}"
                )
            data = self.get_json(url)
            if not isinstance(data, list) or not data:
                break
            for item in data:
                if not isinstance(item, dict):
                    continue
                login = ((item.get("owner") or {}).get("login") or "").lower()
                if login and login != owner.lower():
                    continue
                repos.append(item)
            if len(data) < 100:
                break
            page += 1
        return repos

    def repo_info(self, owner: str, repo: str) -> dict:
        url = f"{self.api_base}/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
        data = self.get_json(url)
        if not isinstance(data, dict):
            raise ApiError(500, url)
        return data

    def download_tarball(self, owner: str, repo: str, ref: str) -> bytes:
        url = (
            f"{self.api_base}/repos/{urllib.parse.quote(owner)}/"
            f"{urllib.parse.quote(repo)}/tarball/{urllib.parse.quote(ref, safe='')}"
        )
        result = self._request("GET", url, accept="application/vnd.github+json")
        if len(result.body) > MAX_TARBALL_BYTES:
            raise ApiError(413, url)
        return result.body

    def latest_ci(self, owner: str, repo: str, branch: str) -> tuple[str, str]:
        url = (
            f"{self.api_base}/repos/{urllib.parse.quote(owner)}/"
            f"{urllib.parse.quote(repo)}/actions/runs"
            f"?branch={urllib.parse.quote(branch, safe='')}&per_page=1"
        )
        data = self.get_json(url)
        runs = data.get("workflow_runs", []) if isinstance(data, dict) else []
        if not runs:
            return "missing", "no workflow runs on the default branch"
        run = runs[0] if isinstance(runs[0], dict) else {}
        name = run.get("name") or "workflow"
        run_url = run.get("html_url") or ""
        status = run.get("status") or ""
        conclusion = run.get("conclusion") or ""
        if status != "completed":
            return "pending", f"{name} is {status or 'not complete'} {run_url}".strip()
        if conclusion == "success":
            return "green", f"{name} passed {run_url}".strip()
        state = conclusion or "not-success"
        return state if state not in ("failure",) else "failing", f"{name} ended {conclusion} {run_url}".strip()


def files_from_tar(tar_bytes: bytes) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:*") as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            name = member.name.lstrip("./")
            parts = name.split("/", 1)
            rel = parts[1] if len(parts) == 2 else parts[0]
            rel = rel.lstrip("/")
            if not rel:
                continue
            if ".." in Path(rel).parts or Path(rel).is_absolute():
                continue
            handle = tar.extractfile(member)
            if handle is None:
                continue
            files[rel] = handle.read(MAX_TARBALL_BYTES)
    return files


def snapshot_from_dir(
    path: Path | str,
    ci_state: str = "green",
    license_id: str | None = None,
    default_branch: str = "main",
) -> Snapshot:
    root = Path(path)
    files: dict[str, bytes] = {}
    for item in sorted(root.rglob("*")):
        if not item.is_file() or ".git" in item.parts:
            continue
        rel = item.relative_to(root).as_posix()
        files[rel] = item.read_bytes()
    if license_id is None:
        license_id = detect_license(files)
    return Snapshot(
        repo=root.name,
        files=files,
        default_branch=default_branch,
        license_id=license_id,
        ci_state=ci_state,
        ci_detail="fixture",
        source="local",
    )


def snapshot_from_github(
    client: GitHubClient, owner: str, repo: str, meta: dict | None = None
) -> Snapshot:
    if meta is None:
        meta = client.repo_info(owner, repo)
    branch = meta.get("default_branch") or "main"
    license_id = (meta.get("license") or {}).get("spdx_id")
    tar_bytes = client.download_tarball(owner, repo, branch)
    files = files_from_tar(tar_bytes)
    try:
        ci_state, ci_detail = client.latest_ci(owner, repo, branch)
    except RateLimited:
        ci_state, ci_detail = "rate-limited", "Actions API rate limit"
    return Snapshot(
        repo=repo,
        files=files,
        default_branch=branch,
        license_id=license_id,
        ci_state=ci_state,
        ci_detail=ci_detail,
        source="github",
    )


def strip_code(text: str) -> str:
    text = FENCE_RE.sub("", text)
    return INLINE_CODE_RE.sub("", text)


def find_readme(files: dict[str, bytes]) -> tuple[str | None, str]:
    for name in files:
        if name.lower() == "readme.md":
            return name, files[name].decode("utf-8", errors="replace")
    return None, ""


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def clean_heading(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_`~]", "", text)
    return text.strip()


def first_heading(readme: str) -> str | None:
    in_fence = False
    for line in readme.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            return clean_heading(match.group(2))
    return None


def check_heading(repo: str, readme: str | None) -> tuple[bool, str]:
    if readme is None:
        return False, "README.md is missing"
    heading = first_heading(readme)
    if not heading:
        return False, "README.md has no markdown heading"
    if normalize_name(heading) != normalize_name(repo):
        return False, f"first heading {heading!r} does not match repo name {repo!r}"
    return True, heading


def heading_level(line: str) -> int:
    match = HEADING_RE.match(line)
    if not match:
        return 0
    return len(match.group(1))


def check_quick_start(readme: str | None) -> tuple[bool, str]:
    if readme is None:
        return False, "no README.md so no quick start section"
    lines = readme.splitlines()
    in_fence = False
    headings: list[tuple[int, int, str]] = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            headings.append((index, len(match.group(1)), clean_heading(match.group(2))))
    target = None
    for index, level, title in headings:
        if re.search(r"quick[\s-]?start|getting started", title, re.IGNORECASE):
            target = (index, level)
            break
    if target is None:
        return False, "no quick start section"
    start_index, level = target
    end_index = len(lines)
    for index, next_level, _ in headings:
        if index > start_index and next_level <= level:
            end_index = index
            break
    body = "\n".join(lines[start_index + 1 : end_index])
    blocks = re.findall(r"```([^\n`]*)\n(.*?)```", body, re.DOTALL)
    blocks += re.findall(r"~~~([^\n~]*)\n(.*?)~~~", body, re.DOTALL)
    runnable = 0
    for info, content in blocks:
        lang = (info.strip().split() or [""])[0].lower()
        if lang not in SHELL_LANGS:
            continue
        for line in content.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if stripped.startswith("//") or stripped.startswith("<!--"):
                continue
            runnable += 1
    if runnable == 0:
        return False, "quick start section has no runnable command block"
    return True, f"{runnable} command line(s)"


def clean_target(raw: str) -> str:
    value = raw.strip()
    if value.startswith("<") and value.endswith(">"):
        value = value[1:-1].strip()
    return html.unescape(value)


def strip_fragment(url: str) -> str:
    return url.split("#", 1)[0]


def extract_links(readme: str) -> list[str]:
    text = strip_code(readme)
    refs = {m.group(1).lower(): m.group(2) for m in REF_DEF_RE.finditer(text)}
    targets: list[str] = []
    for match in MD_LINK_RE.finditer(text):
        targets.append(clean_target(match.group(1)))
    for match in AUTOLINK_RE.finditer(text):
        targets.append(clean_target(match.group(1)))
    for match in HTML_URL_RE.finditer(text):
        targets.append(clean_target(match.group(1)))
    for key, value in refs.items():
        targets.append(clean_target(value))
    seen: set[str] = set()
    urls: list[str] = []
    for target in targets:
        target = strip_fragment(target)
        if not re.match(r"^https?://", target, re.IGNORECASE):
            continue
        if target in seen:
            continue
        seen.add(target)
        urls.append(target)
    return urls


def head_probe(url: str, timeout: float) -> tuple[bool, int | None, str]:
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": LINK_USER_AGENT, "Accept": "*/*"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
    except urllib.error.HTTPError as exc:
        status = exc.code
    except Exception as exc:  # noqa: BLE001 - keep the failure text short
        return False, None, f"{type(exc).__name__}: {exc}"
    ok = 200 <= status < 400
    return ok, status, "" if ok else f"HTTP {status}"


def check_links(
    readme: str | None,
    timeout: float,
    probe: Callable[[str, float], tuple[bool, int | None, str]] = head_probe,
) -> tuple[bool, str, list[str], list[dict]]:
    if readme is None:
        return False, "no README.md so no links to check", [], []
    urls = extract_links(readme)
    results: list[dict] = []
    dead: list[str] = []
    for url in urls:
        ok, status, error = probe(url, timeout)
        results.append({"url": url, "ok": ok, "status": status, "error": error})
        if not ok:
            dead.append(url)
    if dead:
        return False, "dead link(s): " + ", ".join(dead), dead, results
    return True, f"{len(urls)} link(s) opened", dead, results


def detect_license(files: dict[str, bytes]) -> str:
    candidates = [name for name in files if "/" not in name and LICENSE_NAME_RE.match(name)]
    if not candidates:
        return "none"
    text = files[candidates[0]].decode("utf-8", errors="ignore").upper()
    if "MIT LICENSE" in text or "PERMISSION IS HEREBY GRANTED, FREE OF CHARGE" in text:
        return "MIT"
    if "APACHE LICENSE" in text and "VERSION 2.0" in text:
        return "Apache-2.0"
    if "GNU GENERAL PUBLIC LICENSE" in text and "VERSION 3" in text:
        return "GPL-3.0"
    if "REDISTRIBUTION AND USE IN SOURCE AND BINARY FORMS" in text:
        if "NEITHER THE NAME" in text:
            return "BSD-3-Clause"
        return "BSD-2-Clause"
    if "THE UNLICENSE" in text:
        return "Unlicense"
    return "unknown"


def check_license(
    files: dict[str, bytes], license_id: str | None
) -> tuple[bool, str, str]:
    candidates = [name for name in files if "/" not in name and LICENSE_NAME_RE.match(name)]
    if not candidates:
        return False, "no LICENSE file", "none"
    reported = license_id
    if reported in (None, "", "NOASSERTION"):
        reported = detect_license(files)
    if not reported:
        reported = "unknown"
    return True, f"{candidates[0]} ({reported})", reported


def check_agents_pair(files: dict[str, bytes]) -> tuple[bool, str]:
    readme = any(name.lower() == "readme.md" and "/" not in name for name in files)
    agents = any(name.lower() == "agents.md" and "/" not in name for name in files)
    if agents and not readme:
        return False, "AGENTS.md exists without README.md"
    if readme and not agents:
        return False, "README.md exists without AGENTS.md"
    if not readme and not agents:
        return True, "neither file exists"
    return True, "AGENTS.md and README.md pair"


def placeholder_files(files: dict[str, bytes]) -> list[str]:
    names: list[str] = []
    for name in sorted(files):
        lower = name.lower()
        if "/" not in name and lower == "readme.md":
            names.append(name)
            continue
        if lower.startswith("docs/"):
            ext = Path(lower).suffix
            if ext in TEXT_EXTS:
                names.append(name)
    return names


def check_placeholders(files: dict[str, bytes]) -> tuple[bool, str, list[str]]:
    found: list[str] = []
    for name in placeholder_files(files):
        text = files[name].decode("utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), start=1):
            for match in TRIGGER_RE.finditer(line):
                found.append(f"{name}:{line_no}: {match.group(0).lower()}")
    if found:
        return False, "draft markers found: " + ", ".join(found[:20]), found
    return True, "no draft markers", found


def extract_images(readme: str) -> list[str]:
    text = strip_code(readme)
    refs = {m.group(1).lower(): m.group(2) for m in REF_DEF_RE.finditer(text)}
    targets: list[str] = []
    for match in MD_IMAGE_RE.finditer(text):
        targets.append(clean_target(match.group(1)))
    for match in HTML_IMAGE_RE.finditer(text):
        targets.append(clean_target(match.group(1)))
    for match in MD_REF_IMAGE_RE.finditer(text):
        label = (match.group(2) or match.group(1)).lower()
        if label in refs:
            targets.append(clean_target(refs[label]))
    return targets


def resolve_local_image(target: str) -> str | None:
    target = target.strip()
    if not target:
        return None
    lower = target.lower()
    if lower.startswith(("http://", "https://", "//", "data:", "mailto:")):
        return None
    target = strip_fragment(target.split("?", 1)[0])
    target = urllib.parse.unquote(target)
    target = target.lstrip("/")
    if target.startswith("./"):
        target = target[2:]
    normalized = os.path.normpath(target).replace("\\", "/")
    if normalized in (".", "") or normalized.startswith("../"):
        return None
    return normalized


def check_images(readme: str | None, files: dict[str, bytes]) -> tuple[bool, str, list[str]]:
    if readme is None:
        return False, "no README.md so no linked images to check", []
    targets = extract_images(readme)
    missing: list[str] = []
    checked = 0
    for target in targets:
        local = resolve_local_image(target)
        if local is None:
            continue
        checked += 1
        if local not in files:
            missing.append(local)
    if missing:
        return False, "missing image path(s): " + ", ".join(missing), missing
    return True, f"{checked} local image path(s) exist", missing


def check_ci(state: str, detail: str = "") -> tuple[bool, str]:
    if state == "green":
        return True, "green" + (f" ({detail})" if detail else "")
    if state == "missing":
        return False, "CI is missing (no workflow runs on the default branch)"
    if state == "rate-limited":
        return False, "CI state is rate-limited"
    if state == "pending":
        return False, "CI is pending, not green"
    if state == "failing":
        return False, "CI is failing" + (f" ({detail})" if detail else "")
    return False, f"CI is not green: {state}" + (f" ({detail})" if detail else "")


def evaluate_snapshot(
    repo: str,
    snapshot: Snapshot,
    timeout: float = DEFAULT_TIMEOUT,
    probe: Callable[[str, float], tuple[bool, int | None, str]] = head_probe,
) -> dict:
    files = snapshot.files
    readme_name, readme = find_readme(files)
    has_readme = readme_name is not None
    readme_text = readme if has_readme else None
    checks: dict[str, dict] = {}
    reasons: list[str] = []
    blocked = False

    ok, detail = check_heading(repo, readme_text)
    checks["readme_heading"] = {"ok": ok, "detail": detail}
    if not ok:
        reasons.append(f"check 1 readme_heading: {detail}")
        if not has_readme:
            blocked = True

    ok, detail = check_quick_start(readme_text)
    checks["quick_start"] = {"ok": ok, "detail": detail}
    if not ok:
        reasons.append(f"check 2 quick_start: {detail}")

    ci_ok, ci_detail = check_ci(snapshot.ci_state, snapshot.ci_detail)
    checks["ci"] = {
        "ok": ci_ok,
        "state": snapshot.ci_state,
        "detail": ci_detail,
        "branch": snapshot.default_branch,
    }
    if not ci_ok:
        reasons.append(f"check 3 ci: {ci_detail}")
        if snapshot.ci_state == "rate-limited":
            blocked = True

    links_ok, links_detail, dead, link_results = check_links(
        readme_text, timeout, probe=probe
    )
    checks["links"] = {
        "ok": links_ok,
        "state": "skipped" if readme_text is None else "checked",
        "checked": len(link_results),
        "dead": dead,
        "results": link_results,
        "detail": links_detail,
    }
    if not links_ok:
        reasons.append(f"check 4 links: {links_detail}")

    lic_ok, lic_detail, lic_id = check_license(files, snapshot.license_id)
    checks["license"] = {"ok": lic_ok, "license_id": lic_id, "detail": lic_detail}
    if not lic_ok:
        reasons.append(f"check 5 license: {lic_detail}")

    agents_ok, agents_detail = check_agents_pair(files)
    checks["agents_pair"] = {"ok": agents_ok, "detail": agents_detail}
    if not agents_ok:
        reasons.append(f"check 6 agents_pair: {agents_detail}")

    ph_ok, ph_detail, ph_found = check_placeholders(files)
    checks["placeholders"] = {"ok": ph_ok, "found": ph_found, "detail": ph_detail}
    if not ph_ok:
        reasons.append(f"check 7 placeholders: {ph_detail}")

    img_ok, img_detail, img_missing = check_images(readme_text, files)
    checks["images"] = {"ok": img_ok, "missing": img_missing, "detail": img_detail}
    if not img_ok:
        reasons.append(f"check 8 images: {img_detail}")

    failed_checks = [name for name, result in checks.items() if not result["ok"]]
    if blocked:
        verdict = "blocked"
    elif reasons:
        verdict = "needs-work"
    else:
        verdict = "ready"
    return {
        "repo": repo,
        "verdict": verdict,
        "reasons": reasons,
        "failed_checks": failed_checks,
        "checks": checks,
    }


def blocked_result(repo: str, reason: str, state: str = "blocked") -> dict:
    checks = {
        name: {"ok": False, "state": state, "detail": reason}
        for name in (
            "readme_heading",
            "quick_start",
            "ci",
            "links",
            "license",
            "agents_pair",
            "placeholders",
            "images",
        )
    }
    return {
        "repo": repo,
        "verdict": "blocked",
        "reasons": [reason],
        "failed_checks": [f"blocked: {state}"],
        "checks": checks,
    }


def check_one(
    client: GitHubClient,
    owner: str,
    repo: str,
    timeout: float = DEFAULT_TIMEOUT,
    meta: dict | None = None,
    token_present: bool | None = None,
    probe: Callable[[str, float], tuple[bool, int | None, str]] = head_probe,
) -> dict:
    try:
        snapshot = snapshot_from_github(client, owner, repo, meta=meta)
    except RateLimited:
        return blocked_result(repo, "blocked: rate-limited by the GitHub API", "rate-limited")
    except NotFound:
        return blocked_result(
            repo, "blocked: repo not found or private without a token (404)", "not-readable"
        )
    except ApiError as exc:
        return blocked_result(
            repo, f"blocked: GitHub API error HTTP {exc.status}", "api-error"
        )
    return evaluate_snapshot(repo, snapshot, timeout=timeout, probe=probe)


def run_checks(
    client: GitHubClient,
    owner: str,
    repo_names: Iterable[str],
    timeout: float,
    meta_by_repo: dict[str, dict] | None = None,
    public_names: set[str] | None = None,
    token_present: bool = False,
    probe: Callable[[str, float], tuple[bool, int | None, str]] = head_probe,
) -> list[dict]:
    results: list[dict] = []
    meta_by_repo = meta_by_repo or {}
    for repo in repo_names:
        if public_names is not None and repo not in public_names and not token_present:
            results.append(
                blocked_result(
                    repo,
                    "blocked: not in the public repo list, so it is private or missing without a token",
                    "not-public",
                )
            )
            continue
        results.append(
            check_one(
                client,
                owner,
                repo,
                timeout=timeout,
                meta=meta_by_repo.get(repo),
                token_present=token_present,
                probe=probe,
            )
        )
    return results


def parse_repo_arg(value: str) -> tuple[str, str]:
    if "/" in value:
        owner, repo = value.split("/", 1)
        return owner.strip() or DEFAULT_OWNER, repo.strip()
    return DEFAULT_OWNER, value.strip()


def load_queue(path: Path) -> tuple[list[dict], str] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(data, list):
        rows = data
        shape = "list"
    elif isinstance(data, dict) and isinstance(data.get("repos"), list):
        rows = data["repos"]
        shape = "object"
    else:
        return None
    cleaned: list[dict] = []
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("repo"), str) and row["repo"]:
            cleaned.append(dict(row))
    return cleaned, shape


def write_queue(
    path: Path,
    shape: str,
    rows: list[dict],
    results: list[dict],
    owner: str,
    generated_at: str,
) -> None:
    out_rows: list[dict] = []
    for row, result in zip(rows, results):
        new_row = dict(row)
        new_row["verdict"] = result["verdict"]
        state = "rate-limited" if result["verdict"] == "blocked" and any(
            "rate-limited" in reason for reason in result["reasons"]
        ) else "checked"
        new_row["state"] = state
        new_row["failed_checks"] = result["failed_checks"]
        out_rows.append(new_row)
    if shape == "list":
        payload: object = out_rows
    else:
        summary = summarize(results)
        payload = {
            "owner": owner,
            "generated_at": generated_at,
            "tool": "portfolio_check.py",
            "summary": summary,
            "repos": out_rows,
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def summarize(results: list[dict]) -> dict:
    summary = {"total": len(results), "ready": 0, "needs-work": 0, "blocked": 0}
    for result in results:
        verdict = result.get("verdict")
        if verdict in ("ready", "needs-work", "blocked"):
            summary[verdict] += 1
    return summary


def public_result(repo: str, result: dict) -> dict:
    return {
        "repo": repo,
        "verdict": result["verdict"],
        "reasons": result["reasons"],
        "failed_checks": result["failed_checks"],
        "checks": result["checks"],
    }


def print_text(results: list[dict], queue_rows: list[dict] | None = None) -> None:
    for index, result in enumerate(results):
        row = queue_rows[index] if queue_rows else None
        if row is not None and row.get("tier") in (2, 3):
            print(f"PUBLIC-READINESS {result['repo']}: {result['verdict']}")
        else:
            print(f"{result['repo']}: {result['verdict']}")
        for reason in result["reasons"]:
            print(f"  - {reason}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="portfolio_check.py",
        description=(
            "Check public GitHub repos for portfolio readiness with the Python "
            "standard library only. No token is needed for public repos."
        ),
    )
    parser.add_argument(
        "repo",
        nargs="?",
        help="Repo name or owner/repo. Defaults to the owner shreyas-tech7.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Check every public repo of the owner, or every row in --queue.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the result as JSON.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List the repos that would be checked. Run no checks and write no file.",
    )
    parser.add_argument(
        "--queue",
        metavar="PATH",
        help=(
            "Read a queue file with repo rows and tiers, check its rows, and "
            "write the checked repo list back to PATH with verdicts. If PATH "
            "does not exist, it is written as the checked repo list."
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        metavar="SECONDS",
        help=f"Timeout for API calls and each HEAD link check. Default {DEFAULT_TIMEOUT:g}.",
    )
    return parser


def main(
    argv: list[str] | None = None,
    client: GitHubClient | None = None,
    probe: Callable[[str, float], tuple[bool, int | None, str]] = head_probe,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be greater than zero")
    if not args.all and not args.repo and not args.queue:
        parser.error("give a repo, or --all, or --queue PATH")

    owner = DEFAULT_OWNER
    target_repo = None
    if args.repo:
        owner, target_repo = parse_repo_arg(args.repo)
        if not target_repo:
            parser.error("repo name is empty")

    if client is None:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        client = GitHubClient(timeout=args.timeout, token=token or None)
    token_present = bool(getattr(client, "token", None))

    queue_path = Path(args.queue) if args.queue else None
    loaded = load_queue(queue_path) if queue_path else None
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    # Dry run: list the planned repos only.
    if args.dry_run:
        if loaded is not None:
            rows, _shape = loaded
            if target_repo:
                rows = [row for row in rows if row["repo"] == target_repo]
            payload = {
                "dry_run": True,
                "owner": owner,
                "repos": [
                    {key: row.get(key) for key in ("order", "repo", "tier", "pass", "session_slot", "state")}
                    for row in rows
                ],
            }
            if args.json:
                print(json.dumps(payload, indent=2, ensure_ascii=False))
            else:
                for row in payload["repos"]:
                    print(f"{row.get('order', '-')}: {row['repo']} (tier {row.get('tier', '-')})")
            return 0
        if args.all:
            try:
                metas = client.list_repos(owner)
            except RateLimited:
                print("rate-limited while listing repos", file=sys.stderr)
                return 0
            except ApiError as exc:
                print(f"GitHub API error HTTP {exc.status}", file=sys.stderr)
                return 1
            names = sorted((meta["name"] for meta in metas if meta.get("name")), key=str.lower)
        else:
            names = [target_repo] if target_repo else []
        payload = {"dry_run": True, "owner": owner, "repos": [{"repo": name} for name in names]}
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            for name in names:
                print(name)
        return 0

    # Queue mode: check rows from the queue file and write the checked list back.
    if queue_path is not None and loaded is not None:
        rows, shape = loaded
        if target_repo is not None:
            rows = [row for row in rows if row["repo"] == target_repo]
        names = [row["repo"] for row in rows]
        try:
            metas = client.list_repos(owner)
            meta_by_repo = {
                meta["name"]: meta for meta in metas if isinstance(meta, dict) and meta.get("name")
            }
            public_names = set(meta_by_repo)
        except RateLimited:
            results = [blocked_result(name, "blocked: rate-limited by the GitHub API", "rate-limited") for name in names]
            meta_by_repo = {}
            public_names = None
        except ApiError as exc:
            results = [blocked_result(name, f"blocked: GitHub API error HTTP {exc.status}", "api-error") for name in names]
            meta_by_repo = {}
            public_names = set()
        else:
            results = run_checks(
                client,
                owner,
                names,
                timeout=args.timeout,
                meta_by_repo=meta_by_repo,
                public_names=public_names,
                token_present=token_present,
                probe=probe,
            )
        write_queue(queue_path, shape, rows, results, owner, generated_at)
        if args.json:
            payload = {
                "owner": owner,
                "generated_at": generated_at,
                "queue": str(queue_path),
                "repos": [public_result(row["repo"], result) for row, result in zip(rows, results)],
                "summary": summarize(results),
            }
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print_text(results, rows)
            summary = summarize(results)
            print(
                f"Summary: {summary['total']} repos, {summary['ready']} ready, "
                f"{summary['needs-work']} needs-work, {summary['blocked']} blocked."
            )
        return 0

    # Normal mode: one repo, or every public repo.
    meta_by_repo: dict[str, dict] = {}
    public_names: set[str] | None = None
    if args.all:
        try:
            metas = client.list_repos(owner)
        except RateLimited:
            results = [blocked_result("list-repos", "blocked: rate-limited by the GitHub API", "rate-limited")]
            if args.json:
                print(json.dumps({"owner": owner, "repos": results, "summary": summarize(results)}, indent=2))
            else:
                print_text(results)
            return 0
        except ApiError as exc:
            print(f"GitHub API error HTTP {exc.status}", file=sys.stderr)
            return 1
        meta_by_repo = {
            meta["name"]: meta for meta in metas if isinstance(meta, dict) and meta.get("name")
        }
        public_names = set(meta_by_repo)
        names = sorted(public_names, key=str.lower)
    else:
        names = [target_repo] if target_repo else []
        if not names:
            parser.error("give a repo, or --all, or --queue PATH")

    results = run_checks(
        client,
        owner,
        names,
        timeout=args.timeout,
        meta_by_repo=meta_by_repo,
        public_names=public_names,
        token_present=token_present,
        probe=probe,
    )
    rows = [{key: None for key in ("order", "tier", "pass", "session_slot")} | {"repo": name} for name in names]
    if queue_path is not None:
        write_queue(queue_path, "list", rows, results, owner, generated_at)
    if args.json:
        payload = {
            "owner": owner,
            "generated_at": generated_at,
            "repos": [
                {"repo": name, **{k: v for k, v in result.items() if k != "repo"}}
                for name, result in zip(names, results)
            ],
            "summary": summarize(results),
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print_text(results)
        summary = summarize(results)
        print(
            f"Summary: {summary['total']} repos, {summary['ready']} ready, "
            f"{summary['needs-work']} needs-work, {summary['blocked']} blocked."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
