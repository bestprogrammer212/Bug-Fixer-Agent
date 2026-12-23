import unittest
from pathlib import Path

import main as agent_module
from bugfix_security import permission_policy

PROJECT_DIR = Path(__file__).resolve().parents[1]


class AgentConfigurationTests(unittest.TestCase):
    def test_agent_name(self):
        self.assertEqual(agent_module.agent.name, "bug-fixer-agent")

    def test_agent_model(self):
        self.assertEqual(agent_module.agent.model, "mistral-large-4")

    def test_sandbox_has_full_access(self):
        self.assertEqual(agent_module.sandbox.access, "full")

    def test_sandbox_allows_network_for_github_binding(self):
        self.assertEqual(agent_module.sandbox.egress_policy.mode, "allow_all")

    def test_github_binding_uses_all_repositories_obo(self):
        binding = agent_module.sandbox.header_bindings[0]
        self.assertEqual(binding.kind, "github")
        self.assertEqual(binding.repos, "all")

    def test_git_identity_is_configured(self):
        hook_names = [type(hook).__name__ for hook in agent_module.sandbox.hooks]
        self.assertIn("GitIdentity", hook_names)

    def test_background_processes_are_disabled(self):
        self.assertFalse(agent_module.sandbox.supports_background_processes)
        self.assertFalse(agent_module.agent.builtins.background_processes)

    def test_subagents_and_programmatic_calling_are_disabled(self):
        self.assertFalse(agent_module.agent.builtins.subagents)
        self.assertFalse(agent_module.agent.builtins.programmatic_tool_calling)
        self.assertFalse(agent_module.agent.builtins.skills)

    def test_permission_policy_asks_by_default(self):
        self.assertEqual(permission_policy.default, "ask")
        self.assertIs(agent_module.agent.permission_policy, permission_policy)

    def test_bash_rule_has_read_only_allowlist(self):
        rule = next(
            rule
            for rule in permission_policy.rules
            if "file_system.bash" in rule.tools
        )
        self.assertEqual(rule.decision, "ask")
        self.assertTrue(rule.allowlist)
        self.assertFalse(any("cat " in pattern for pattern in rule.allowlist))

    def test_guardrail_is_installed(self):
        self.assertEqual(
            [type(guard).__name__ for guard in agent_module.guardrails],
            ["BugfixGuardrail"],
        )

    def test_keyed_instructions_preserve_repository_and_delivery_context(self):
        instructions = agent_module.agent.keyed_instructions
        self.assertIn("repository", instructions)
        self.assertIn("delivery", instructions)
        self.assertIn("vibe/", instructions["delivery"])

    def test_instructions_require_reproduction_and_draft_pr(self):
        instructions = agent_module.agent.instructions
        self.assertIn("Reproduce the concrete failure first", instructions)
        self.assertIn("Open a draft pull request", instructions)
        self.assertIn("Never force-push", instructions)

    def test_dockerfile_disables_content_tracing_and_sets_session_limits(self):
        dockerfile = (PROJECT_DIR / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("AGENTS_SDK_STUDIO_TRACING_INCLUDE_CONTENT=0", dockerfile)
        self.assertIn("AGENTS_SDK_IDLE_TIMEOUT_SECONDS=604800", dockerfile)
        self.assertIn("AGENTS_SDK_LIFETIME_LIMIT_SECONDS=604800", dockerfile)
        self.assertIn("AGENTS_SDK_EXECUTION_TIMEOUT_SECONDS=605400", dockerfile)


if __name__ == "__main__":
    unittest.main()
