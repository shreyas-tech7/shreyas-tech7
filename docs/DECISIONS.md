# Decisions

Profile v2 upgrade, 2026-12-15. Branch `upgrade/v2`. Never pushed to `main`.

## 1. AGENTS.md created

The brief asks to read `AGENTS.md` in the project root or `~/.claude/AGENTS.md`. Neither existed. Step 0 of the upgrade prompt says to create a root `AGENTS.md` with the facts this repo needs, paired with `README.md`. Created `AGENTS.md`.

## 2. Public-only facts (brief correction a)

Checked the 15 non-flagship lab repos without a token through the GitHub API and plain https on 2026-12-15. All returned 404, so a visitor cannot open them. Treated all 15 as private. Removed their names and links from `README.md`. Dropped the "More experiments" table because none of the 15 is public.

## 3. Counts corrected (brief correction b)

The unauthenticated GitHub API lists 16 public repos for the owner, including this profile repo (15 besides it). Removed the "19 agent systems repos" badge and bullet and the "Public repos 30+" badge. The README gives no count that will drift. The count 16 is recorded in `docs/lab.json` under `meta`.

## 4. No private results in findings (brief correction c)

Every finding cites only the five public flagship repos and their results files. No private repo result is cited.

## 5. toolshape source (brief correction d)

Checked pull requests for the five flagships. agentqueue pull request 9, gatedmind pull request 4, tracefault pull request 9 and calibra-eval pull request 9 are merged, so those records read from `main`. toolshape pull request 5 (from `upgrade/v2` to `main`) is open, so the toolshape record reads from `upgrade/v2` and links to results files on that branch. The profile pull request says that toolshape pull request 5 must merge first.

## 6. Link check and dead links (brief correction e)

Checked every link in the old README without a token on 2026-12-15.

- Removed the table of 15 lab repos: all 15 repo URLs returned 404 without a token.
- Removed the GitHub activity graph image: the service returned 402.
- Removed the profile view badge and the public repo count badge. The owner can add a count again if wanted, but counts drift.
- Docs sites for toolshape, gatedmind and calibra-eval returned 404 because GitHub Pages is not enabled on those repos. Their README links point to those sites, but the sites are not linked from this README. Only the agentqueue docs site returned 200 and is linked.
- Kept and reverified the other repo, demo and stats card links: all returned 200 without a token. Note that stats cards from third parties can rate-limit over time.

## 7. Hub page and workflow

Built `site/index.html` from `docs/lab.json` with the lab table, a headline rate chart, one card per repo and the findings. Added `.github/workflows/pages.yml`, pinned by SHA with least permissions. The profile repo has Pages off (`has_pages` false). No settings were changed here, so the owner must set the Pages source to GitHub Actions. That step is in `docs/HUMAN_STEPS.md`.

## 8. Tools

The brief lists optional tools. Checked this environment: `gitleaks` is not installed and `~/.claude` (skills and plugins) does not exist. Superpowers, Ponytail and the blader/humanizer skill were therefore not available, and no new skill was installed, so no NVIDIA/SkillSpector scan was needed. The build script, site, test and checks use the Python standard library only. Ran a manual secret-pattern scan on all changed files before the push. A fresh subagent reviewed `README.md` and the hub page for unsupported or unclear claims before the push.

## 9. Owner steps

Owner-only items are in `docs/HUMAN_STEPS.md`: merge toolshape pull request 5 before this pull request, enable GitHub Pages (GitHub Actions source) for this repo and for toolshape, gatedmind and calibra-eval, set the six pins, bio line and website link, and run the Cowork prompt. No personal facts were added.
