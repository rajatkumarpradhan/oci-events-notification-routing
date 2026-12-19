"""Tests for the Events rule audit."""

import copy
import os
import unittest

from eventroute.checks import (
    ACTION_DISABLED,
    BAD_ENDPOINT,
    BAD_PROTOCOL,
    DUPLICATE_ACTION,
    NO_ACTIONS,
    NO_COMPARTMENT_FILTER,
    NO_EVENT_TYPES,
    NO_SUBSCRIPTIONS,
    ONS_WITHOUT_TOPIC,
    RULE_DISABLED,
    UNKNOWN_ACTION_TYPE,
    UNKNOWN_SERVICE,
    UNKNOWN_TOPIC,
    WILDCARD_EVENT_TYPE,
    audit,
)
from eventroute.model import RoutingSpec, SpecError, load_spec

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..", "samples")

BASE = {
    "rule": {
        "display_name": "bucket-writes",
        "compartment_id": "c-prod",
        "is_enabled": True,
        "condition": {
            "eventType": ["com.oraclecloud.objectstorage.createbucket"],
            "compartmentId": "c-prod",
        },
        "actions": [{"action_type": "ONS", "is_enabled": True, "topic_id": "t1"}],
    },
    "topics": [
        {
            "id": "t1",
            "name": "oncall",
            "subscriptions": [{"protocol": "HTTPS", "endpoint": "https://hooks.example.com/x"}],
        }
    ],
}


def spec(**overrides):
    raw = copy.deepcopy(BASE)
    raw.update(overrides)
    return RoutingSpec.from_dict(raw)


def rule_spec(**rule_overrides):
    raw = copy.deepcopy(BASE)
    raw["rule"].update(rule_overrides)
    return RoutingSpec.from_dict(raw)


def codes(report):
    return sorted(report.codes())


class CleanSpecTest(unittest.TestCase):
    def test_a_complete_specification_is_clean(self):
        self.assertEqual(audit(spec()).findings, ())

    def test_the_sample_specification_is_clean(self):
        report = audit(load_spec(os.path.join(SAMPLES, "routing.json")))
        self.assertEqual(report.findings, ())
        self.assertFalse(report.blocking)

    def test_the_broken_sample_reports_eight_findings(self):
        report = audit(load_spec(os.path.join(SAMPLES, "routing-broken.json")))
        self.assertEqual(len(report.findings), 8)
        self.assertEqual(report.severity_counts()["critical"], 1)
        self.assertTrue(report.blocking)


