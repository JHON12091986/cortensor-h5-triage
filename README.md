# Cortensor H5 — Release & Incident Triage Agent

Read-only DevOps and release-readiness triage agent built on **OpenMinion 0.1.26** (Python 3.13) for **Cortensor Hackathon #5**.

## Workflow
- Agent initialized with openminion.Agent and READ_ONLY safety instructions.
- inspect_incident_context classifies release vs incident, severity, and environment.
- build_triage_checklist generates verification, log, diff, and rollback steps.

## Setup & Run
- Clone repo, create .venv, install openminion, configure gemini-3.6-flash via openminion setup, and run python triage_agent.py.

## Building Blocks Tested
- No-tool smoke run: worked (cortensor-h5-smoke-gemini).
- @tool reversibility metadata (min_scope=READ_ONLY, idempotent=True): fixed UNKNOWN_REVERSIBILITY.
- Provider checks: Gemini succeeded on valid quota; OpenRouter and Groq failed auth/request checks.
- Diagnostics CLI (openminion status): surfaced runs, run-events, and telemetry (run_id=9ffdbff048d64ad88ba2677f7d6519c4, turn.failed at 90s).
- Multi-tool dispatch: blocked by task-conditions guardrail or timed out at 90.00s before tool execution.

## What We Learned
- Expose explicit guardrail reasons in run-events/context-trace.
- Add configurable turn timeout and record failed gateway attempts in telemetry.
- Highlight min_scope=READ_ONLY, idempotent=True in @tool docs.

See FINDINGS.md for all 12 documented findings.
