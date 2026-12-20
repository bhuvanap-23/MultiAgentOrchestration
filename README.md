# Five-agent content pipeline

Python 3.11+ · LangGraph · local JSON reports. Tested on Python 3.12. Use a terminal in the extracted content_pipeline folder.

## Overview

A multi-agent AI system built using Python and LangGraph that transforms a single idea into a LinkedIn post and a technical blog. Five specialized agents collaborate to research, generate, review, and refine content through parallel execution, shared state management, dynamic routing, and iterative feedback loops. The system also includes a FastAPI backend and an execution dashboard for tracking agent activity, latency, token usage, and content quality.

## Architecture
<img width="2408" height="2382" alt="mermaid-diagram" src="https://github.com/user-attachments/assets/a869c0d6-c15c-4c49-8cc8-7ba1d8194693" />

## 1. Run a simulation first

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
python main.py --benchmark
```

On Windows use py instead of python3 and activate with .venv\Scripts\Activate.ps1 in PowerShell. Run commands from the project root. The default is offline. The simulation uses fixed software-testing examples regardless of your topic. It exercises real graph routing with fake model and search responses. No API calls are billed. The old demo.py illustrates only the initial state.

Read examples/offline_report.json or your runs/<run_id>/report.json. In pipeline.result.linkedin.history[0], see the rejected first draft. The editor requests one search, then sends instructions to the LinkedIn writer. The second review approves version 2. The blog finishes at version 1. Filter pipeline.metrics.events by branch to trace each path. Parallel completion order can vary. Each record also appears in graph state, so count it only once.

## 2. Use real providers

Copy the template once with `cp .env.example .env`. Set OPENAI_API_KEY and TAVILY_API_KEY locally. Never commit or share .env. Use an OpenAI model compatible with Responses structured outputs. Live runs send queries to Tavily and send brief, excerpts and drafts to OpenAI. Use non-sensitive inputs. Calls can incur charges. Keys are unnecessary for simulations.

```bash
python main.py --live --idea "How AI agents automate software testing"
python main.py --live --benchmark --idea "How AI agents automate software testing"
```

The first command generates only. The second runs a new pipeline plus two single-call baselines and up to six judge calls. You may also set --audience and --tone. The brief specifies maximums of 200 and 1200 whitespace-separated words. Only approved pipeline outputs are exported as Markdown. Unapproved drafts remain in the report. Inspect validation_feedback if no usable evidence is found. A failed provider call stops its workflow and records the exception class and available metrics. Check credentials, model access, account limits and network before retrying.

Enter your actual USD rates per million input, cached input and output tokens and USD per basic search in .env for estimated cost. Unknown rates or unavailable usage produce null totals. Estimates exclude any provider fees beyond these configured rates. No SDK retries are enabled.

## 3. Follow the code

1. main.py creates an experiment ID, run ID, brief and separate content dictionaries through state.py. config.py loads provider settings. provider.py handles model responses and snippets. metrics.py times each external call, including failures.
2. graph.py starts agents/research_agent.py, which searches and maps findings to retrieved source indices. An invalid idea or absent evidence ends processing. Search snippets may be incomplete. A model assessment is not proof of truth.
3. routing.py starts two instances of build_branch. Each receives the common brief, evidence and its own content. The platform-specific functions in agents/linkedin_writer.py and agents/blog_writer.py generate drafts. Only writers change text.
4. agents/reviewer_agent.py checks evidence, quality and length. state.reviewed checks the review version, approval, factual support and score of at least 85. Failed reviews go to agents/editor_agent.py.
5. The editor requests research, gives revision instructions or stops. Additional evidence stays local and returns to the editor. The same writer receives its previous draft, issues and plan. writer_update archives the previous version and clears its review. After three revisions or an exhausted additional search request, unresolved content ends unapproved. No human review or automatic publishing.
6. The parent collects both results. The metrics list reducer appends events returned by the branches. Each experiment uses its own meter. Reports are persisted as local files after execution, without a database or resume service.

## 4. Compare runs

benchmarks/baseline.py generates both outputs in one call, first from the brief alone, then with the pipeline's initial evidence. The evidence baseline reuses existing research at no extra retrieval cost. Its recorded timing and cost cover generation only. The pipeline includes retrieval and any follow-up research. The plain single prompt is the end-to-end reference. Comparisons run in fixed order, so caching and load can affect results.

benchmarks/evaluator.py randomizes anonymous drafts and scores each separately against the same platform evidence. The judge uses the same model in separate calls. It can share model biases. Weights are accuracy 25%, relevance 20%, clarity 15%, engagement 15%, originality 10%, completeness 10% and platform fit 5%. Word counts are reported separately. See evaluation.result for scores. The judge never sends feedback to writers. Evaluator costs are separate.

benchmarks/comparison.py reports live pipeline/baseline ratios and score changes in points. End-to-end time measures wall time for the invoked workflow, excluding graph construction and report saving. Never sum parallel durations. Invalid inputs skip baselines. Incomplete branches receive no pipeline judge score.

Edit ideas.txt with one idea per line. Try a small offline batch before adding --live, which bills all repeats.

```bash
python batch.py ideas.txt --repeat 2
```

Batch summaries under runs/batch-*.json include all status counts. Medians, nearest-rank P95, mean usage and paired quality changes use only fully successful comparisons. Review failed and incomplete counts to check selection bias. Small batches do not establish reliable performance differences.

## 5. Local dashboard and API

```bash
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 for the latest 30 runs or /docs to try POST /generate. Refresh after each run. Example body:

```json
{"idea":"How AI agents automate software testing","benchmark":true,"live":false}
```

The web API defaults to simulation. Live requests require both ALLOW_LIVE_API=1 on the server and live=true in the request. This unauthenticated viewer exposes local reports. Keep it on localhost. Use the CLI for live runs by default.
