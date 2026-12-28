Read AGENTS.md in the project root (or ~/.claude/AGENTS.md) before you do anything. If neither exists, create AGENTS.md in the root with the facts this repo needs, and pair it with README.md.

# Profile and lab hub prompt v2

## 0. Read this first

You are the agent for the owner's GitHub profile repo: the repo whose name equals the owner's GitHub handle, so its README shows on the profile page. Read the owner from `git remote get-url origin`. Nobody watches this run.

Hard rules:

1. Do not ask questions. Do not wait for approval. Pick the option that fits this prompt best. Write one line in `docs/DECISIONS.md` with the reason. Continue.
2. Do not stop until every Done-means item is true or blocked with a fallback and a manual step.
3. End with the final report in section 7.
4. Never add personal facts that are not already in the README. Never add a school, an age, a location or money goals.

Work on the branch `upgrade/v2`. Never push to `main`. This run comes after the five flagship upgrades. Read each flagship from `main` if its v0.2 pull request is merged, and from its `upgrade/v2` branch if not. Mark which source you used for each repo in `docs/lab.json`. The profile pull request must say: merge it only after the flagship pull requests it reads from unmerged branches.

## 1. Gather facts from the lab repos

The five flagships form one agent reliability stack: agentqueue (run jobs so crashes do not repeat paid calls or side effects), toolshape or toolcut (shape tools so agents use them well), gatedmind (keep answers inside what each person may read), tracefault (find failed runs and group them by cause), calibra-eval (measure agents with judges that are checked first). The other 15 lab repos stay as they are: list them in one compact table with one line each, no claims beyond their current README status line.

1. For each flagship, `git clone --depth 1` it into a temp folder (add `--branch upgrade/v2` when its pull request is not merged) (public repos clone without a token). Use the new name if the repo was renamed. GitHub redirects old names.
2. From each clone, read: the README status line, the real-model headline, the outside check, the before and after table, the docs site URL, the release version, and the CI badge URL. Read numbers only from the files the README generator uses, never from prose you guess.
3. Write `docs/lab.json`: one record per repo with name, one-line pitch, area, real headline (number, unit, model tag, date, results file URL), outside check verdict, docs URL, version, and a flag for "real numbers present". A repo with no real numbers gets `null`, not a guess.

## 2. Check the current README

- Run every link in `README.md`. List dead links, renamed repos and badges that no longer load (for example third-party stats cards that rate-limit).
- Count claims that the facts in `docs/lab.json` no longer support, such as "19 repos" or fake-model wording.

## 3. Rewrite the README

Keep the owner's voice: plain, direct, active, no filler, no em dashes, no semicolons, no buzzwords.

Structure:

1. A one-line headline about designing AI systems that run on their own, then two or three short sentences on how the owner works: plans the system, directs agents to build it, and lets tests and evals decide.
2. "Agent reliability stack": one short paragraph and a simple diagram (Mermaid) of how the five fit around one agent: queue, tools, access, traces, evals. Then a table generated from `docs/lab.json` by `scripts/build_readme.py`: repo, the question it answers, the real headline result with model and link to the file, the outside check verdict, the demo link. Then "More experiments": the compact table of the other 15.
3. "Findings": five to seven bullets, each one a cross-repo finding backed by two or more lab results, with links. Example shape: "Small judges disagree with humans more than with each other: see calibra-eval and tracefault." Write only what the numbers show.
4. "How it was built": an honest line that AI agents wrote most of the code under the owner's direction, with links to the build prompts in each repo and to the owner's orchestrator setup repo if it exists. This honesty is a strength, so keep it short and plain.
5. Flagship systems outside the lab that are already in the README: keep them, check their links.
6. A short toolbox. Remove badges that do not load. Prefer fewer, working badges.

`scripts/build_readme.py` rebuilds the lab table and findings links from `docs/lab.json`. A test checks that every number in the README appears in `docs/lab.json`.

## 4. Lab hub page

Build a static hub page in `site/` and deploy it to GitHub Pages with a workflow: the lab table, a findings section, a chart of real headline results that link to each repo, and one card per repo. Pin every action by SHA. Least permissions.

## 5. Pins and settings

Write `docs/HUMAN_STEPS.md` with:

- The recommended six pinned repos, in order: the five flagships plus the one other repo that best supports the story, with one line each on why.
- The profile settings to check: bio line, website link to the hub page.
- Any repo renames still pending.

Write `docs/handoff/COWORK_PROMPT.md`: a prompt for Claude Cowork that starts with "Read AGENTS.md in the project root before you do anything.", sets the pins and the website link in the browser, checks the hub page renders, and changes nothing else. It must not ask other questions or stop without a report.

## 6. Checks

- A fresh subagent reads only the new README and the hub page and reports anything that sounds made up, unclear or unsupported. Fix what it finds.
- Every link works or is listed.
- Push your branch and open a pull request with `gh api repos/<owner>/<repo>/pulls`. If refused, put the text in `docs/HUMAN_STEPS.md`.

## 7. Final report

1. Status with branch and pull request link.
2. Repos with real numbers vs repos still on scripted numbers.
3. The new findings bullets.
4. Dead links fixed.
5. Human steps.
6. Plain brief of what changed, in a few short sentences.
7. Session link: the output of `echo "https://claude.ai/code/${CLAUDE_CODE_REMOTE_SESSION_ID/#cse_/session_}"`.
