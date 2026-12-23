import os
import sys
from pathlib import Path

os.environ.setdefault("AGENTS_SDK_STUDIO_TRACING_INCLUDE_CONTENT", "0")

from mistralai import agents

PROJECT_DIR = Path(__file__).resolve().parent
SHARED_DIR = PROJECT_DIR.parent / "agent"
if str(SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_DIR))

from bugfix_security import BugfixGuardrail, permission_policy
from local_github import LocalGitHubCredentials

sandbox = agents.LocalDockerSandbox(
    image="bugfix-agent-sandbox:local",
    access="full",
    network=agents.Network.all(),
    hooks=(
        agents.pattern.sandbox_hook.GitIdentity(
            name="Vibe Agent",
            email="vibe@mistral.ai",
        ),
        LocalGitHubCredentials(),
    ),
    supports_background_processes=False,
    default_exec_timeout_seconds=600,
)

guardrails = [BugfixGuardrail()]

agent = agents.Agent(
    model="mistral-large-4",
    name="bug-fixer-agent-local",
    instructions=(PROJECT_DIR / "instructions.md").read_text(encoding="utf-8"),
    keyed_instructions={
        "repository": (
            "Target repository: the GitHub repository named by the user in this terminal session; "
            "recover it from the conversation history."
        ),
        "delivery": (
            "Deliver fixes on a unique vibe/ branch with a draft pull request; "
            "never push directly to the default branch."
        ),
        "runtime": "Local Docker terminal chat only; do not use agents serve, agents deploy, or Vibe.",
    },
    environment=sandbox,
    permission_policy=permission_policy,
    guardrails=guardrails,
    builtins=agents.Builtins(
        skills=False,
        subagents=False,
        programmatic_tool_calling=False,
        background_processes=False,
    ),
    max_iterations=60,
    temperature=0.1,
)
