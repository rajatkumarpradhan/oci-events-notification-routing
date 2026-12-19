"""Model for an Events rule plus the notification topic it publishes to."""

from __future__ import annotations

import json
from collections.abc import Mapping as MappingABC
from dataclasses import dataclass, field
from pathlib import Path

ACTION_TYPES = ("ONS", "OSS", "FAAS", "STREAMING")
PROTOCOLS = ("EMAIL", "HTTPS", "PAGERDUTY", "SLACK", "CUSTOM_HTTPS")


class SpecError(ValueError):
    """Raised when the routing specification cannot be read."""


@dataclass(frozen=True)
class Action:
    action_type: str
    is_enabled: bool = True
    topic_id: str = ""
    description: str = ""

    @classmethod
    def from_dict(cls, raw: object) -> "Action":
        if not isinstance(raw, MappingABC):
            raise SpecError("every action must be an object")
        action_type = str(raw.get("action_type") or "").strip().upper()
        if not action_type:
            raise SpecError("an action needs an action_type")
        return cls(
            action_type=action_type,
            is_enabled=bool(raw.get("is_enabled", True)),
            topic_id=str(raw.get("topic_id") or "").strip(),
            description=str(raw.get("description") or ""),
        )


@dataclass(frozen=True)
class Subscription:
    protocol: str
    endpoint: str

    @classmethod
    def from_dict(cls, raw: object) -> "Subscription":
        if not isinstance(raw, MappingABC):
            raise SpecError("every subscription must be an object")
        protocol = str(raw.get("protocol") or "").strip().upper()
        endpoint = str(raw.get("endpoint") or "").strip()
        if not protocol or not endpoint:
            raise SpecError("a subscription needs a protocol and an endpoint")
        return cls(protocol=protocol, endpoint=endpoint)


@dataclass(frozen=True)
class Topic:
    id: str
    name: str
    subscriptions: tuple[Subscription, ...] = ()

    @classmethod
    def from_dict(cls, raw: object) -> "Topic":
        if not isinstance(raw, MappingABC):
            raise SpecError("every topic must be an object")
        if not raw.get("id") or not raw.get("name"):
            raise SpecError("a topic needs an id and a name")
        return cls(
            id=str(raw["id"]),
            name=str(raw["name"]),
            subscriptions=tuple(Subscription.from_dict(entry) for entry in raw.get("subscriptions") or []),
        )


@dataclass(frozen=True)
class Rule:
    display_name: str
    compartment_id: str
    condition: Mapping[str, object]
    actions: tuple[Action, ...] = ()
    is_enabled: bool = True

    @classmethod
    def from_dict(cls, raw: object) -> "Rule":
        if not isinstance(raw, MappingABC):
            raise SpecError("the rule must be an object")
        if not raw.get("display_name") or not raw.get("compartment_id"):
            raise SpecError("a rule needs a display_name and a compartment_id")
        condition = raw.get("condition")
        if isinstance(condition, str):
            try:
                condition = json.loads(condition)
            except json.JSONDecodeError as exc:
                raise SpecError(f"rule condition is not valid JSON: {exc}") from exc
        if not isinstance(condition, MappingABC):
            raise SpecError("the rule condition must be a JSON object or a JSON string")
        return cls(
            display_name=str(raw["display_name"]),
            compartment_id=str(raw["compartment_id"]),
            condition=dict(condition),
            actions=tuple(Action.from_dict(entry) for entry in raw.get("actions") or []),
            is_enabled=bool(raw.get("is_enabled", True)),
        )

    @property
    def event_types(self) -> tuple[str, ...]:
        raw = self.condition.get("eventType") or []
        if isinstance(raw, str):
            return (raw,)
        return tuple(str(value) for value in raw)


@dataclass(frozen=True)
class RoutingSpec:
    rule: Rule
    topics: tuple[Topic, ...] = field(default_factory=tuple)

    def topic(self, topic_id: str) -> Topic | None:
        for topic in self.topics:
            if topic.id == topic_id:
                return topic
        return None

    @classmethod
    def from_dict(cls, raw: object) -> "RoutingSpec":
        if not isinstance(raw, MappingABC):
            raise SpecError("the specification must be a JSON object")
        if "rule" not in raw:
            raise SpecError("the specification needs a rule block")
        return cls(
            rule=Rule.from_dict(raw["rule"]),
            topics=tuple(Topic.from_dict(entry) for entry in raw.get("topics") or []),
        )


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    detail: str
    subject: str


def load_spec(path: str | Path) -> RoutingSpec:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SpecError(f"specification not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SpecError(f"specification is not valid JSON: {exc}") from exc
    return RoutingSpec.from_dict(raw)
