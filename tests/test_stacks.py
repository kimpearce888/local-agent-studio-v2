import unittest

from studio.sandbox import refuse_unlisted
from studio.stacks import STACKS, not_checked_items, stack_for


class TestRunbooks(unittest.TestCase):
    """SAF-1: allowed commands only, written as templates with limited args."""

    def test_every_stack_has_checks(self):
        from studio.runner import COUNTING

        for stack_id, stack in STACKS.items():
            self.assertTrue(stack.checks, stack_id)
            # The counter must be a registered counting adapter, so the
            # trusted runner can read the stack's own output shape.
            self.assertIn(stack.check_counter, COUNTING, stack_id)

    def test_runbook_templates_have_no_shell(self):
        for stack in STACKS.values():
            for group in (stack.setup, stack.format, stack.build, stack.checks, stack.run):
                for command in group:
                    self.assertNotIn("&&", command)
                    self.assertNotIn("|", command)
                    self.assertNotIn("$(", command)

    def test_allowed_executables_cover_every_command(self):
        for stack in STACKS.values():
            allowed = stack.allowed_executables()
            for group in (stack.setup, stack.format, stack.build, stack.checks, stack.run):
                for command in group:
                    self.assertIn(command[0], allowed)

    def test_unknown_stack_refused(self):
        with self.assertRaises(KeyError):
            stack_for("brainfuck-meta")

    def test_not_checked_items_by_kind(self):
        self.assertIn("How it looks in each browser and on a phone", not_checked_items("Website or web app"))
        self.assertIn("How it feels to play", not_checked_items("2D game"))

    def test_command_refusal_integration(self):
        stack = stack_for("python-tool")
        self.assertIsNone(refuse_unlisted(["pytest", "-q"], stack.allowed_executables()))
        self.assertIsNotNone(refuse_unlisted(["curl", "http://example.com"], stack.allowed_executables()))


if __name__ == "__main__":
    unittest.main()
