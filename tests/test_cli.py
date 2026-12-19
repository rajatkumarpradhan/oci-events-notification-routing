"""Tests for the events routing CLI."""

import contextlib
import io
import json
import os
import unittest

from eventroute.cli import EXIT_FINDINGS, EXIT_OK, EXIT_USAGE, main

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..", "samples")
GOOD = os.path.join(SAMPLES, "routing.json")
BROKEN = os.path.join(SAMPLES, "routing-broken.json")


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def test_a_clean_specification_exits_zero(self):
        code, output, _ = run([GOOD])
        self.assertEqual(code, EXIT_OK)
        self.assertIn("findings            0", output)

    def test_a_broken_specification_exits_one(self):
        code, output, _ = run([BROKEN])
        self.assertEqual(code, EXIT_FINDINGS)
        self.assertIn("WILDCARD_EVENT_TYPE", output)

    def test_json_output_lists_actions_and_findings(self):
        code, output, _ = run([BROKEN, "--format", "json"])
        self.assertEqual(code, EXIT_FINDINGS)
        payload = json.loads(output)
        self.assertEqual(payload["rule"], "everything-everywhere")
        self.assertEqual(payload["actions"], ["ONS", "ONS", "EMAIL"])
        self.assertEqual(payload["severity"]["critical"], 1)
        self.assertTrue(payload["blocking"])

    def test_a_missing_specification_exits_with_usage(self):
        code, output, err = run(["/nonexistent/routing.json"])
        self.assertEqual(code, EXIT_USAGE)
        self.assertEqual(output, "")
        self.assertIn("specification not found", err)


if __name__ == "__main__":
    unittest.main()
