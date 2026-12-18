import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from src.cli import main


class TestCLI(unittest.TestCase):
    def test_demo_table_output_starts_and_prints_settlement(self):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(["demo", "--format", "table", "--ad-spend", "50.00"])
        text = output.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("Settlement:", text)
        self.assertIn("net_payout:", text)

    def test_demo_json_output_has_net_payout(self):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(["demo", "--format", "json", "--ad-spend", "50.00"])
        text = output.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn('"net_payout": "440.00"', text)

    def test_demo_csv_output_has_settlement_sections(self):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(["demo", "--format", "csv", "--ad-spend", "50.00"])
        text = output.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("settlement_summary", text)
        self.assertIn("net_payout", text)

    def test_demo_rejects_invalid_decimal_input(self):
        error_output = io.StringIO()
        with redirect_stderr(error_output):
            exit_code = main(["demo", "--ad-spend", "not-a-number"])
        self.assertEqual(exit_code, 2)
        self.assertIn("ERR_INVALID_NUMBER", error_output.getvalue())


if __name__ == "__main__":
    unittest.main()
