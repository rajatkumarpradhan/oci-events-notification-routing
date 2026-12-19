"""Command line entry point: ``python -m eventroute.cli samples/routing.json``."""

from __future__ import annotations

import argparse
import json
import sys

from .checks import audit
from .model import SpecError, load_spec

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eventroute",
        description="Validate an OCI Events rule and its Notifications targets.",
    )
    parser.add_argument("spec", help="routing specification JSON")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        spec = load_spec(args.spec)
    except SpecError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE

    report = audit(spec)
    counts = report.severity_counts()

    if args.format == "json":
        print(
            json.dumps(
                {
                    "rule": spec.rule.display_name,
                    "event_types": list(spec.rule.event_types),
                    "actions": [action.action_type for action in spec.rule.actions],
                    "topics": [topic.name for topic in spec.topics],
                    "findings": [
                        {"code": finding.code, "severity": finding.severity, "subject": finding.subject, "detail": finding.detail}
                        for finding in report.findings
                    ],
                    "severity": counts,
                    "blocking": report.blocking,
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(f"rule                {spec.rule.display_name}")
        print(f"event types         {', '.join(spec.rule.event_types) or '-'}")
        print(f"actions             {', '.join(action.action_type for action in spec.rule.actions) or '-'}")
        print(
            f"findings            {len(report.findings)} "
            f"(critical {counts['critical']}, high {counts['high']}, medium {counts['medium']}, low {counts['low']})"
        )
        print("")
        for finding in report.findings:
            print(f"[{finding.severity:>8}] {finding.code:<32} {finding.subject:<24} {finding.detail}")

    return EXIT_FINDINGS if report.blocking else EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
