# Audit rules

The audit reads one Events rule, the condition it matches on, and the
notification topics its ONS actions publish to. It answers whether a matching
event would actually reach a person.

| Code | Severity | What it catches |
| --- | --- | --- |
| `WILDCARD_EVENT_TYPE` | critical | An event type of `*`, which matches every event in the tenancy. |
| `NO_EVENT_TYPES` | high | A condition with no `eventType` list, so it can never match. |
| `NO_COMPARTMENT_FILTER` | high | A condition with no `compartmentId`, so the rule watches the whole tenancy. |
| `NO_ACTIONS` | high | A rule with no actions, so a matching event goes nowhere. |
| `ONS_ACTION_WITHOUT_TOPIC` | high | An ONS action with no `topic_id`. |
| `UNKNOWN_TOPIC` | high | An ONS action pointing at a topic that is not in the specification. |
| `TOPIC_WITHOUT_SUBSCRIPTIONS` | high | A topic nobody subscribed to, so published events reach nobody. |
| `UNKNOWN_ACTION_TYPE` | high | An action type outside `ONS`, `OSS`, `FAAS`, `STREAMING`. |
| `ACTION_DISABLED` | medium | An action that exists but is switched off. |
| `RULE_DISABLED` | medium | The rule itself is disabled. |
| `UNKNOWN_EVENT_SERVICE` | medium | An event type naming a service outside the known list. |
| `UNKNOWN_SUBSCRIPTION_PROTOCOL` | medium | A subscription protocol outside `EMAIL`, `HTTPS`, `PAGERDUTY`, `SLACK`, `CUSTOM_HTTPS`. |
| `SUSPECT_SUBSCRIPTION_ENDPOINT` | medium | An HTTPS subscription whose endpoint is not an https URL, or an EMAIL subscription that is not an address. |
| `DUPLICATE_ACTION` | low | The same action listed more than once. |

## Event types

OCI event names are fully qualified: `com.oraclecloud.<service>.<event>`. The
audit reads the service segment and compares it against a known list, so a typo
like `com.oraclecloud.objectstoragee.createbucket` is reported instead of
silently never matching. A name that does not have the three segment shape is
treated as unknown rather than guessed at.

## Subscription checks run once per topic

Several actions can point at the same topic. The audit collects the topic ids
first and checks each topic once, so one bad subscription produces one finding
rather than one per action.

## Specification shape

```json
{
  "rule": {
    "display_name": "bucket-writes-to-oncall",
    "compartment_id": "ocid1.compartment.oc1..prod",
    "is_enabled": true,
    "condition": {
      "eventType": ["com.oraclecloud.objectstorage.createbucket"],
      "compartmentId": "ocid1.compartment.oc1..prod"
    },
    "actions": [{ "action_type": "ONS", "is_enabled": true, "topic_id": "ocid1.onstopic.oc1..oncall" }]
  },
  "topics": [
    {
      "id": "ocid1.onstopic.oc1..oncall",
      "name": "platform-oncall",
      "subscriptions": [{ "protocol": "HTTPS", "endpoint": "https://hooks.example.com/oci-events" }]
    }
  ]
}
```

`condition` may be given as an object or as a JSON string, because that is how
it arrives from the API and from Terraform's `jsonencode`.

## Exit codes

`0` when nothing critical or high was found, `1` when something was, `2` when
the specification cannot be read.
