#!/usr/bin/env python3
"""Build the lab table and findings in README.md and the static hub page from docs/lab.json."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB_PATH = ROOT / "docs" / "lab.json"
README_PATH = ROOT / "README.md"
SITE_PATH = ROOT / "site" / "index.html"

MD_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")


def load_lab() -> dict:
    return json.loads(LAB_PATH.read_text(encoding="utf-8"))


def render_table(data: dict) -> str:
    lines = [
        "| Repo | Question it answers | Real headline | Outside check | Demo |",
        "|---|---|---|---|---|",
    ]
    for repo in data["repos"]:
        name = f"[{repo['name']}]({repo['repo_url']})"
        if repo["source_ref"] != "main":
            name += f" (`{repo['source_ref']}`)"
        h = repo["headline"]
        headline = (
            f"**{h['number']}** {h['unit']} "
            f"({h['model_tag']}, {h['date']}) [results]({h['results_url']})"
        )
        if h.get("results_url_extra"):
            headline += f" [seed 2]({h['results_url_extra']})"
        oc = repo["outside_check"]
        outside = f"{oc['verdict']} [results]({oc['results_url']})"
        if repo.get("demo_url"):
            demo = f"[{repo['demo_label']}]({repo['demo_url']})"
        else:
            demo = "No live demo"
        lines.append(
            f"| {name} | {repo['pitch']} | {headline} | {outside} | {demo} |"
        )
    return "\n".join(lines)


def render_findings(data: dict) -> str:
    return "\n".join(f"- {finding['text']}" for finding in data["findings"])


def replace_block(text: str, start: str, end: str, body: str) -> str:
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    if not pattern.search(text):
        raise SystemExit(f"Markers not found in README.md: {start} ... {end}")
    return pattern.sub(f"{start}\n{body}\n{end}", text, count=1)


def md_links_to_html(text: str) -> str:
    out = html.escape(text)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = MD_LINK.sub(r'<a href="\2">\1</a>', out)
    return out


CSS = """
:root { color-scheme: light dark; --bg: #ffffff; --fg: #16181d; --muted: #5b6472; --card: #f5f6f8; --line: #d8dde5; --accent: #2f6fde; }
@media (prefers-color-scheme: dark) { :root { --bg: #0f1218; --fg: #e6e9ef; --muted: #9aa4b2; --card: #171c25; --line: #2a3240; --accent: #7aa7ff; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; }
main { max-width: 1080px; margin: 0 auto; padding: 2rem 1rem 4rem; }
h1 { font-size: 2rem; line-height: 1.15; margin: 0 0 0.5rem; }
h2 { font-size: 1.35rem; margin: 2.5rem 0 0.75rem; }
p { margin: 0.5rem 0; }
a { color: var(--accent); }
.muted { color: var(--muted); }
nav { display: flex; flex-wrap: wrap; gap: 1rem; margin: 1rem 0 0; font-size: 0.95rem; }
.table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 10px; }
table { border-collapse: collapse; width: 100%; font-size: 0.92rem; }
th, td { text-align: left; vertical-align: top; padding: 0.65rem 0.75rem; border-bottom: 1px solid var(--line); }
th { background: var(--card); }
tr:last-child td { border-bottom: 0; }
.chart { display: grid; gap: 0.9rem; margin-top: 1rem; }
.bar-row { display: grid; grid-template-columns: 9.5rem 1fr 4.5rem; gap: 0.75rem; align-items: center; text-decoration: none; color: inherit; }
.bar-name { font-weight: 600; }
.bar-track { height: 1rem; background: var(--card); border: 1px solid var(--line); border-radius: 999px; overflow: hidden; }
.bar-fill { display: block; height: 100%; background: var(--accent); border-radius: 999px; }
.bar-value { text-align: right; font-variant-numeric: tabular-nums; }
.bar-label { margin: -0.5rem 0 0 10.25rem; font-size: 0.85rem; color: var(--muted); }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 1rem 1.1rem; }
.card h3 { margin: 0 0 0.2rem; font-size: 1.1rem; }
.card p { font-size: 0.92rem; }
.meta { color: var(--muted); font-size: 0.82rem; }
ul.findings { padding-left: 1.2rem; }
ul.findings li { margin-bottom: 0.7rem; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.88em; }
footer { margin-top: 3rem; color: var(--muted); font-size: 0.88rem; }
@media (max-width: 640px) { .bar-row { grid-template-columns: 1fr 4rem; } .bar-track { grid-column: 1 / -1; order: 3; } .bar-label { margin-left: 0; } }
"""


def build_site(data: dict) -> str:
    rows = []
    for repo in data["repos"]:
        ref = (
            ""
            if repo["source_ref"] == "main"
            else f" (<code>{html.escape(repo['source_ref'])}</code>)"
        )
        h = repo["headline"]
        oc = repo["outside_check"]
        extra = ""
        if h.get("results_url_extra"):
            extra = (
                f' <a href="{html.escape(h["results_url_extra"], quote=True)}">seed 2</a>'
            )
        if repo.get("demo_url"):
            demo = f'<a href="{html.escape(repo["demo_url"], quote=True)}">{html.escape(repo["demo_label"])}</a>'
        else:
            demo = '<span class="muted">No live demo</span>'
        rows.append(
            "<tr>"
            f'<td><a href="{html.escape(repo["repo_url"], quote=True)}">{html.escape(repo["name"])}</a>{ref}</td>'
            f"<td>{html.escape(repo['pitch'])}</td>"
            f'<td><strong>{html.escape(h["number"])}</strong> {html.escape(h["unit"])} '
            f'({html.escape(h["model_tag"])}, {html.escape(h["date"])}) '
            f'<a href="{html.escape(h["results_url"], quote=True)}">results</a>{extra}</td>'
            f'<td>{html.escape(oc["verdict"])} '
            f'<a href="{html.escape(oc["results_url"], quote=True)}">results</a></td>'
            f"<td>{demo}</td>"
            "</tr>"
        )
    table_html = "\n".join(rows)

    chart_items = []
    for repo in data["repos"]:
        value = float(repo["chart_value"])
        width = max(0.0, min(100.0, value))
        chart_items.append(
            '<div class="chart-item">'
            f'<a class="bar-row" href="{html.escape(repo["repo_url"], quote=True)}">'
            f'<span class="bar-name">{html.escape(repo["name"])}</span>'
            f'<span class="bar-track"><span class="bar-fill" style="width:{width:.1f}%"></span></span>'
            f'<span class="bar-value">{html.escape(repo["chart_display"])}</span>'
            "</a>"
            f'<p class="bar-label">{html.escape(repo["chart_label"])}</p>'
            "</div>"
        )
    chart_html = "\n".join(chart_items)

    cards = []
    for repo in data["repos"]:
        h = repo["headline"]
        oc = repo["outside_check"]
        links = [
            f'<a href="{html.escape(repo["repo_url"], quote=True)}">repo</a>',
            f'<a href="{html.escape(h["results_url"], quote=True)}">headline results</a>',
            f'<a href="{html.escape(oc["results_url"], quote=True)}">outside check</a>',
        ]
        if repo.get("demo_url"):
            links.append(
                f'<a href="{html.escape(repo["demo_url"], quote=True)}">{html.escape(repo["demo_label"])}</a>'
            )
        if repo.get("docs_live") and repo.get("docs_url"):
            if repo["docs_url"] != repo.get("demo_url"):
                links.append(
                    f'<a href="{html.escape(repo["docs_url"], quote=True)}">docs</a>'
                )
        elif repo.get("docs_url"):
            links.append('<span class="muted">docs site pending Pages</span>')
        cards.append(
            '<article class="card">'
            f'<h3><a href="{html.escape(repo["repo_url"], quote=True)}">{html.escape(repo["name"])}</a></h3>'
            f'<p class="meta">v{html.escape(repo["version"])} &middot; {html.escape(repo["area"])} &middot; source: {html.escape(repo["source_ref"])}</p>'
            f"<p>{html.escape(repo['pitch'])}</p>"
            f"<p><strong>{html.escape(h['number'])}</strong> {html.escape(h['unit'])} "
            f"({html.escape(h['model_tag'])}, {html.escape(h['date'])})</p>"
            f"<p><strong>Outside check:</strong> {html.escape(oc['verdict'])}</p>"
            f"<p>{html.escape(repo['status_line'])}</p>"
            f'<p class="meta">{html.escape(repo["source_note"])}</p>'
            f"<p>{' &middot; '.join(links)}</p>"
            "</article>"
        )
    cards_html = "\n".join(cards)

    findings = "\n".join(
        f"<li>{md_links_to_html(finding['text'])}</li>" for finding in data["findings"]
    )

    source_note = next(
        (
            repo["source_note"]
            for repo in data["repos"]
            if repo["source_ref"] != "main"
        ),
        "",
    )
    updated = html.escape(data["meta"]["updated"])

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Shreyas: agent reliability stack</title>
<style>{CSS}</style>
</head>
<body>
<main>
<h1>Shreyas: AI systems that run on their own</h1>
<p>I design AI systems that run on their own, from a queue and tools to access checks and evals. I plan the system, direct agents to build it, and let tests and evals decide if it ships. Every project runs on free tiers first and reports its limits.</p>
<nav>
<a href="#stack">Lab table</a>
<a href="#chart">Headline rates</a>
<a href="#findings">Findings</a>
<a href="#cards">Repos</a>
<a href="https://github.com/shreyas-tech7">github.com/shreyas-tech7</a>
</nav>

<h2 id="stack">Agent reliability stack</h2>
<p>Five small public tools cover one agent run: agentqueue keeps jobs durable, toolshape shapes the tools, gatedmind enforces who may read what, tracefault groups failed runs by cause, and calibra-eval checks the judge before it grades anything.</p>
<div class="table-wrap">
<table>
<thead><tr><th>Repo</th><th>Question it answers</th><th>Real headline</th><th>Outside check</th><th>Demo</th></tr></thead>
<tbody>
{table_html}
</tbody>
</table>
</div>
<p class="muted">{html.escape(source_note)}</p>

<h2 id="chart">Real headline rates</h2>
<p class="muted">Each bar is that repo's own headline rate from its results files. The rates measure different things, so compare each bar with its label, not with its neighbour. Click a bar to open the repo.</p>
<div class="chart">
{chart_html}
</div>

<h2 id="findings">Findings</h2>
<ul class="findings">
{findings}
</ul>

<h2 id="cards">One card per repo</h2>
<div class="cards">
{cards_html}
</div>

<footer>
<p>Updated {updated}. Source data: docs/lab.json in <a href="https://github.com/shreyas-tech7/shreyas-tech7">shreyas-tech7/shreyas-tech7</a>. Only public repos are linked.</p>
</footer>
</main>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail if generated files differ instead of writing them.",
    )
    args = parser.parse_args(argv)

    data = load_lab()
    readme = README_PATH.read_text(encoding="utf-8")
    updated_readme = replace_block(
        readme, "<!-- lab:start -->", "<!-- lab:end -->", render_table(data)
    )
    updated_readme = replace_block(
        updated_readme,
        "<!-- findings:start -->",
        "<!-- findings:end -->",
        render_findings(data),
    )
    site = build_site(data)

    if args.check:
        stale = []
        if updated_readme != readme:
            stale.append("README.md")
        current_site = SITE_PATH.read_text(encoding="utf-8") if SITE_PATH.exists() else ""
        if site != current_site:
            stale.append("site/index.html")
        if stale:
            print("Generated files are out of date: " + ", ".join(stale))
            return 1
        print("Generated files match docs/lab.json.")
        return 0

    README_PATH.write_text(updated_readme, encoding="utf-8")
    SITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SITE_PATH.write_text(site, encoding="utf-8")
    print(f"Wrote README.md blocks and {SITE_PATH.relative_to(ROOT)} from docs/lab.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
