# Bug-Fixer-Agent

Conversational GitHub bug-fixing agent built with the [Mistral Agents SDK](https://docs.mistral.ai/studio/agents/overview). The agent definition is in `main.py`.

## Local development

Set `MISTRAL_API_KEY` in `.env` using a key from [Studio API keys](https://console.mistral.ai/api-keys). `.env` is git-ignored; never commit it.

```bash
uv sync
uv run --env-file .env agents info
uv run --env-file .env agents chat
```

## Managed deployment

A managed deployment requires a pushed commit, pay-as-you-go or Enterprise, a workspace role with Workflows access, and the `cloud_user` role for the Mistral sandbox. The GitHub connector must be connected in Mistral Studio.

```bash
uv run --env-file .env agents deploy --name bug-fixer-agent --hardened
```
