<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0D1117,50:1F6FEB,100:8B5CF6&height=220&section=header&text=Shreyas&fontColor=ffffff&fontSize=78&animation=fadeIn&fontAlignY=36&desc=AI%20systems%20that%20run%20on%20their%20own&descSize=19&descAlignY=58" width="100%" alt="Shreyas: AI systems that run on their own" />

</div>

# Shreyas

I design AI systems that run on their own.

I plan the system, direct agents to build it, and let tests and evals decide if it ships. Every project runs on free tiers first and reports its limits, including numbers that look bad.

## Agent reliability stack

Five small public tools cover the path of one agent run. agentqueue keeps jobs durable, toolshape shapes the tools, gatedmind enforces who may read what, tracefault groups failed runs by cause, and calibra-eval checks the judge before it grades anything. Each repo ships results files and its build prompts.

```mermaid
flowchart LR
  Q["agentqueue<br/>durable job queue"] --> A(("Agent"))
  A <--> T["toolshape<br/>MCP tool shapes"]
  A --> G["gatedmind<br/>access rules"]
  A --> F["tracefault<br/>traces and causes"]
  A --> C["calibra-eval<br/>checked judges"]
```

<!-- lab:start -->
| Repo | Question it answers | Real headline | Outside check | Demo |
|---|---|---|---|---|
| [agentqueue](https://github.com/shreyas-tech7/agentqueue) | Can an agent job crash without repeating paid calls or side effects? | **0 duplicate effects** and 0 of 1,200 jobs lost across 6 runs and 130 worker kills (llama3.2:1b and qwen2.5:1.5b, 2026-12-05) [results](https://github.com/shreyas-tech7/agentqueue/blob/main/results/record/main-3/summary.json) | huey on SQLite lost 41 of 1,200 jobs (3.4%) against 0 for agentqueue, paired p = 0.031. [results](https://github.com/shreyas-tech7/agentqueue/blob/main/results/record/main-3/summary.json) | [docs site and browser demo](https://shreyas-tech7.github.io/agentqueue/) |
| [toolshape](https://github.com/shreyas-tech7/toolshape) (`upgrade/v2`) | Which tool shape lets an agent use tools well? | **60%** pass rate on 40 tasks in shape D, task tools (qwen2.5:7b, 2026-12-08) [results](https://github.com/shreyas-tech7/toolshape/blob/upgrade/v2/results/record/full-2/qwen2.5-7b-s1/state.json) [seed 2](https://github.com/shreyas-tech7/toolshape/blob/upgrade/v2/results/record/full-2/qwen2.5-7b-s2/state.json) | Tool list 86.3% smaller and input tokens 73.0% lower for llama3.2:3b, against 99.95% tool list and 78.5% input token savings in published work, but shape C passed 0% to 2% of tasks. [results](https://github.com/shreyas-tech7/toolshape/blob/upgrade/v2/results/outside_check.json) | No live demo |
| [gatedmind](https://github.com/shreyas-tech7/gatedmind) | How do you keep answers inside what each person may read? | **0 leaks in 280 questions** mode 1 pre-filter, seed 2, also 0 in 280 for post-filter (qwen2.5:3b and llama3.2:3b, 2026-12-07) [results](https://github.com/shreyas-tech7/gatedmind/blob/main/results/llm-qwen2.5-3b-seed2.json) | OpenFGA v1.23.0 agreed with the built-in resolver on all 12,120 person and document pairs on both seeds, with 0 disagreements. [results](https://github.com/shreyas-tech7/gatedmind/blob/main/results/openfga-seed2.json) | No live demo |
| [tracefault](https://github.com/shreyas-tech7/tracefault) | Which agent runs failed, and what do they have in common? | **16/150 (10.7%) and 37/150 (24.7%)** real-model traces flagged by any detector in run r3-persistent-2026-12-04 (llama3-2-3b and qwen2-5-3b, 2026-12-04) [results](https://github.com/shreyas-tech7/tracefault/blob/main/results/record-summary.json) | Flagged public runs resolved 7.6% (12 of 157) against 30.1% (43 of 143) for unflagged runs. context_overflow fired on 0 of 85 runs that ended by exhausting context. [results](https://github.com/shreyas-tech7/tracefault/blob/main/results/real-eval.json) | No live demo |
| [calibra-eval](https://github.com/shreyas-tech7/calibra-eval) | Has the judge been checked before it measures the agent? | **0.580 agreement with the human pick** on 400 MT-Bench votes with ties kept, best of 4 small open judges (qwen2.5:7b, 2026-12-06) [results](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-7b.json) | Agreement is 0.080 below the paper's GPT-4 pair (0.660) and 0.050 below human-human (0.630). [results](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-7b.json) | No live demo |
<!-- lab:end -->

toolshape numbers come from its upgrade/v2 branch until toolshape pull request 5 merges.

## Findings

<!-- findings:start -->
- **Small open models stress a system but do not settle a ranking.** In [toolshape](https://github.com/shreyas-tech7/toolshape/tree/upgrade/v2/results/record), `llama3.2:3b` and `qwen2.5:3b` passed at most 42% of tasks in shape D and 0% in shape C. In [calibra-eval](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-7b.json), the best of four small open judges, `qwen2.5:7b`, agreed with 400 MT-Bench human votes 0.580 of the time, against 0.660 reported for GPT-4 in the paper.
- **A cheaper design or a later cleanup can cost more than it saves.** In [gatedmind](https://github.com/shreyas-tech7/gatedmind/blob/main/results/llm-qwen2.5-3b-seed2.json), redaction after the answer leaked 1 of 560 answers on seed 2, and against qwen2.5:3b an attacker got 5 of 15 goals past it in an automated red-team run. Pre-filter and post-filter leaked 0 of 560 answers and 0 of 15 red-team goals. In [toolshape](https://github.com/shreyas-tech7/toolshape/tree/upgrade/v2/results/record), shape C used 73.0% fewer input tokens for `llama3.2:3b` but passed 0% of tasks, and it passed 0% to 2% across all three models.
- **No lost jobs and no duplicate effects are two different guarantees.** [agentqueue](https://github.com/shreyas-tech7/agentqueue/blob/main/results/record/main-3/summary.json) applied 0 duplicate side effects and lost 0 of 1,200 jobs across 6 runs and 130 worker kills. huey lost 41 of 1,200 jobs (3.4%) with 0 duplicates, and the naive retry loop sent 4 duplicate side effects with 0 missing. [tracefault](https://github.com/shreyas-tech7/tracefault/blob/main/results/real-eval.json) shows the same split in detection: repeated calls had 100.0% recall but 27.7% precision, and timeout had 80.0% recall with 84.2% precision.
- **Outside checks confirm the core rules and show where the numbers stop.** [gatedmind](https://github.com/shreyas-tech7/gatedmind/blob/main/results/openfga-seed2.json)'s access resolver agreed with OpenFGA v1.23.0 on all 12,120 person and document pairs on both seeds, with 0 disagreements. [agentqueue](https://github.com/shreyas-tech7/agentqueue/blob/main/results/record/main-3/summary.json)'s huey comparison found 41 missing jobs of 1,200 with p = 0.031. [tracefault](https://github.com/shreyas-tech7/tracefault/blob/main/results/real-eval.json)'s flagged public runs resolved 7.6% of the time (12 of 157) against 30.1% (43 of 143) for unflagged runs. [calibra-eval](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-7b.json)'s best judge sat 0.080 below the paper's GPT-4 agreement of 0.660.
- **Real runs break in ways scripted tests do not predict.** [tracefault](https://github.com/shreyas-tech7/tracefault/blob/main/results/real-eval.json) flagged 37.8% of clean public runs (31 of 82), and its context_overflow detector fired on 0 of 85 runs that ended by exhausting context. [toolshape](https://github.com/shreyas-tech7/toolshape/blob/upgrade/v2/README.md) found that 119 of 238 failed shape C episodes ended with an empty reply, a call written as text or giving up.
- **More parts do not always help.** [calibra-eval](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/ensembles.json)'s majority of three model families agreed with humans 0.383 of the time against 0.580 for the best single judge (p < 0.001), and swap-and-average of three families reached 0.600 with no clear difference from its bar. [gatedmind](https://github.com/shreyas-tech7/gatedmind/blob/main/results/redactor-seed2.json)'s overlap redactor plus embeddings scored the same as overlap alone, 0 leaks in 280 questions per model.
<!-- findings:end -->

## How it was built

AI agents wrote most of the code, tests and docs under my direction. The build prompts are saved in each repo: [agentqueue](https://github.com/shreyas-tech7/agentqueue/tree/main/docs/build), [toolshape](https://github.com/shreyas-tech7/toolshape/tree/upgrade/v2/docs/build), [gatedmind](https://github.com/shreyas-tech7/gatedmind/tree/main/docs/build), [tracefault](https://github.com/shreyas-tech7/tracefault/tree/main/docs/build) and [calibra-eval](https://github.com/shreyas-tech7/calibra-eval/tree/main/docs/build). My setup for directing agents is [claude-orchestrator-stack](https://github.com/shreyas-tech7/claude-orchestrator-stack).

## Flagship systems outside the lab

| Project | What it is | Links |
|---|---|---|
| [free-agent-fleet](https://github.com/shreyas-tech7/free-agent-fleet) | A small online business that runs itself on one Linux machine for $0. Seven agents find a customer pain, build a product, market it, talk to customers and check their feedback. It asks before it ships, posts or installs anything, and a kill switch stops it at once. | Repo |
| [claude-orchestrator-stack](https://github.com/shreyas-tech7/claude-orchestrator-stack) | A free-first Claude setup for people who direct agents instead of writing every line. One installer for macOS, Linux, WSL and Windows sets up a token-saving router, standing rules, paste-ready prompts and an automation hub with gates on sends and spends. | Repo |
| [TITAN-Runner](https://github.com/shreyas-tech7/TITAN-Runner) | A GitHub Actions cron pipeline that wakes every 15 minutes, pulls tasks from a queue, routes the work across free LLM providers (Groq, Together AI, Hugging Face, OpenRouter and Gemini) and commits the results back to the repo. | [Live dashboard](https://shreyas-tech7.github.io/TITAN-Runner/) |

## Earlier builds

| Project | What it is | Links |
|---|---|---|
| [Malicious URL Detector](https://github.com/shreyas-tech7/malicious-url-detector) | ML classifier that flags phishing URLs from the string alone. 0.92 precision and 0.91 recall on a domain-grouped holdout. | [Live demo](https://malicious-url-detector-bice.vercel.app) |
| [SENTINEL](https://github.com/shreyas-tech7/sentinel) | Static-analysis audit framework for AI-generated code, with 45 vulnerability classes grounded in OWASP and CWE. Ships as a Claude Code skill. | Repo |
| [PromptVault](https://github.com/shreyas-tech7/promptvault) | Community prompt library with upvotes protected by Postgres row-level security. | [Live demo](https://project-v66l5.vercel.app) |
| [Prept](https://github.com/shreyas-tech7/Prept) | AI interview coach. Speak your answers and get scored feedback from Gemini. | [Live demo](https://prept-red-nine.vercel.app) |
| [Vertex](https://github.com/shreyas-tech7/Vertex) | An ad-free TI-84 Plus CE calculator in the browser, powered by a WebAssembly emulator. | [Live](https://shreyas-tech7.github.io/Vertex/) |
| [Keystone](https://github.com/shreyas-tech7/keystone) | Calm daily workspace for tasks, notes, habits and focus. | Repo |

## Toolbox

- **AI and agents:** Claude Code, MCP, Hermes Agent, OpenRouter, Groq, Gemini, Hugging Face, n8n
- **Languages:** Python, TypeScript, JavaScript, Bash
- **Apps and data:** Next.js, FastAPI, Tailwind CSS, Supabase, PostgreSQL, SQLite, scikit-learn
- **Infra and delivery:** GitHub Actions, Vercel, Cloudflare, Docker, Linux

## Activity

<div align="center">

<img height="165" src="https://github-readme-stats.vercel.app/api?username=shreyas-tech7&show_icons=true&include_all_commits=true&theme=tokyonight&hide_border=true&bg_color=00000000&title_color=58A6FF&icon_color=8B5CF6" alt="GitHub stats" />
<img height="165" src="https://github-readme-stats.vercel.app/api/top-langs/?username=shreyas-tech7&layout=compact&langs_count=8&theme=tokyonight&hide_border=true&bg_color=00000000&title_color=58A6FF" alt="Top languages" />

<br />

<img src="https://streak-stats.demolab.com?user=shreyas-tech7&theme=tokyonight&hide_border=true&background=00000000&ring=8B5CF6&fire=58A6FF&currStreakLabel=58A6FF" alt="Contribution streak" />

</div>

---

## Portfolio checker

`scripts/portfolio_check.py` checks public repos for portfolio readiness with the Python standard library only. No token is needed for public reads.

```bash
python3 scripts/portfolio_check.py --all --queue queue-result.json
```

Options: `--json` prints JSON. `--dry-run` lists the repos without checks. `--timeout 5` sets the HEAD timeout. `--queue <path>` reads a queue file with repo rows and tiers, then writes the checked repo list back with a verdict. A single repo also works: `python3 scripts/portfolio_check.py shreyas-tech7/agentqueue`.

It runs 8 checks: README heading matches the repo name, quick start command block, CI state on the default branch, README links by one HEAD request, LICENSE file and id, AGENTS.md and README.md pair, leftover draft markers in README or docs, and linked image paths. Each repo gets one verdict: `ready`, `needs-work` or `blocked`. `blocked` means the repo or its README cannot be read, or an API call is rate-limited.

Run the offline tests:

```bash
python3 scripts/test_portfolio_check.py
```

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:8B5CF6,50:1F6FEB,100:0D1117&height=120&section=footer" width="100%" alt="Footer banner" />

Thanks for stopping by. If you are building with agents, I would love to compare notes.

</div>
