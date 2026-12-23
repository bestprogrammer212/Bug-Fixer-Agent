import re
from typing import override

from mistralai import agents

READ_ONLY_COMMANDS = (
    "pwd",
    "ls",
    "ls *",
    "git status",
    "git status *",
    "git diff",
    "git diff *",
    "git log",
    "git log *",
    "git show",
    "git show *",
    "git branch --show-current",
    "git rev-parse",
    "git rev-parse *",
    "git ls-files",
    "git ls-files *",
    "gh pr view",
    "gh pr view *",
    "gh issue view",
    "gh issue view *",
)

COMMAND_CHAINING_PATTERNS = (
    "*;*",
    "*&*",
    "*|*",
    "*\\n*",
    "*>*",
    "*<(*",
    "*$*",
    "*`*",
    "*--output*",
)

SENSITIVE_PATH_PATTERNS = (
    '*path": "*.env*',
    '*path": "*credential*',
    '*path": "*secret*',
    '*path": "*token*',
    '*path": "*.pem*',
    '*path": "*.key*',
)

GIT_SETTINGS_PATTERN = '*path": "*[.][gG][iI][tT]*'

SENSITIVE_COMMAND_PATTERNS = (
    "*.env*",
    "*credential*",
    "*secret*",
    "*token*",
    "*.pem*",
    "*.key*",
)

permission_policy = agents.PermissionPolicy(
    default="ask",
    rules=(
        agents.PermissionRule(
            tools=("file_system.read_file",),
            decision="allow",
            sensitive=SENSITIVE_PATH_PATTERNS,
        ),
        agents.PermissionRule(
            tools=("file_system.write_file", "file_system.edit"),
            decision="allow",
            sensitive=(GIT_SETTINGS_PATTERN,) + SENSITIVE_PATH_PATTERNS,
        ),
        agents.PermissionRule(
            tools=("file_system.bash",),
            decision="ask",
            sensitive=COMMAND_CHAINING_PATTERNS + SENSITIVE_COMMAND_PATTERNS,
            allowlist=tuple(
                f'*"command": "{command}"*' for command in READ_ONLY_COMMANDS
            ),
        ),
    ),
)


def validate_shell_command(command: str) -> str | None:
    if not isinstance(command, str) or not command.strip():
        return "Empty shell commands are not allowed."

    normalized = " ".join(command.lower().split())
    simple_denials = (
        ("rm -rf", "Recursive forced deletion is not allowed."),
        ("rm -fr", "Recursive forced deletion is not allowed."),
        ("rm -r -f", "Recursive forced deletion is not allowed."),
        ("rm -f -r", "Recursive forced deletion is not allowed."),
        ("rm --recursive --force", "Recursive forced deletion is not allowed."),
        ("git reset --hard", "Hard resets are not allowed."),
        ("git clean", "Git clean is not allowed."),
        ("git checkout --", "Overwriting working-tree changes is not allowed."),
        ("gh repo delete", "Repository deletion is not allowed."),
        ("gh pr merge", "Merging pull requests is not allowed."),
        ("gh pr ready", "Marking a pull request ready is not allowed; leave it as a draft."),
        ("mkfs", "Filesystem formatting is not allowed."),
        ("dd if=", "Direct disk writes are not allowed."),
    )
    for needle, reason in simple_denials:
        if needle in normalized:
            return reason

    if re.search(r"\bfind\b[^;&|]*\s-delete(?:\s|$)", normalized):
        return "Find-based deletion is not allowed."

    if re.search(r"\bgit\s+branch\b[^;&|]*\s-d(?:\s|$)", normalized):
        return "Branch deletion is not allowed."

    if re.search(r"\bgit\s+(?:checkout|switch)\s+(?:main|master)(?:\s|$)", normalized):
        return "Do not check out the default branch for editing; create a vibe/ branch."

    for match in re.finditer(r"\bgit\s+push\b([^;&|]*)", normalized):
        arguments = match.group(1)
        if re.search(
            r"(?:--force(?:-with-lease)?|--delete|-f)(?:\s|=|$)", arguments
        ):
            return "Force-pushes and remote branch deletion are not allowed."
        if re.search(
            r"(?:^|\s)(?:main|master)(?:\s|$)|:(?:main|master)(?:\s|$)",
            arguments,
        ):
            return "Pushing to the default branch is not allowed."
        if re.search(r":\s*vibe/", arguments):
            return "Remote branch deletion is not allowed."
        if not re.search(r"(?:^|\s|:)vibe/[a-z0-9][a-z0-9._/-]*", arguments):
            return "Only unique vibe/ branches may be pushed."

    for match in re.finditer(r"\bgh\s+pr\s+create\b([^;&|]*)", normalized):
        arguments = match.group(1)
        if "--draft" not in arguments:
            return "Pull requests must be created with --draft."
        if not re.search(r"(?:^|\s|=)vibe/", arguments):
            return "Pull requests must use a vibe/ head branch."

    if re.search(
        r"\bgh\s+api\b[^;&|]*(?:-x\s*delete|--method\s*delete)(?:\s|$)",
        normalized,
    ):
        return "DELETE requests through gh api are not allowed."

    return None


def validate_file_write(path: str) -> str | None:
    if not isinstance(path, str) or not path.strip():
        return "A file path is required."

    normalized = path.strip().lower().replace("\\", "/")
    if ".git" in normalized.split("/") or normalized.endswith("/.gitconfig"):
        return "Direct writes to Git configuration or internals are not allowed."

    return None


class BugfixGuardrail(agents.Hook):
    @override
    async def pre_tool_call(self, ctx, call):
        reason = None
        if call.tool_id == "file_system.bash":
            command = call.arguments.get("command")
            reason = validate_shell_command(command if isinstance(command, str) else "")
        elif call.tool_id in {"file_system.write_file", "file_system.edit"}:
            path = call.arguments.get("path") or call.arguments.get("file_path")
            reason = validate_file_write(path if isinstance(path, str) else "")

        if reason is not None:
            return agents.skip(reason)
        return None
