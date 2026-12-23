# Bug-Fixer-Agent Local — experimental

Fully local Docker execution for the conversational bug-fixing agent, intended only for `agents chat` in a terminal. This project does not provide a Vibe link and must not be used with `agents serve` or `agents deploy`.

The agent process and model calls still use the Mistral API. Docker executes repository code and tests locally. Follow-up questions work only in the same interactive terminal session; exiting ends the session and removes its container.

## Security boundary

This variant is experimental. It uses a local fine-grained GitHub PAT instead of the cloud OBO binding. `LocalGitHubCredentials` reads `GITHUB_TOKEN` and `GITHUB_USER` from the local environment only when a session container is created. The token is not stored in source code, the Docker image, or the serialized agent configuration.

The hook writes `/root/.config/gh/hosts.yml` inside the ephemeral container with mode `600` and configures Git through `gh auth setup-git`. The model runs as root in that container, so a malicious repository or prompt could still attempt to read the credential. Use a fine-grained PAT restricted to the minimum repositories and permissions, use trusted repositories only, and keep the local `.env` file private.

The local container has outbound network access and no CPU or memory limit. Approval rules and guardrails are best-effort controls, not a complete security boundary.

## Windows installation with WSL2

WSL2 is recommended because the sandbox image and its shell tools are Linux-based.

### 1. Install WSL2 and Ubuntu

Open an administrator PowerShell and run:

```powershell
wsl --install
```

Restart Windows if requested, then open Ubuntu from the Start menu and complete the Linux user setup.

### 2. Install and configure Docker Desktop

Install Docker Desktop for Windows. In Docker Desktop settings:

1. Enable **Use the WSL 2 based engine** under **General**.
2. Under **Resources → WSL Integration**, enable integration for your Ubuntu distribution.
3. Start Docker Desktop and leave it running.

In the Ubuntu terminal, verify Docker:

```bash
docker run --rm hello-world
```

### 3. Install Linux prerequisites and uv

In Ubuntu:

```bash
sudo apt update
sudo apt install -y git curl
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"
```

### 4. Clone this repository

```bash
git clone https://github.com/bestprogrammer212/Bug-Fixer-Agent.git
cd Bug-Fixer-Agent
```

The repository is private. When Git asks for credentials, enter your GitHub username and a fine-grained PAT as the password. Do not embed the token in the clone URL or shell history.

### 5. Build the local sandbox image

```bash
cd local-agent
docker build -t bugfix-agent-sandbox:local ./sandbox
```

The image contains Python 3.12, Git, and a checksum-pinned GitHub CLI. The build requires internet access.

### 6. Create credentials

Create a Mistral API key in [Studio API keys](https://console.mistral.ai/api-keys).

Create a fine-grained GitHub PAT with access only to this repository and the target repositories you intend to fix. For bug-fixing delivery, grant only the required repository permissions, normally:

- **Contents:** read and write, for cloning, branching, committing, and pushing.
- **Pull requests:** read and write, for inspecting and opening draft pull requests.
- **Metadata:** read, which GitHub normally includes automatically.

Use a short expiration time. Do not send the Mistral key or GitHub PAT to another person or paste them into chat.

### 7. Configure the local environment

From `local-agent`:

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

Fill in:

```dotenv
MISTRAL_API_KEY=your_mistral_api_key
GITHUB_TOKEN=your_fine_grained_github_pat
GITHUB_USER=your_github_username
AGENTS_SDK_STUDIO_TRACING_INCLUDE_CONTENT=0
```

Save the file and do not commit it. `.env` is git-ignored.

### 8. Verify the project

```bash
uv sync --frozen
uv run --frozen python -m unittest discover -s tests -v
uv run --frozen agents info
```

The unit tests use a fake sandbox and do not start Docker. `agents info` checks the agent configuration.

### 9. Start the local terminal chat

```bash
uv run --env-file .env agents chat
```

On the first message, name the target GitHub repository and describe the bug. The first sandbox use builds a session container from `bugfix-agent-sandbox:local` and configures the PAT through the runtime hook.

Ask follow-up questions in the same terminal session. Use `/exit` or `/quit` to stop; normal exit removes the session container. If the process is killed with SIGKILL, containers can remain. Inspect them with:

```bash
docker ps --filter name=vibe-harness-local-
```

## Verification boundary

The authoring environment has no running Docker daemon. Unit tests, dependency locking, and `agents info` can be verified there, but the image build and an end-to-end terminal chat must be verified on your Windows/WSL2 machine with Docker Desktop running.

Do not run `agents serve` or `agents deploy` for this project. The durable worker's sandbox-hook path is designed for `MistralSandbox`, not this experimental local credential hook.

## Troubleshooting

- **Cannot connect to the Docker daemon:** start Docker Desktop and check WSL integration for Ubuntu.
- **Image not found:** rerun `docker build -t bugfix-agent-sandbox:local ./sandbox` from `local-agent`.
- **Credential setup failed:** check `GITHUB_USER`, the PAT expiration, repository access, and the Contents/Pull requests permissions. Error messages are redacted; do not paste the PAT when requesting help.
- **Private clone fails:** confirm that the PAT used for Git also has read access to `bestprogrammer212/Bug-Fixer-Agent`.
- **Model or API errors:** check `MISTRAL_API_KEY` and your Mistral plan usage. Local Docker does not make model calls local or free.
