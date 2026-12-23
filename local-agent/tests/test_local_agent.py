import os
import tomllib
import unittest
from pathlib import Path

from mistralai import agents

import main as local_agent
from bugfix_security import permission_policy

PROJECT_DIR = Path(__file__).resolve().parents[1]


class LocalAgentConfigurationTests(unittest.TestCase):
    def test_local_agent_name(self):
        self.assertEqual(local_agent.agent.name, "bug-fixer-agent-local")

    def test_local_docker_sandbox_is_used(self):
        self.assertIsInstance(local_agent.sandbox, agents.LocalDockerSandbox)

    def test_custom_sandbox_image_is_selected(self):
        self.assertEqual(local_agent.sandbox.image, "bugfix-agent-sandbox:local")

    def test_sandbox_has_full_access_and_network(self):
        self.assertEqual(local_agent.sandbox.access, "full")
        self.assertEqual(local_agent.sandbox.network.mode, "all")

    def test_no_cloud_header_bindings_are_present(self):
        self.assertEqual(local_agent.sandbox.header_bindings, ())
        self.assertEqual(local_agent.sandbox.supported_header_bindings, ())

    def test_git_identity_and_local_credential_hooks_are_installed(self):
        hook_names = [type(hook).__name__ for hook in local_agent.sandbox.hooks]
        self.assertEqual(hook_names, ["GitIdentity", "LocalGitHubCredentials"])

    def test_background_processes_are_disabled(self):
        self.assertFalse(local_agent.sandbox.supports_background_processes)
        self.assertFalse(local_agent.agent.builtins.background_processes)

    def test_shared_guardrail_and_permission_policy_are_used(self):
        self.assertEqual(
            [type(guard).__name__ for guard in local_agent.guardrails],
            ["BugfixGuardrail"],
        )
        self.assertIs(local_agent.agent.permission_policy, permission_policy)
        self.assertEqual(permission_policy.default, "ask")

    def test_instructions_are_terminal_only(self):
        instructions = local_agent.agent.instructions
        self.assertIn("agents chat", instructions)
        self.assertIn("Do not use `agents serve`", instructions)
        self.assertIn("Do not use `agents deploy`", instructions)
        self.assertIn("Exiting the chat ends the local session", instructions)

    def test_keyed_instructions_include_local_runtime(self):
        runtime = local_agent.agent.keyed_instructions["runtime"]
        self.assertIn("Local Docker terminal chat only", runtime)
        self.assertIn("do not use agents serve", runtime)

    def test_content_tracing_is_disabled_by_default(self):
        self.assertEqual(os.environ.get("AGENTS_SDK_STUDIO_TRACING_INCLUDE_CONTENT"), "0")

    def test_env_example_has_placeholders_not_credentials(self):
        content = (PROJECT_DIR / ".env.example").read_text(encoding="utf-8")
        self.assertIn("MISTRAL_API_KEY=", content)
        self.assertIn("GITHUB_TOKEN=", content)
        self.assertIn("GITHUB_USER=", content)
        self.assertNotIn("github_pat_", content)

    def test_dockerfile_pins_github_cli_and_checksums(self):
        content = (PROJECT_DIR / "sandbox" / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("ARG GH_VERSION=2.108.0", content)
        self.assertIn("ARG GH_AMD64_SHA256=", content)
        self.assertIn("ARG GH_ARM64_SHA256=", content)
        self.assertIn("sha256sum -c -", content)

    def test_docker_python_dependency_is_declared(self):
        with (PROJECT_DIR / "pyproject.toml").open("rb") as file:
            project = tomllib.load(file)
        dependencies = project["project"]["dependencies"]
        self.assertTrue(any(item.startswith("docker") for item in dependencies))


if __name__ == "__main__":
    unittest.main()
