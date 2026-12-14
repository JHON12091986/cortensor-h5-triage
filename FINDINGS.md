# OpenMinion 0.1.26 — Building Blocks Tested & Findings

## Environment
- OS: Windows (PowerShell)
- Project path: `D:\PROYECTOS\cortensor-h5-triage`
- SDK: `openminion 0.1.26`

## Building Blocks Tested & Observations
1. **CLI & Config Initialization (`openminion config init`, `openminion setup --list-providers`)**
   - `openminion config init` created `.openminion\agents.json` and `.openminion\state\openminion.db` cleanly.
   - `openminion setup --list-providers` exposes built-in providers (`cortensor-portal`, `cortensor-router`, `gemini`, `openai`, `openrouter`, `ollama`, etc.) along with required env vars and endpoint/model hints.
2. **Python SDK `Agent` Runtime (`Agent(...)`, `agent.run(...)`)**
   - Running `Agent(...)` before `agents.json` existed raised `ConfigManagerError` (`config file not found: ...\.openminion\agents.json`).
   - Running `triage_agent.py` right after `openminion config init` completed without raising, returning an echoed prompt until a real model provider with tool support is configured.
3. **Tools (`@tool(min_scope="READ_ONLY", idempotent=True)` and `@tool`)**
   - Registered `inspect_incident_context` and `build_triage_checklist`; will verify tool invocation trace and outputs once a model provider is active.

## What We Learned / Actionable Feedback
- Provide clearer guidance or safe default initialization when `Agent` is invoked in a fresh directory without an existing `agents.json`.
- Document clearly when a fresh `config init` defaults to echo/non-tool behavior so builders immediately know how to switch to a tool-capable provider (or `cortensor-portal` / `cortensor-router`).

4. **Provider Setup & Connection Check (`openminion setup --provider gemini --check-provider`)**
   - `openminion setup --provider gemini` mapped the connection under `provider: "openai"` with `base_url: "https://generativelanguage.googleapis.com/v1beta/openai/"` and `api_key_env: "GEMINI_API_KEY"`.
   - `--check-provider` and `agent.run(...)` failed with `HTTP 400` (`PROVIDER_ERROR: ... openai request failed with HTTP 400: HTTP 400`) when using `gemini-3.6-flash`, while still writing the configuration file.
   - `openminion doctor` also flagged warnings (`identity.bundle` missing profile, `security.untrusted_content.boundary_posture`, `security.validate.summary`).

6. **Provider Model Selection & Task Condition Guardrail (`gemini-3.6-flash` vs `gemini-2.5-flash`)**
   - Switching `--model` from `gemini-2.5-flash` (`HTTP 404`) to `gemini-3.6-flash` passed `--check-provider` in `5.2s` (`Connection verified.`).
   - After connection verification, `python .\triage_agent.py` completed the session (`cortensor-h5-triage-demo`) with `I could not safely update the task conditions. Please restate the current task and its required conditions.` instead of running the triage tools.

7. **Session Turn Accumulation & Task Condition Guardrail**
   - `openminion sessions list` showed `cortensor-h5-triage-demo` at 19 turns while `python .\triage_agent.py` kept returning `I could not safely update the task conditions. Please restate the current task and its required conditions.`.
   - Use `openminion status run-events` / `context-trace` and test a fresh `session_id` with explicit prints inside `@tool` functions to separate session-state guardrails from tool execution.

8. **Tool Policy Confirmation on Bare `@tool` (`UNKNOWN_REVERSIBILITY`)**
   - In `openminion 0.1.26`, `inspect_incident_context` with `@tool(min_scope="READ_ONLY", idempotent=True)` passed without prompt, whereas `build_triage_checklist` with bare `@tool` triggered `Policy confirmation required` (`Risk: write`, `Side effects: local`, `Reversibility: unknown`, `Reason: UNKNOWN_REVERSIBILITY`) in `agent.run(...)`.
   - Declaring `min_scope="READ_ONLY", idempotent=True` on pure read/formatting tools avoids interactive approval blocks in non-interactive runs.

9. **Rate Limiting / Quota Exhaustion (`HTTP 429` / `RATE_LIMITED`)**
   - After repeated runs against `gemini-3.6-flash`, `triage_agent.py` surfaced `RATE_LIMITED: ... openai rate limited: HTTP 429`, indicating per-minute/daily quota or rate limits on the active key/project.

10. **Gateway Turn Timeout (`TurnTimeoutError` after `90.00s`)**
    - After `HTTP 429` cleared on `gemini-3.6-flash` (`session: cortensor-h5-triage-v3`), `agent.run(...)` blocked inside `execute_gateway_turn_impl` (`await_with_cancel`) until hitting `TurnTimeoutError: Turn execution timed out after 90.00 seconds.` without invoking the registered `@tool` functions.

11. **Task Conditions Guardrail Blocking Tool Dispatch (`cortensor-h5-triage-v4`)**
- Even on a fresh `session_id` (`cortensor-h5-triage-v4`) with `min_scope="READ_ONLY", idempotent=True` on both `@tool` functions, `openminion 0.1.26` returned `I could not safely update the task conditions. Please restate the current task and its required conditions.` without calling `inspect_incident_context` or `build_triage_checklist`.

12. **Failed Turn Without Model Telemetry (`cortensor-h5-triage-v5`)**
    - Running the explicit task/conditions prompt on `cortensor-h5-triage-v5` produced `run_id=9ffdbff048d64ad88ba2677f7d6519c4` (`state=failed`, `step=turn.failed`, `events=3`, ~90s duration) with `openminion status telemetry` reporting `empty` (`No model invocations recorded yet.`).
