<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0D1117,50:1F6FEB,100:8B5CF6&height=220&section=header&text=Shreyas&fontColor=ffffff&fontSize=78&animation=fadeIn&fontAlignY=36&desc=Designing%20and%20Orchestrating%20AI%20Automation%20Systems&descSize=19&descAlignY=58" width="100%" alt="Shreyas: Designing and Orchestrating AI Automation Systems" />

<a href="https://github.com/shreyas-tech7">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=500&size=20&pause=1200&color=58A6FF&center=true&vCenter=true&width=640&lines=Multi-agent+systems+that+run+on+their+own;Workflows+with+no+human+in+the+loop;Evals+that+prove+the+agent+did+the+job;Free-tier+first.+Measured+every+time." alt="Typing headline" />
</a>

<br />

<img src="https://komarev.com/ghpvc/?username=shreyas-tech7&label=Profile%20views&color=1F6FEB&style=flat-square" alt="Profile views" />
<a href="https://github.com/shreyas-tech7?tab=repositories"><img src="https://img.shields.io/badge/Public_repos-30%2B-8B5CF6?style=flat-square&logo=github" alt="Public repos" /></a>
<img src="https://img.shields.io/badge/Built_with-Claude_Code-D97757?style=flat-square&logo=anthropic&logoColor=white" alt="Built with Claude Code" />

</div>

---

## About me

I design AI automation systems that do real work from start to finish with no one babysitting them. I think in agents, queues, contracts and checks. Then I direct Claude Code and other agents to build it.

I own the parts that decide whether a system works: the architecture, the handoffs between agents, the guardrails, and the evals that prove the result is right. Every project runs on free tiers first and reports its own limits honestly.

```yaml
focus:      multi-agent orchestration, durable agent runs, AI evals, business automation
how:        I plan the system, agents build it, tests and evals decide if it ships
principles: [free-tier first, no silent failures, gates before sends and spends, numbers from files]
```

---

## 🆕 What's new (November 2026)

<p>
<a href="https://github.com/shreyas-tech7/free-agent-fleet"><img src="https://img.shields.io/badge/NEW-free--agent--fleet-8B5CF6?style=for-the-badge&labelColor=0D1117" alt="free-agent-fleet" /></a>
<a href="https://github.com/shreyas-tech7/claude-orchestrator-stack"><img src="https://img.shields.io/badge/NEW-claude--orchestrator--stack-8B5CF6?style=for-the-badge&labelColor=0D1117" alt="claude-orchestrator-stack" /></a>
<a href="https://github.com/shreyas-tech7/agentqueue"><img src="https://img.shields.io/badge/NEW-agentqueue-8B5CF6?style=for-the-badge&labelColor=0D1117" alt="agentqueue" /></a>
<a href="#agent-systems-lab"><img src="https://img.shields.io/badge/NEW-19_agent_systems_repos-1F6FEB?style=for-the-badge&labelColor=0D1117" alt="Agent systems lab" /></a>
</p>

