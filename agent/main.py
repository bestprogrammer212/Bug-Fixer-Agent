from pathlib import Path

from mistralai import agents

from bugfix_security import BugfixGuardrail, permission_policy

PROJECT_DIR = Path(__file__).resolve().parent

sandbox = agents.MistralSandbox(
    access="full",
    network=agents.Network.all(),
    header_bindings=(agents.GitHubBinding(repos="all"),),
    hooks=(
        agents.pattern.sandbox_hook.GitIdentity(
            name="Vibe Agent",
            email="vibe@mistral.ai",
        ),
    ),
    supports_background_processes=False,
    idle_timeout_seconds=14400,
    default_exec_timeout_seconds=600,
)

guardrails = [BugfixGuardrail()]

agent = agents.Agent(
    model="mistral-large-4",
    name="bug-fixer-agent",
    instructions=(PROJECT_DIR / "instructions.md").read_text(encoding="utf-8"),
    keyed_instructions={
        "repository": (
            "Target repository: the GitHub repository named by the user in this session; "
            "recover it from the conversation history."
        ),
        "delivery": (
            "Deliver fixes on a unique vibe/ branch with a draft pull request; "
            "never push directly to the default branch."
        ),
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
