# Bug-Fixer-Agent

A conversational GitHub bug-fixing agent built with the Mistral Agents SDK and deployed as a hardened, Mistral-managed agent.

## Project layout

- `agent/main.py` defines the agent.
- `agent/pyproject.toml` and `agent/uv.lock` pin the Python dependencies.
- `agent/Dockerfile` starts the managed agent worker.
- `agent/mistral.json` marks the directory as an Agents SDK project.

## Development

```bash
cd agent
uv sync
uv run agents info
```

See `agent/README.md` for local chat and managed-deployment commands. Never commit `.env` files, API keys, tokens, or other credentials.