class RuleTest(unittest.TestCase):
    def test_no_actions(self):
        report = audit(rule_spec(actions=[]))
        self.assertEqual(codes(report), [NO_ACTIONS])

    def test_unknown_action_type(self):
        report = audit(rule_spec(actions=[{"action_type": "EMAIL"}]))
        self.assertIn(UNKNOWN_ACTION_TYPE, report.codes())

    def test_disabled_action(self):
        report = audit(rule_spec(actions=[{"action_type": "ONS", "is_enabled": False, "topic_id": "t1"}]))
        self.assertEqual(codes(report), [ACTION_DISABLED])

    def test_ons_action_without_a_topic(self):
        report = audit(rule_spec(actions=[{"action_type": "ONS"}]))
        self.assertEqual(codes(report), [ONS_WITHOUT_TOPIC])

    def test_unknown_topic(self):
        report = audit(rule_spec(actions=[{"action_type": "ONS", "topic_id": "t-missing"}]))
        self.assertEqual(codes(report), [UNKNOWN_TOPIC])

    def test_topic_without_subscriptions(self):
        report = audit(spec(topics=[{"id": "t1", "name": "oncall", "subscriptions": []}]))
        self.assertEqual(codes(report), [NO_SUBSCRIPTIONS])

    def test_subscriptions_are_checked_once_per_topic(self):
        report = audit(
            spec(
                rule={
                    "display_name": "dup",
                    "compartment_id": "c-prod",
                    "condition": {"eventType": ["com.oraclecloud.compute.launchinstance"], "compartmentId": "c-prod"},
                    "actions": [
                        {"action_type": "ONS", "topic_id": "t1"},
                        {"action_type": "ONS", "topic_id": "t1"},
                    ],
                },
                topics=[{"id": "t1", "name": "oncall", "subscriptions": [{"protocol": "SMS", "endpoint": "x"}]}],
            )
        )
        self.assertEqual(codes(report).count(BAD_PROTOCOL), 1)
        self.assertIn(DUPLICATE_ACTION, report.codes())

    def test_bad_https_endpoint(self):
        report = audit(spec(topics=[{"id": "t1", "name": "oncall", "subscriptions": [{"protocol": "HTTPS", "endpoint": "hooks.example.com"}]}]))
        self.assertEqual(codes(report), [BAD_ENDPOINT])

    def test_bad_email_endpoint(self):
        report = audit(spec(topics=[{"id": "t1", "name": "oncall", "subscriptions": [{"protocol": "EMAIL", "endpoint": "oncall"}]}]))
        self.assertEqual(codes(report), [BAD_ENDPOINT])

    def test_disabled_rule(self):
        report = audit(rule_spec(is_enabled=False))
        self.assertEqual(codes(report), [RULE_DISABLED])

    def test_missing_event_types(self):
        report = audit(rule_spec(condition={"compartmentId": "c-prod"}))
        self.assertEqual(codes(report), [NO_EVENT_TYPES])

    def test_wildcard_event_type_is_critical(self):
        report = audit(rule_spec(condition={"eventType": ["*"], "compartmentId": "c-prod"}))
        self.assertEqual(codes(report), [WILDCARD_EVENT_TYPE])
        self.assertEqual(report.findings[0].severity, "critical")

    def test_unknown_service(self):
        report = audit(rule_spec(condition={"eventType": ["com.oraclecloud.quantumteleport.start"], "compartmentId": "c-prod"}))
        self.assertEqual(codes(report), [UNKNOWN_SERVICE])

    def test_missing_compartment_filter(self):
        report = audit(rule_spec(condition={"eventType": ["com.oraclecloud.objectstorage.createbucket"]}))
        self.assertEqual(codes(report), [NO_COMPARTMENT_FILTER])
        self.assertEqual(report.findings[0].severity, "high")

    def test_a_json_string_condition_is_accepted(self):
        report = audit(
            rule_spec(condition='{"eventType": ["com.oraclecloud.objectstorage.createbucket"], "compartmentId": "c-prod"}')
        )
        self.assertEqual(report.findings, ())


class LoaderTest(unittest.TestCase):
    def test_missing_file(self):
        with self.assertRaises(SpecError):
            load_spec("/nonexistent/routing.json")

    def test_specification_without_a_rule(self):
        with self.assertRaises(SpecError):
            RoutingSpec.from_dict({"topics": []})

    def test_rule_without_a_condition(self):
        with self.assertRaises(SpecError):
            RoutingSpec.from_dict({"rule": {"display_name": "x", "compartment_id": "c"}})

    def test_condition_that_is_not_json(self):
        with self.assertRaises(SpecError):
            RoutingSpec.from_dict({"rule": {"display_name": "x", "compartment_id": "c", "condition": "{oops"}})

    def test_topic_without_an_id(self):
        with self.assertRaises(SpecError):
            RoutingSpec.from_dict({"rule": {"display_name": "x", "compartment_id": "c", "condition": {}}, "topics": [{"name": "n"}]})

    def test_subscription_needs_an_endpoint(self):
        with self.assertRaises(SpecError):
            RoutingSpec.from_dict(
                {"rule": {"display_name": "x", "compartment_id": "c", "condition": {}}, "topics": [{"id": "t", "name": "n", "subscriptions": [{"protocol": "EMAIL"}]}]}
            )


if __name__ == "__main__":
    unittest.main()
