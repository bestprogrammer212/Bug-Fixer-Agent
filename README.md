# Bug-Fixer-Agent

A conversational GitHub bug-fixing agent built with the Mistral Agents SDK. It reproduces bugs, makes focused changes, runs tests, and delivers a `vibe/` branch with a draft pull request through a durable OBO session.

## Project layout

- `agent/main.py` defines the agent and its Mistral sandbox.
- `agent/instructions.md` contains the conversational, engineering, and delivery rules.
- `agent/bugfix_security.py` defines approval rules and best-effort guardrails.
- `agent/tests/` contains standard-library `unittest` coverage.
- `agent/Dockerfile` starts the managed worker and configures session limits and content-tracing redaction.

## Development

```bash
cd agent
uv sync
uv run agents info
uv run python -m unittest discover -s tests -v
```

See `agent/README.md` for local chat and managed-deployment commands.

## Security scope

The selected design intentionally uses a free shell, outbound network access, and `GitHubBinding(repos="all")` with the session user's GitHub identity. The agent can therefore technically reach every repository available to that user. Instructions restrict work to the explicitly named target, read-only commands are allowlisted, other commands ask for approval, and guardrails block common destructive operations. These controls are best-effort and are not a complete security boundary. Use only trusted target repositories.

Never commit `.env` files, API keys, tokens, or other credentials.