- **Launched a self-running agent business.** [free-agent-fleet](https://github.com/shreyas-tech7/free-agent-fleet) puts seven agents on one Linux box for $0, with approval gates and a kill switch.
- **Open-sourced my whole build setup.** [claude-orchestrator-stack](https://github.com/shreyas-tech7/claude-orchestrator-stack) is the router, rules and prompts I use to direct Claude Code.
- **Shipped 19 agent systems repos in one push.** Each one tests a single production question: handoffs, judges, memory, routing, cost, and access control. See the [lab](#agent-systems-lab) below.

---

## How I build

```mermaid
flowchart LR
    A[Plan<br/>Claude chat] --> B[Build<br/>Claude Code]
    B --> C[Act<br/>Claude desktop app<br/>browser and accounts]
    C --> D{Verify<br/>tests, evals, CI}
    D -- pass --> E[Ship]
    D -- fail --> B
    E -. handoff prompt .-> A
```

Each step ends with a handoff prompt for the next one, so the loop keeps going until the job is done. The full setup is open source in [claude-orchestrator-stack](https://github.com/shreyas-tech7/claude-orchestrator-stack).

---

## Flagship systems

<table>
<tr>
<td width="50%" valign="top">

### 🤖 [free-agent-fleet](https://github.com/shreyas-tech7/free-agent-fleet) `NEW`

A small online business that runs itself on one Linux machine for $0. Seven agents find a real customer pain, build a product, market it, talk to customers and learn from feedback. It asks before it ships, posts or installs anything, and a kill switch stops it at once.

`Hermes Agent` `Python` `Cloudflare` `Free model tiers`

</td>
<td width="50%" valign="top">

### 🧭 [claude-orchestrator-stack](https://github.com/shreyas-tech7/claude-orchestrator-stack) `NEW`

A free-first Claude setup for people who direct agents instead of writing every line. One installer for macOS, Linux, WSL and Windows sets up a token-saving router, standing rules, paste-ready prompts and an automation hub with gates on sends and spends.

`Claude Code` `MCP` `Bash` `PowerShell`

</td>
</tr>
<tr>
<td width="50%" valign="top">

### ⏱️ [TITAN-Runner](https://github.com/shreyas-tech7/TITAN-Runner) · [live dashboard](https://shreyas-tech7.github.io/TITAN-Runner/)

A GitHub Actions cron pipeline that wakes every 15 minutes, pulls tasks from a queue, routes the work across free LLM providers (Groq, Together AI, Hugging Face, OpenRouter and Gemini) and commits the results back to the repo.

`GitHub Actions` `JavaScript` `GitHub Pages` `LLM routing`

</td>
<td width="50%" valign="top">

### 🔁 [agentqueue](https://github.com/shreyas-tech7/agentqueue) `NEW`

Runs LLM jobs that survive crashes, stay inside free-tier rate limits and never apply a side effect twice. All state lives in one SQLite file and it needs only the Python standard library.

`Python` `SQLite` `Durable execution`

</td>
</tr>
</table>

---

## Agent systems lab

`NEW` · Released November 2026 · Small, focused repos that each answer one hard question about running agents in production. Each one ships with CI, a benchmark and a Limits section that says which numbers come from real runs and which come from offline fixtures.

| Area | Repo | What it does |
|---|---|---|
| **Orchestration** | [splitbench](https://github.com/shreyas-tech7/splitbench) | One agent or a team of agents? Compares both under the same token and tool budget. |
| | [handoffpact](https://github.com/shreyas-tech7/handoffpact) | Contract checks on agent-to-agent messages that stop a bad handoff before the next agent acts. |
| | [gatedcrew](https://github.com/shreyas-tech7/shiftlog) | Runs a coding agent in short, logged sessions with written budgets and approvals. |
| | [toolcut](https://github.com/shreyas-tech7/toolshape) | Holds one API fixed and measures what each MCP tool design costs an agent. |
| **Evals and observability** | [calibra-eval](https://github.com/shreyas-tech7/calibra-eval) | Grades the LLM judge itself before you trust its scores. |
| | [tracefault](https://github.com/shreyas-tech7/tracefault) | Finds failed agent runs in traces, groups them by cause and can gate a CI job. |
| | [deskbench](https://github.com/shreyas-tech7/deskbench) | Tests support agents on the written rules of three small businesses. |
| | [recallbench](https://github.com/shreyas-tech7/recallbench) | Scores how agent memory keeps, updates and forgets facts across sessions. |
| | [skilltrial](https://github.com/shreyas-tech7/skilltest) | Checks whether an Agent Skill description triggers when it should. |
| | [agents-md-census](https://github.com/shreyas-tech7/agents-md-census) | Measures what 1,065 repos put in their AGENTS.md and CLAUDE.md files and whether it stays true. |
| **Cost and routing** | [cascadelab](https://github.com/shreyas-tech7/cascadelab) | Measures when a cheap model is enough and when to escalate. |
| | [distillroute](https://github.com/shreyas-tech7/distillroute) | Trains a tiny classifier that handles easy tickets and sends the rest to the LLM. |
| | [cpu-rag-lab](https://github.com/shreyas-tech7/cpu-rag-lab) | Picks chunk size and retriever for local search on a plain CPU, with real measurements. |
| **Business automation** | [askledger](https://github.com/shreyas-tech7/askledger) | Plain-English questions over a business database, with SQL checked before it runs. |
| | [csvmend](https://github.com/shreyas-tech7/csvmend) | Cleans messy spreadsheet exports. The model plans and readable code applies the fix. |
| | [permitcheck](https://github.com/shreyas-tech7/permitcheck) | Checks permit applications against a city code with citations. The model reads and code decides. |
| | [driftpatch](https://github.com/shreyas-tech7/driftpatch) | Patches a hand-written API client when the vendor's OpenAPI spec changes. |
| | [gatedmind](https://github.com/shreyas-tech7/gatedmind) | A company assistant that never shows a person a document they may not read. |
| **Learning** | [agentbook](https://github.com/shreyas-tech7/agentbook) | Twelve agent patterns as short, tested Python files with no framework in the way. |

---

## Open source

I run an AI agent that finds, fixes and ships bugs in open-source projects that welcome AI contributions.

| Repo | Change | Status |
|---|---|---|
| [hippke/wotan #102](https://github.com/hippke/wotan/pull/102) | Fix an `IndexError` in ridge, lasso and elasticnet on short segments | Merged by the maintainer on 2026-12-26 |

- Merged pull requests: 1
- Merge rate: 1 of 1 finished pull requests merged, and 0 closed without a merge
- Repos with a merged pull request: 1
- The agent started this work on 2026-12-25

One more pull request is open and waits for a maintainer review. An open pull request is not a contribution, so this list shows merged work only.

---

## Earlier builds

| Project | What it is | Links |
|---|---|---|
| [Malicious URL Detector](https://github.com/shreyas-tech7/malicious-url-detector) | ML classifier that flags phishing URLs from the string alone. 0.92 precision and 0.91 recall on a domain-grouped holdout. | [Live demo](https://malicious-url-detector-bice.vercel.app) |
| [SENTINEL](https://github.com/shreyas-tech7/sentinel) | Static-analysis audit framework for AI-generated code, with 45 vulnerability classes grounded in OWASP and CWE. Ships as a Claude Code skill. | Repo |
| [PromptVault](https://github.com/shreyas-tech7/promptvault) | Community prompt library with upvotes protected by Postgres row-level security. | [Live demo](https://project-v66l5.vercel.app) |
| [Prept](https://github.com/shreyas-tech7/Prept) | AI interview coach. Speak your answers and get scored feedback from Gemini. | [Live demo](https://prept-red-nine.vercel.app) |
| [Vertex](https://github.com/shreyas-tech7/Vertex) | An ad-free TI-84 Plus CE calculator in the browser, powered by a WebAssembly emulator. | [Live](https://shreyas-tech7.github.io/Vertex/) |
| [Keystone](https://github.com/shreyas-tech7/keystone) | Calm daily workspace for tasks, notes, habits and focus. | Repo |

---

## Toolbox

**AI and agents**

![Claude Code](https://img.shields.io/badge/Claude_Code-0D1117?style=for-the-badge&logo=anthropic&logoColor=D97757)
![MCP](https://img.shields.io/badge/MCP-0D1117?style=for-the-badge&logo=modelcontextprotocol&logoColor=white)
![Hermes Agent](https://img.shields.io/badge/Hermes_Agent-0D1117?style=for-the-badge&logoColor=white)
![OpenRouter](https://img.shields.io/badge/OpenRouter-0D1117?style=for-the-badge&logo=openrouter&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-0D1117?style=for-the-badge&logo=groq&logoColor=F55036)
![Gemini](https://img.shields.io/badge/Gemini-0D1117?style=for-the-badge&logo=googlegemini&logoColor=8E75B2)
![Hugging Face](https://img.shields.io/badge/Hugging_Face-0D1117?style=for-the-badge&logo=huggingface&logoColor=FFD21E)
![n8n](https://img.shields.io/badge/n8n-0D1117?style=for-the-badge&logo=n8n&logoColor=EA4B71)

**Languages**

![Python](https://img.shields.io/badge/Python-0D1117?style=for-the-badge&logo=python&logoColor=3776AB)
![TypeScript](https://img.shields.io/badge/TypeScript-0D1117?style=for-the-badge&logo=typescript&logoColor=3178C6)
![JavaScript](https://img.shields.io/badge/JavaScript-0D1117?style=for-the-badge&logo=javascript&logoColor=F7DF1E)
![Bash](https://img.shields.io/badge/Bash-0D1117?style=for-the-badge&logo=gnubash&logoColor=4EAA25)

**Apps and data**

![Next.js](https://img.shields.io/badge/Next.js-0D1117?style=for-the-badge&logo=nextdotjs&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0D1117?style=for-the-badge&logo=fastapi&logoColor=009688)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-0D1117?style=for-the-badge&logo=tailwindcss&logoColor=06B6D4)
![Supabase](https://img.shields.io/badge/Supabase-0D1117?style=for-the-badge&logo=supabase&logoColor=3FCF8E)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-0D1117?style=for-the-badge&logo=postgresql&logoColor=4169E1)
![SQLite](https://img.shields.io/badge/SQLite-0D1117?style=for-the-badge&logo=sqlite&logoColor=4479A1)
![scikit-learn](https://img.shields.io/badge/scikit--learn-0D1117?style=for-the-badge&logo=scikitlearn&logoColor=F7931E)

**Infra and delivery**

![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-0D1117?style=for-the-badge&logo=githubactions&logoColor=2088FF)
![Vercel](https://img.shields.io/badge/Vercel-0D1117?style=for-the-badge&logo=vercel&logoColor=white)
![Cloudflare](https://img.shields.io/badge/Cloudflare-0D1117?style=for-the-badge&logo=cloudflare&logoColor=F38020)
![Docker](https://img.shields.io/badge/Docker-0D1117?style=for-the-badge&logo=docker&logoColor=2496ED)
![Linux](https://img.shields.io/badge/Linux-0D1117?style=for-the-badge&logo=linux&logoColor=FCC624)

---

## Activity

<div align="center">

<img height="165" src="https://github-readme-stats.vercel.app/api?username=shreyas-tech7&show_icons=true&include_all_commits=true&theme=tokyonight&hide_border=true&bg_color=00000000&title_color=58A6FF&icon_color=8B5CF6" alt="GitHub stats" />
<img height="165" src="https://github-readme-stats.vercel.app/api/top-langs/?username=shreyas-tech7&layout=compact&langs_count=8&theme=tokyonight&hide_border=true&bg_color=00000000&title_color=58A6FF" alt="Top languages" />

<br />

<img src="https://streak-stats.demolab.com?user=shreyas-tech7&theme=tokyonight&hide_border=true&background=00000000&ring=8B5CF6&fire=58A6FF&currStreakLabel=58A6FF" alt="Contribution streak" />

<br />

<img width="100%" src="https://github-readme-activity-graph.vercel.app/graph?username=shreyas-tech7&theme=tokyo-night&hide_border=true&bg_color=00000000&color=58A6FF&line=8B5CF6&point=FFFFFF&area=true&area_color=8B5CF6" alt="Contribution graph" />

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
