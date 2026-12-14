"""Release & Incident Triage Agent built on OpenMinion 0.1.x SDK."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from openminion import Agent, ProviderError, __version__, tool

INSTRUCTIONS = """You are a Release & Incident Triage Assistant.
1. Call inspect_incident_context on the input summary to normalize severity, category, and affected components.
2. Call build_triage_checklist to produce an actionable verification and rollback/mitigation checklist.
3. Keep the final response concise, structured, and safe (never request or print secrets or credentials).
"""


@tool(min_scope="READ_ONLY", idempotent=True)
def inspect_incident_context(summary: str, environment: str = "staging") -> str:
    """Inspect and normalize an incident or release note without mutating state."""
    cleaned = " ".join(summary.split())
    lowered = cleaned.lower()
    kind = "release" if any(k in lowered for k in ("release", "deploy", "rollout", "v0.", "v1.")) else "incident"
    severity = "high" if any(k in lowered for k in ("outage", "down", "500", "crash", "corrupt", "failed")) else "medium"
    payload = {
        "kind": kind,
        "severity": severity,
        "environment": environment.strip() or "staging",
        "summary": cleaned,
    }
    return json.dumps(payload, indent=2)


@tool(min_scope="READ_ONLY", idempotent=True)

def build_triage_checklist(kind: str, severity: str, environment: str) -> str:
    """Build a structured verification and next-steps checklist."""
    steps = [
        f"Confirm current runtime/service health and recent logs in [{environment}]",
        "Verify recent config/dependency diffs and reproduce with a minimal bounded input",
        "Run targeted checks/tests before promoting or closing the item",
    ]
    if kind == "incident" and severity == "high":
        steps.insert(1, "Isolate blast radius and evaluate safe rollback or traffic/feature guard")
    return "\n".join(f"- {step}" for step in steps)


def _load_input(args: list[str]) -> str:
    if not args:
        return "Release v0.2.0-rc1: elevated p95 latency on worker queue after config update; verify health and rollout."
    candidate = Path(args[0])
    if candidate.exists() and candidate.is_file():
        return candidate.read_text(encoding="utf-8").strip()
    return " ".join(args).strip()


def main() -> int:
    prompt = _load_input(sys.argv[1:])
    session_id = "cortensor-h5-triage-demo"

    print(f"[openminion {__version__}] release & incident triage agent")
    print(f"  session: {session_id}")
    print(f"  input:   {prompt}")

    try:
        with Agent(
            instructions=INSTRUCTIONS,
            tools=[inspect_incident_context, build_triage_checklist],
            session_id=session_id,
        ) as agent:
            result = agent.run(f"Triage this item:\n{prompt}")
            print("\n--- TRIAGE OUTPUT ---")
            print(result.text)
            print(f"\n[completed session_id={result.session_id}]")
            return 0
    except ProviderError as exc:
        print(f"[provider error] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

