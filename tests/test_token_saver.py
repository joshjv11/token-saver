"""Tests for the hook script. Standard library only: python3 -m unittest discover -s tests"""
import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "token_saver.py")


class HookTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.config = os.path.join(self.home.name, "token-saver.json")

    def run_hook(self, mode, data=None, extra=()):
        return subprocess.run([sys.executable, SCRIPT, mode, *extra], input=json.dumps(data or {}),
                              capture_output=True, text=True, env=self.env(), timeout=20)

    def env(self, **more):
        env = dict(os.environ, HOME=self.home.name, TOKEN_SAVER_CONFIG=self.config, **more)
        if "TOKEN_SAVER_UNATTENDED" not in more:
            env.pop("TOKEN_SAVER_UNATTENDED", None)
        return env

    def text(self, mode, data=None):
        out = self.run_hook(mode, data).stdout
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""

    def prompt(self, words, session="s1"):
        return self.text("prompt", {"prompt": words, "session_id": session})

    def stop(self, reply, session="s1", model="claude-sonnet-5-6"):
        return self.run_hook("stop", {"last_assistant_message": reply, "session_id": session, "model": model}).stdout

    def saved(self):
        with open(self.config) as f:
            return json.load(f)["length"]

    def test_set_saves_and_refuses_unknown(self):
        self.assertEqual(self.run_hook("set", extra=["short"]).returncode, 0)
        self.assertEqual(self.saved(), "short")
        self.assertNotEqual(self.run_hook("set", extra=["tiny"]).returncode, 0)
        self.assertEqual(self.saved(), "short")

    def test_new_user_is_asked_once_and_needs_no_command(self):
        first = self.text("session", {"session_id": "s1", "model": "claude-sonnet-5-6"})
        self.assertIn("no reply length is saved", first)
        self.assertIn("run no command", first)
        self.assertIn("ask the user once", first)
        self.assertIn("Saved", self.prompt("medium"))
        self.assertEqual(self.saved(), "medium")
        self.assertIn("at most 600", self.text("session", {"session_id": "s2"}))

    def test_bare_word_does_not_change_a_saved_length(self):
        self.run_hook("set", extra=["short"])
        self.prompt("long")
        self.assertEqual(self.saved(), "short")
        self.prompt("length long")
        self.assertEqual(self.saved(), "long")
        self.prompt("medium replies")
        self.assertEqual(self.saved(), "medium")

    def test_more_is_one_size_up_for_one_answer_in_one_session(self):
        self.run_hook("set", extra=["short"])
        self.assertIn("up to 600", self.prompt("more"))
        self.assertEqual(self.stop("x" * 500), "")
        self.assertIn("limit was 300", self.stop("x" * 500))

    def test_code_blocks_and_link_targets_are_not_counted(self):
        self.run_hook("set", extra=["short"])
        reply = "Done.\n```\n" + "x" * 5000 + "\n```\n[file](" + "y" * 900 + ")"
        self.assertEqual(self.stop(reply), "")

    def test_ten_percent_grace(self):
        self.run_hook("set", extra=["short"])
        self.assertEqual(self.stop("x" * 330), "")
        self.assertIn("331 characters", self.stop("x" * 331))

    def test_two_long_replies_firm_up_the_next_prompt_and_a_short_one_resets(self):
        self.run_hook("set", extra=["short"])
        self.stop("x" * 900)
        self.assertNotIn("ran over", self.prompt("next"))
        self.stop("x" * 900)
        self.assertIn("last 2 replies", self.prompt("next"))
        self.assertNotIn("ran over", self.prompt("next", session="other"))
        self.stop("ok")
        self.assertNotIn("ran over", self.prompt("next"))

    def test_streak_and_more_belong_to_one_session(self):
        self.run_hook("set", extra=["short"])
        self.stop("x" * 900, session="a")
        self.stop("x" * 900, session="b")
        self.stop("x" * 900, session="a")
        self.assertIn("last 2 replies", self.prompt("next", session="a"))
        self.assertNotIn("ran over", self.prompt("next", session="b"))
        self.prompt("more", session="a")
        self.assertIn("limit was 300", self.stop("x" * 500, session="b"))

    def test_a_repeated_stop_is_not_counted_and_tokens_reports(self):
        self.run_hook("set", extra=["short"])
        self.stop("x" * 900)
        again = {"last_assistant_message": "x" * 900, "session_id": "s1", "stop_hook_active": True}
        self.assertEqual(self.run_hook("stop", again).stdout, "")
        self.assertIn("1 replies counted, 1 over", self.prompt("tokens"))

    def test_only_the_last_20_sessions_are_kept(self):
        self.run_hook("set", extra=["short"])
        for number in range(23):
            self.stop("ok", session=f"n{number}")
        for suffix, key in (("-last.json", "sessions"), ("-stats.json", "streaks")):
            with open(self.config.replace(".json", suffix)) as f:
                self.assertEqual(len(json.load(f)[key]), 20)

    def test_haiku_is_only_told_to_go_up(self):
        self.run_hook("set", extra=["short"])
        self.stop("ok", model="claude-haiku-5-5")
        said = self.prompt("rename this")
        self.assertIn("better on Opus", said)
        self.assertNotIn("cheaper fit", said)
        self.assertNotIn("could do this", said)

    def test_opus_and_fable_are_never_told_to_switch_to_what_they_are_or_below(self):
        self.run_hook("set", extra=["short"])
        self.stop("ok", model="claude-opus-5-6")
        self.assertNotIn("better on Opus", self.prompt("fix it"))
        self.assertIn("better at high effort", self.prompt("fix it"))
        self.stop("ok", session="f", model="claude-fable-5-2")
        self.assertNotIn("this is better", self.prompt("fix it", session="f"))
        self.stop("ok", session="n", model="claude-sonnet-5-6")
        self.assertIn("could do this", self.prompt("rename this", session="n"))

    def test_no_switch_advice_when_nobody_is_reading(self):
        self.run_hook("set", extra=["short"])
        self.assertNotIn("Side note", self.prompt("<task-notification>done</task-notification>"))
        self.assertIn("Side note", self.prompt("rename this"))
        quiet = subprocess.run([sys.executable, SCRIPT, "prompt"], input='{"prompt": "rename this"}',
                               capture_output=True, text=True, env=self.env(TOKEN_SAVER_UNATTENDED="1"))
        self.assertNotIn("Side note", quiet.stdout)

    def test_a_broken_settings_file_or_input_never_fails_the_session(self):
        for junk in ("{not json", "[1]", '{"length": 7}'):
            with open(self.config, "w") as f:
                f.write(junk)
            result = self.run_hook("prompt", {"prompt": "hi"})
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        bad = subprocess.run([sys.executable, SCRIPT, "stop"], input="not json", capture_output=True,
                             text=True, env=self.env())
        self.assertEqual((bad.returncode, bad.stdout), (0, ""))

    def stored(self):
        for folder, _, names in os.walk(self.home.name):
            for name in names:
                with open(os.path.join(folder, name), errors="replace") as f:
                    yield f.read()

    def test_message_text_is_not_stored(self):
        self.run_hook("set", extra=["short"])
        self.stop("zebra " * 90)
        self.prompt("zebra")
        self.assertFalse([text for text in self.stored() if "zebra" in text])
        self.prompt("another zebra sentence")
        self.assertFalse([text for text in self.stored() if "zebra" in text])

    def test_the_script_imports_nothing_that_can_reach_the_network(self):
        with open(SCRIPT) as f:
            tree = ast.parse(f.read())
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                found.add(node.module)
        self.assertEqual(found, {"json", "os", "re", "sys"})


if __name__ == "__main__":
    unittest.main()
