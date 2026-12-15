# Human steps

Steps only the owner can do, in order. This session did not merge, tag, release, push to `main` or change settings. Branch: `upgrade/v2`. Pull request: open from `upgrade/v2` to `main` at https://github.com/shreyas-tech7/shreyas-tech7/pulls.

## 1. Merge order

1. Merge toolshape pull request 5 (`upgrade/v2` into `main`) first: https://github.com/shreyas-tech7/toolshape/pull/5. The profile README reads toolshape from that branch, so its numbers and results links match `upgrade/v2` until the merge. After the merge, change `source_ref` in `docs/lab.json` to `main` and run `python3 scripts/build_readme.py`.
2. Merge this profile pull request second: https://github.com/shreyas-tech7/shreyas-tech7/pulls.
3. The other four flagships read from `main` and their pull requests are already merged.

## 2. Turn on Pages for this repo

Open https://github.com/shreyas-tech7/shreyas-tech7/settings/pages and set Source to "GitHub Actions". The workflow `.github/workflows/pages.yml` then deploys `site/` to https://shreyas-tech7.github.io/shreyas-tech7/. Check that the lab table, chart, repo cards and findings load and that every link opens.

## 3. Turn on Pages for the docs sites (optional but links are waiting)

These repos have a Pages workflow in the repo, but Pages is off, so their docs URLs return 404. The profile links only agentqueue docs until these are on.

- toolshape: https://github.com/shreyas-tech7/toolshape/settings/pages, source "GitHub Actions". Makes https://shreyas-tech7.github.io/toolshape/viewer/ live.
- gatedmind: https://github.com/shreyas-tech7/gatedmind/settings/pages, source "GitHub Actions". Makes https://shreyas-tech7.github.io/gatedmind/demo/ live.
- calibra-eval: https://github.com/shreyas-tech7/calibra-eval/settings/pages, source "GitHub Actions". Makes https://shreyas-tech7.github.io/calibra-eval/ live.

## 4. Recommended six pinned repos, in order

1. agentqueue: first question in the stack, can a job crash without repeating paid calls or side effects?
2. toolshape: which MCP tool shape lets an agent use tools well?
3. gatedmind: do answers stay inside what each person may read?
4. tracefault: which agent runs failed, and what do they have in common?
5. calibra-eval: has the judge been checked before it measures the agent?
6. claude-orchestrator-stack: shows how the owner directs agents, and supports the "how it was built" story.

## 5. Profile settings

- Website link: https://shreyas-tech7.github.io/shreyas-tech7/ (after step 2 deploys).
- Bio line, if wanted: "I design AI systems that run on their own. Agent reliability stack: durable jobs, tool shapes, access rules, trace grouping, checked judges."
- Keep visibility and other settings as they are.

## 6. Repo renames pending

No repo renames are pending among public repos. One wording item: toolshape's README heading on `main` still says "toolcut". That is text, not a repo rename.

## 7. Browser steps

Run `docs/handoff/COWORK_PROMPT.md` in Claude Cowork after step 2 so it can set the pins and website link and check the live hub page.
