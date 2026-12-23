import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from local_github import CREDENTIAL_SETUP_COMMAND, LocalGitHubCredentials


class FakeSandbox:
    def __init__(self, exit_code=0, stderr=""):
        self.exit_code = exit_code
        self.stderr = stderr
        self.calls = []

    async def execute(self, command, cwd=None, timeout_seconds=None, env=None):
        self.calls.append(
            {
                "command": command,
                "cwd": cwd,
                "timeout_seconds": timeout_seconds,
                "env": env,
            }
        )
        return SimpleNamespace(exit_code=self.exit_code, stdout="", stderr=self.stderr)


class FakeContext:
    def __init__(self, sandbox):
        self.sandbox = sandbox


class LocalGitHubCredentialsTests(unittest.TestCase):
    def test_credentials_are_passed_only_through_runtime_environment(self):
        token = "test_token"
        username = "octocat"
        sandbox = FakeSandbox()
        with patch.dict(
            os.environ,
            {"GITHUB_TOKEN": token, "GITHUB_USER": username},
            clear=True,
        ):
            result = asyncio.run(LocalGitHubCredentials().on_create(FakeContext(sandbox)))

        self.assertIsNone(result)
        self.assertEqual(len(sandbox.calls), 1)
        call = sandbox.calls[0]
        self.assertNotIn(token, call["command"])
        self.assertNotIn(username, call["command"])
        self.assertEqual(call["env"]["BUGFIX_GITHUB_TOKEN"], token)
        self.assertEqual(call["env"]["BUGFIX_GITHUB_USER"], username)
        self.assertEqual(call["timeout_seconds"], 60)

    def test_setup_command_sets_permissions_and_verifies_authentication(self):
        self.assertIn("chmod 600 /root/.config/gh/hosts.yml", CREDENTIAL_SETUP_COMMAND)
        self.assertIn("gh auth setup-git", CREDENTIAL_SETUP_COMMAND)
        self.assertIn("gh auth status --hostname github.com", CREDENTIAL_SETUP_COMMAND)

    def test_missing_token_fails_before_sandbox_execution(self):
        sandbox = FakeSandbox()
        with patch.dict(os.environ, {"GITHUB_USER": "octocat"}, clear=True):
            with self.assertRaises(RuntimeError):
                asyncio.run(LocalGitHubCredentials().on_create(FakeContext(sandbox)))
        self.assertEqual(sandbox.calls, [])

    def test_multiline_token_is_rejected(self):
        sandbox = FakeSandbox()
        with patch.dict(
            os.environ,
            {"GITHUB_TOKEN": "bad\ntoken", "GITHUB_USER": "octocat"},
            clear=True,
        ):
            with self.assertRaises(RuntimeError):
                asyncio.run(LocalGitHubCredentials().on_create(FakeContext(sandbox)))
        self.assertEqual(sandbox.calls, [])

    def test_missing_username_fails_before_sandbox_execution(self):
        sandbox = FakeSandbox()
        with patch.dict(os.environ, {"GITHUB_TOKEN": "test_token"}, clear=True):
            with self.assertRaises(RuntimeError):
                asyncio.run(LocalGitHubCredentials().on_create(FakeContext(sandbox)))
        self.assertEqual(sandbox.calls, [])

    def test_invalid_username_is_rejected(self):
        sandbox = FakeSandbox()
        with patch.dict(
            os.environ,
            {"GITHUB_TOKEN": "test_token", "GITHUB_USER": "bad user"},
            clear=True,
        ):
            with self.assertRaises(RuntimeError):
                asyncio.run(LocalGitHubCredentials().on_create(FakeContext(sandbox)))
        self.assertEqual(sandbox.calls, [])

    def test_failure_message_redacts_token(self):
        token = "test_token"
        sandbox = FakeSandbox(exit_code=1, stderr=f"authentication failed for {token}")
        with patch.dict(
            os.environ,
            {"GITHUB_TOKEN": token, "GITHUB_USER": "octocat"},
            clear=True,
        ):
            with self.assertRaises(RuntimeError) as caught:
                asyncio.run(LocalGitHubCredentials().on_create(FakeContext(sandbox)))
        self.assertNotIn(token, str(caught.exception))
        self.assertIn("[REDACTED]", str(caught.exception))

    def test_serialized_hook_does_not_contain_token(self):
        token = "test_token"
        with patch.dict(
            os.environ,
            {"GITHUB_TOKEN": token, "GITHUB_USER": "octocat"},
            clear=True,
        ):
            serialized = str(LocalGitHubCredentials().to_unified_state())
        self.assertNotIn(token, serialized)
        self.assertNotIn("octocat", serialized)


if __name__ == "__main__":
    unittest.main()
