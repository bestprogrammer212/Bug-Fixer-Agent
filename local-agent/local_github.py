import os
import re
from typing import override

from mistralai import agents

CREDENTIAL_SETUP_COMMAND = (
    "set -eu\n"
    "install -d -m 700 /root/.config/gh\n"
    "umask 077\n"
    "printf 'github.com:\\n    oauth_token: %s\\n    user: %s\\n    git_protocol: https\\n' "
    '"$BUGFIX_GITHUB_TOKEN" "$BUGFIX_GITHUB_USER" > /root/.config/gh/hosts.yml\n'
    "chmod 600 /root/.config/gh/hosts.yml\n"
    "gh auth setup-git\n"
    "gh auth status --hostname github.com >/dev/null\n"
)


class LocalGitHubCredentials(agents.SandboxHook):
    token_env_var: str = "GITHUB_TOKEN"
    user_env_var: str = "GITHUB_USER"

    @override
    async def on_create(self, ctx) -> None:
        token = os.environ.get(self.token_env_var, "")
        username = os.environ.get(self.user_env_var, "")
        if re.fullmatch(r"[A-Za-z0-9_]+", token) is None:
            raise RuntimeError(
                f"{self.token_env_var} is missing or has an unsupported format; "
                "use a GitHub PAT containing only letters, digits, and underscores."
            )
        if re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username) is None:
            raise RuntimeError(f"{self.user_env_var} is missing or is not a valid GitHub username.")

        result = await ctx.sandbox.execute(
            CREDENTIAL_SETUP_COMMAND,
            timeout_seconds=60,
            env={
                "BUGFIX_GITHUB_TOKEN": token,
                "BUGFIX_GITHUB_USER": username,
            },
        )
        if result.exit_code != 0:
            details = (result.stderr or result.stdout or "no error output").strip()
            details = details.replace(token, "[REDACTED]").replace(username, "[REDACTED]")
            raise RuntimeError(
                f"GitHub credential setup failed with exit code {result.exit_code}: {details}"
            )
