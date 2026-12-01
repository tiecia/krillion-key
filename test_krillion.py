import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.client import IncompleteRead
from unittest.mock import patch

import krillion


class CliTests(unittest.TestCase):
    def test_today_uses_api_date_and_prints_rarest_in_prompt_order(self):
        today = {
            "date": "2026-12-01",
            "dayNumber": 139,
            "prompts": [{"id": "p2", "text": "Second ID first"},
                        {"id": "p1", "text": "First ID second"}],
        }
        popularity = {
            "date": "2026-12-01",
            "asOf": "2026-12-01T06:04:20.447Z",
            "prompts": {"p1": {"Plié": 10, "Épaulé": 1},
                        "p2": {"Thanks": 100, "Takk": 2}},
        }
        out = io.StringIO()
        with patch.object(krillion, "fetch_json", side_effect=[today, popularity]) as fetch:
            with redirect_stdout(out):
                self.assertEqual(krillion.main([]), 0)
        self.assertEqual([call.args[0] for call in fetch.call_args_list], [
            "https://krillion.io/api/today",
            "https://krillion.io/api/answer-popularity?date=2026-12-01",
        ])
        text = out.getvalue()
        self.assertIn("2026-12-01", text)
        self.assertIn("2026-12-01T06:04:20.447Z", text)
        self.assertIn("Takk (2 picks)", text)
        self.assertIn("Épaulé (1 pick)", text)
        self.assertLess(text.index("Second ID first"), text.index("First ID second"))
        self.assertNotIn("Thanks", text)
        self.assertNotIn("Plié", text)

    def test_top_lists_multiple_answers_with_stable_tie_breaking(self):
        today = {"date": "2026-12-01", "prompts": [{"id": "p1", "text": "Question"}]}
        popularity = {"date": today["date"], "prompts": {"p1": {"Zebra": 1, "apple": 1, "Bear": 2}}}
        out = io.StringIO()
        with patch.object(krillion, "fetch_json", side_effect=[today, popularity]):
            with redirect_stdout(out):
                self.assertEqual(krillion.main(["--top", "2"]), 0)
        self.assertLess(out.getvalue().index("apple (1 pick)"), out.getvalue().index("Zebra (1 pick)"))
        self.assertNotIn("Bear", out.getvalue())

    def test_top_rejects_zero_before_network_call(self):
        stderr = io.StringIO()
        with patch.object(krillion, "fetch_json") as fetch, redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as error:
                krillion.main(["--top", "0"])
        self.assertEqual(error.exception.code, 2)
        self.assertIn("--top must be at least 1", stderr.getvalue())
        fetch.assert_not_called()

    def test_remote_display_fields_cannot_add_output_lines(self):
        today = {"date": "2026-12-01", "prompts": [{"id": "p1", "text": "Prompt\ncontinued"}]}
        popularity = {"date": today["date"], "asOf": "today\rlater",
                      "prompts": {"p1": {"Answer\ncontinued\x1b": 1}}}
        out = io.StringIO()
        with patch.object(krillion, "fetch_json", side_effect=[today, popularity]), redirect_stdout(out):
            self.assertEqual(krillion.main([]), 0)
        self.assertEqual(out.getvalue().splitlines()[1:], [
            "Counts as of today later", "", "1. Prompt continued", "   Answer continued  (1 pick)",
        ])

    def test_invalid_counts_do_not_print_remote_control_characters(self):
        prompt_id = "p1\x1b\n"
        today = {"date": "2026-12-01", "prompts": [{"id": prompt_id, "text": "Prompt"}]}
        popularity = {"date": today["date"], "prompts": {prompt_id: {"Answer": -1}}}
        err = io.StringIO()
        with patch.object(krillion, "fetch_json", side_effect=[today, popularity]), redirect_stderr(err):
            self.assertEqual(krillion.main([]), 1)
        self.assertNotIn("\x1b", err.getvalue())
        self.assertEqual(len(err.getvalue().splitlines()), 1)

    def test_truncated_http_body_gives_a_cli_error(self):
        err = io.StringIO()
        with patch.object(krillion, "urlopen") as open_url, redirect_stderr(err):
            open_url.return_value.__enter__.return_value.read.side_effect = IncompleteRead(b"{", 2)
            self.assertEqual(krillion.main([]), 1)
        self.assertIn("IncompleteRead", err.getvalue())


if __name__ == "__main__":
    unittest.main()
