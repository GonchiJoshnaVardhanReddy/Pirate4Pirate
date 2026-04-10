import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from scripts.chatbot_interface import build_chat_response, run_chat


class TestChatbotInterface(unittest.TestCase):
    def test_build_chat_response_has_plain_language_sections(self):
        text = build_chat_response("Potential SQL injection in /login endpoint")
        self.assertIn("Attack category detected:", text)
        self.assertIn("Explanation:", text)
        self.assertIn("Impact:", text)
        self.assertIn("Solution:", text)
        self.assertIn("Detection Method:", text)

    def test_run_chat_processes_one_input_then_quits(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["SQL injection in login form", "quit"]):
            with redirect_stdout(output):
                run_chat()

        printed = output.getvalue()
        self.assertIn("Attack category detected:", printed)
        self.assertIn("Explanation:", printed)


if __name__ == "__main__":
    unittest.main()
