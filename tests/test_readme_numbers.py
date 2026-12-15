import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_readme import (  # noqa: E402
    LAB_PATH,
    README_PATH,
    SITE_PATH,
    build_site,
    load_lab,
    render_findings,
    render_table,
)

URL_RE = re.compile(r"https?://\S+")
MD_TARGET_RE = re.compile(r"\]\([^)]*\)")
TAG_RE = re.compile(r"<[^>]+>")
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")


def prose_numbers(text: str) -> set[str]:
    text = FENCE_RE.sub(" ", text)
    text = COMMENT_RE.sub(" ", text)
    text = TAG_RE.sub(" ", text)
    text = MD_TARGET_RE.sub(" ", text)
    text = URL_RE.sub(" ", text)
    return set(NUMBER_RE.findall(text))


class ReadmeChecks(unittest.TestCase):
    def setUp(self) -> None:
        self.data = load_lab()
        self.readme = README_PATH.read_text(encoding="utf-8")
        self.site = SITE_PATH.read_text(encoding="utf-8") if SITE_PATH.exists() else ""

    def test_readme_matches_generator(self) -> None:
        self.assertIn(render_table(self.data), self.readme)
        self.assertIn(render_findings(self.data), self.readme)
        self.assertEqual(self.site, build_site(self.data))

    def test_every_readme_number_appears_in_lab_json(self) -> None:
        lab_text = json.dumps(self.data, ensure_ascii=False)
        missing = sorted(t for t in prose_numbers(self.readme) if t not in lab_text)
        self.assertEqual(missing, [], f"Numbers not backed by docs/lab.json: {missing}")

    def test_links_in_readme_and_site_use_known_public_repos(self) -> None:
        allowed = set(self.data["profile"]["public_repos"])
        combined = self.readme + "\n" + self.site
        for repo in re.findall(r"github\.com/shreyas-tech7/([\w.-]+)", combined):
            self.assertIn(repo, allowed, f"Unexpected repo link: {repo}")

    def test_lab_records_have_real_results(self) -> None:
        self.assertEqual(len(self.data["repos"]), 5)
        for repo in self.data["repos"]:
            self.assertTrue(repo["real_numbers"])
            self.assertTrue(repo["headline"]["results_url"].startswith("https://"))
            self.assertTrue(repo["outside_check"]["results_url"].startswith("https://"))
            self.assertIn(repo["source_ref"], ("main", "upgrade/v2"))


if __name__ == "__main__":
    unittest.main()
