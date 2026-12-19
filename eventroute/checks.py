"""Checks for an Events rule and its notification targets."""

from __future__ import annotations

from dataclasses import dataclass

from .model import ACTION_TYPES, PROTOCOLS, Finding, RoutingSpec, Rule

SERVICES = (
    "objectstorage",
    "compute",
    "database",
    "autonomousdatabase",
    "identity",
    "vcn",
    "blockstorage",
    "functions",
    "streaming",
    "logging",
)

NO_ACTIONS = "NO_ACTIONS"
UNKNOWN_ACTION_TYPE = "UNKNOWN_ACTION_TYPE"
ACTION_DISABLED = "ACTION_DISABLED"
ONS_WITHOUT_TOPIC = "ONS_ACTION_WITHOUT_TOPIC"
UNKNOWN_TOPIC = "UNKNOWN_TOPIC"
RULE_DISABLED = "RULE_DISABLED"
NO_EVENT_TYPES = "NO_EVENT_TYPES"
WILDCARD_EVENT_TYPE = "WILDCARD_EVENT_TYPE"
UNKNOWN_SERVICE = "UNKNOWN_EVENT_SERVICE"
NO_COMPARTMENT_FILTER = "NO_COMPARTMENT_FILTER"
DUPLICATE_ACTION = "DUPLICATE_ACTION"
NO_SUBSCRIPTIONS = "TOPIC_WITHOUT_SUBSCRIPTIONS"
BAD_PROTOCOL = "UNKNOWN_SUBSCRIPTION_PROTOCOL"
BAD_ENDPOINT = "SUSPECT_SUBSCRIPTION_ENDPOINT"
DISABLED_SUBSCRIPTION = "DISABLED_SUBSCRIPTION"


@dataclass(frozen=True)
class Report:
    findings: tuple[Finding, ...]

    def codes(self) -> list[str]:
        return [finding.code for finding in self.findings]

    def severity_counts(self) -> dict[str, int]:
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for finding in self.findings:
            counts[finding.severity] = counts.get(finding.severity, 0) + 1
        return counts

    @property
    def blocking(self) -> bool:
        counts = self.severity_counts()
        return counts["critical"] > 0 or counts["high"] > 0


def audit(spec: RoutingSpec) -> Report:
    findings: list[Finding] = []
    rule = spec.rule

    findings.extend(_rule_findings(rule))

    if not rule.actions:
        findings.append(
            Finding(
                code=NO_ACTIONS,
                severity="high",
                detail="the rule has no actions, so a matching event goes nowhere",
                subject=rule.display_name,
            )
        )

    seen_actions: set[tuple[str, str]] = set()
    for action in rule.actions:
        if action.action_type not in ACTION_TYPES:
            findings.append(
                Finding(
                    code=UNKNOWN_ACTION_TYPE,
                    severity="high",
                    detail=f"action type {action.action_type!r} is not one of {', '.join(ACTION_TYPES)}",
                    subject=rule.display_name,
                )
            )
        if not action.is_enabled:
            findings.append(
                Finding(
                    code=ACTION_DISABLED,
                    severity="medium",
                    detail=f"the {action.action_type} action is disabled, so the rule is silent",
                    subject=rule.display_name,
                )
            )
        key = (action.action_type, action.topic_id)
        if key in seen_actions:
            findings.append(
                Finding(
                    code=DUPLICATE_ACTION,
                    severity="low",
                    detail=f"the {action.action_type} action is listed more than once",
                    subject=rule.display_name,
                )
            )
        seen_actions.add(key)

        if action.action_type == "ONS" and not action.topic_id:
            findings.append(
                Finding(
                    code=ONS_WITHOUT_TOPIC,
                    severity="high",
                    detail="an ONS action needs a topic_id, otherwise there is nowhere to publish",
                    subject=rule.display_name,
                )
            )

    findings.extend(_topic_findings(spec))

    return Report(findings=tuple(findings))


def _topic_findings(spec: RoutingSpec) -> list[Finding]:
    """Check each topic an ONS action publishes to, once."""

    findings: list[Finding] = []
    topic_ids = sorted({action.topic_id for action in spec.rule.actions if action.action_type == "ONS" and action.topic_id})
    for topic_id in topic_ids:
        topic = spec.topic(topic_id)
        if topic is None:
            findings.append(
                Finding(
                    code=UNKNOWN_TOPIC,
                    severity="high",
                    detail=f"ONS action points at topic {topic_id}, which is not in the specification",
                    subject=spec.rule.display_name,
                )
            )
            continue
        if not topic.subscriptions:
            findings.append(
                Finding(
                    code=NO_SUBSCRIPTIONS,
                    severity="high",
                    detail=f"topic {topic.name} has no subscription, so published events reach nobody",
                    subject=topic.name,
                )
            )
        for subscription in topic.subscriptions:
            if subscription.protocol not in PROTOCOLS:
                findings.append(
                    Finding(
                        code=BAD_PROTOCOL,
                        severity="medium",
                        detail=f"subscription protocol {subscription.protocol!r} is not one of {', '.join(PROTOCOLS)}",
                        subject=topic.name,
                    )
                )
            elif subscription.protocol == "HTTPS" and not subscription.endpoint.startswith("https://"):
                findings.append(
                    Finding(
                        code=BAD_ENDPOINT,
                        severity="medium",
                        detail=f"HTTPS subscription endpoint {subscription.endpoint!r} is not an https URL",
                        subject=topic.name,
                    )
                )
            elif subscription.protocol == "EMAIL" and "@" not in subscription.endpoint:
                findings.append(
                    Finding(
                        code=BAD_ENDPOINT,
                        severity="medium",
                        detail=f"EMAIL subscription endpoint {subscription.endpoint!r} is not an address",
                        subject=topic.name,
                    )
                )
    return findings


def _rule_findings(rule: Rule) -> list[Finding]:
    findings: list[Finding] = []

    if not rule.is_enabled:
        findings.append(
            Finding(
                code=RULE_DISABLED,
                severity="medium",
                detail="the rule is disabled, so it matches nothing",
                subject=rule.display_name,
            )
        )

    event_types = rule.event_types
    if not event_types:
        findings.append(
            Finding(
                code=NO_EVENT_TYPES,
                severity="high",
                detail="the condition has no eventType list, so it can never match",
                subject=rule.display_name,
            )
        )
    for event_type in event_types:
        if event_type.strip() == "*":
            findings.append(
                Finding(
                    code=WILDCARD_EVENT_TYPE,
                    severity="critical",
                    detail="the rule matches every event type in the tenancy, which is almost never intended",
                    subject=rule.display_name,
                )
            )
            continue
        parts = event_type.split(".")
        service = parts[2] if len(parts) >= 3 and parts[0] == "com" and parts[1] == "oraclecloud" else parts[0]
        if service not in SERVICES:
            findings.append(
                Finding(
                    code=UNKNOWN_SERVICE,
                    severity="medium",
                    detail=f"event type {event_type!r} names service {service!r}, which is not in the known list",
                    subject=rule.display_name,
                )
            )

    if not rule.condition.get("compartmentId"):
        findings.append(
            Finding(
                code=NO_COMPARTMENT_FILTER,
                severity="high",
                detail="the condition has no compartmentId, so the rule watches the whole tenancy",
                subject=rule.display_name,
            )
        )

    return findings
