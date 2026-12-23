# Bug-Fixer-Agent

Conversational GitHub bug-fixing agent built with the [Mistral Agents SDK](https://docs.mistral.ai/studio/agents/overview). The agent definition is in `main.py`, its behavior in `instructions.md`, and its approval rules and guardrails in `bugfix_security.py`.

## Local verification

The unit tests use only the Python standard library and do not need a Mistral API key or a cloud sandbox.

```bash
uv sync
uv run agents info
uv run python -m unittest discover -s tests -v
```

## Local chat

Set `MISTRAL_API_KEY` in `.env` using a key from [Studio API keys](https://console.mistral.ai/api-keys). `.env` is git-ignored; never commit it. Local chat creates a `MistralSandbox` and therefore requires the `cloud_user` role and may incur usage costs.

```bash
uv run --env-file .env agents chat
```

## Managed deployment

A managed deployment requires a pushed commit, pay-as-you-go or Enterprise, a workspace role with Workflows access, and the `cloud_user` role. The GitHub connector must be connected in Mistral Studio, and the connected GitHub account needs access to the target repositories.

```bash
uv run --env-file .env agents deploy --name bug-fixer-agent --hardened
```

The command prints a Vibe Code Web link after a successful deployment. Open that link, name the target repository and bug, and use the same conversation for follow-up questions. Sessions are configured for up to seven days; the sandbox can sleep after four hours idle.

## Security scope

This agent intentionally has a free shell, outbound network access, and OBO access to all repositories available to the session user. Approvals and guardrails reduce risk but do not eliminate prompt-injection, data-exfiltration, or unintended-repository-access risks. Use trusted repositories only.
