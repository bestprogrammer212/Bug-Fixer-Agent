import asyncio
import unittest
from types import SimpleNamespace

from bugfix_security import BugfixGuardrail, validate_file_write, validate_shell_command


class ShellCommandValidationTests(unittest.TestCase):
    def test_empty_command_is_denied(self):
        self.assertIsNotNone(validate_shell_command("   "))

    def test_read_only_status_is_allowed(self):
        self.assertIsNone(validate_shell_command("git status --short"))

    def test_test_command_is_allowed_by_guardrail(self):
        self.assertIsNone(validate_shell_command("python -m unittest discover -s tests"))

    def test_recursive_force_delete_is_denied(self):
        self.assertIn("deletion", validate_shell_command("rm -rf /tmp/example"))

    def test_alternate_recursive_delete_flags_are_denied(self):
        self.assertIsNotNone(validate_shell_command("rm -r -f /tmp/example"))

    def test_find_delete_is_denied(self):
        self.assertIsNotNone(validate_shell_command("find . -type f -delete"))

    def test_hard_reset_is_denied(self):
        self.assertIsNotNone(validate_shell_command("git reset --hard HEAD"))

    def test_git_clean_is_denied(self):
        self.assertIsNotNone(validate_shell_command("git clean -fd"))

    def test_checkout_overwrite_is_denied(self):
        self.assertIsNotNone(validate_shell_command("git checkout -- ."))

    def test_force_push_is_denied(self):
        self.assertIsNotNone(
            validate_shell_command("git push --force origin vibe/fix-123")
        )

    def test_force_with_lease_is_denied(self):
        self.assertIsNotNone(
            validate_shell_command(
                "git push --force-with-lease origin vibe/fix-123"
            )
        )

    def test_push_to_main_is_denied(self):
        self.assertIn("default branch", validate_shell_command("git push origin main"))

    def test_push_to_master_is_denied(self):
        self.assertIsNotNone(validate_shell_command("git push origin master"))

    def test_push_to_non_vibe_branch_is_denied(self):
        self.assertIn("vibe/", validate_shell_command("git push origin feature/fix"))

    def test_push_to_vibe_branch_is_allowed_by_guardrail(self):
        self.assertIsNone(
            validate_shell_command("git push -u origin vibe/fix-123")
        )

    def test_vibe_source_to_main_refspec_is_denied(self):
        self.assertIsNotNone(
            validate_shell_command("git push origin vibe/fix-123:main")
        )

    def test_remote_branch_delete_is_denied(self):
        self.assertIsNotNone(
            validate_shell_command("git push origin --delete vibe/fix-123")
        )

    def test_checkout_main_is_denied(self):
        self.assertIsNotNone(validate_shell_command("git checkout main"))

    def test_switch_master_is_denied(self):
        self.assertIsNotNone(validate_shell_command("git switch master"))

    def test_create_vibe_branch_is_allowed(self):
        self.assertIsNone(validate_shell_command("git switch -c vibe/fix-123"))

    def test_branch_delete_is_denied(self):
        self.assertIsNotNone(validate_shell_command("git branch -D vibe/old-fix"))

    def test_pr_create_requires_draft(self):
        self.assertIn(
            "--draft",
            validate_shell_command(
                "gh pr create --head vibe/fix-123 --title Fix --body-file body.md"
            ),
        )

    def test_pr_create_requires_vibe_head(self):
        self.assertIn(
            "vibe/",
            validate_shell_command(
                "gh pr create --draft --head feature/fix --title Fix --body-file body.md"
            ),
        )

    def test_draft_pr_with_vibe_head_is_allowed_by_guardrail(self):
        self.assertIsNone(
            validate_shell_command(
                "gh pr create --draft --head vibe/fix-123 --title Fix --body-file body.md"
            )
        )

    def test_pr_ready_is_denied(self):
        self.assertIsNotNone(validate_shell_command("gh pr ready 123"))

    def test_pr_merge_is_denied(self):
        self.assertIsNotNone(validate_shell_command("gh pr merge 123"))

    def test_repository_delete_is_denied(self):
        self.assertIsNotNone(
            validate_shell_command("gh repo delete owner/repository --yes")
        )

    def test_api_delete_is_denied(self):
        self.assertIsNotNone(
            validate_shell_command("gh api -X DELETE repos/owner/repository")
        )

    def test_destructive_command_after_separator_is_denied(self):
        self.assertIsNotNone(
            validate_shell_command("git status && git reset --hard HEAD")
        )

    def test_case_insensitive_force_push_is_denied(self):
        self.assertIsNotNone(
            validate_shell_command("GIT PUSH --FORCE origin vibe/fix-123")
        )


class FileWriteValidationTests(unittest.TestCase):
    def test_git_internals_are_denied(self):
        self.assertIsNotNone(validate_file_write(".git/config"))

    def test_global_git_config_is_denied(self):
        self.assertIsNotNone(validate_file_write("~/.gitconfig"))

    def test_normal_source_file_is_allowed(self):
        self.assertIsNone(validate_file_write("src/example.py"))

    def test_gitignore_is_not_treated_as_git_internals(self):
        self.assertIsNone(validate_file_write(".gitignore"))


class GuardrailTests(unittest.TestCase):
    def call(self, tool_id, arguments):
        return SimpleNamespace(
            tool_id=tool_id,
            tool_name=tool_id.rsplit(".", 1)[-1],
            arguments=arguments,
        )

    def test_hook_skips_destructive_bash_call(self):
        result = asyncio.run(
            BugfixGuardrail().pre_tool_call(
                None,
                self.call("file_system.bash", {"command": "git reset --hard"}),
            )
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.kind, "skip")

    def test_hook_allows_normal_bash_call(self):
        result = asyncio.run(
            BugfixGuardrail().pre_tool_call(
                None,
                self.call("file_system.bash", {"command": "git status"}),
            )
        )
        self.assertIsNone(result)

    def test_hook_skips_git_config_write(self):
        result = asyncio.run(
            BugfixGuardrail().pre_tool_call(
                None,
                self.call("file_system.write_file", {"path": ".git/config"}),
            )
        )
        self.assertIsNotNone(result)


if __name__ == "__main__":
    unittest.main()
