# OCI events notification routing audit

Validates an OCI Events rule together with the Notifications topic it publishes
to, so an alarm path that looks wired up in the console is checked before it is
trusted.

Events rules fail quietly. A wildcard event type matches the whole tenancy, a
rule with no `compartmentId` does the same, a disabled ONS action looks like a
working action in the console, and a topic with no confirmed subscription
delivers to nobody. None of those produce an error; they produce silence.

## What it does

- Reads a rule, its condition, its actions and the topics those actions publish
  to, from one JSON file.
- Reports fourteen finding types: a wildcard or an unscoped condition
  (critical and high), a topic with no subscriptions (high), a disabled action
  or rule (medium), a duplicated action (low).
- Parses fully qualified event names and checks the service segment against a
  known list, so a typo is caught instead of never matching.
- Checks each referenced topic once, so one bad subscription is one finding.

## Quick start

```bash
python3 -m eventroute.cli samples/routing.json
python3 -m eventroute.cli samples/routing-broken.json --format json
```

The clean sample reports `findings 0` and exits `0`. The deliberately broken
sample reports 8 findings (critical 1, high 2, medium 4, low 1) and exits `1`.

## Terraform

`terraform/modules/event_routing` creates:

- `oci_ons_notification_topic` and one `oci_ons_subscription` per configured
  subscription.
- `oci_events_rule` with `condition = jsonencode({ eventType = [...], compartmentId = ... })`
  and a single ONS action publishing to that topic.

The module refuses what the audit flags: a wildcard event type, an event type
that is not fully qualified, an HTTPS subscription with a non-https endpoint, an
EMAIL subscription without an address, and an unknown protocol.

## Tests

```bash
python3 -m unittest discover -s tests -v     # 28 tests
cd terraform/environments/dev
terraform init -backend=false
terraform test                                # 4 runs, 5 assertions, 2 expected failures
```

The Python suite covers every rule, the JSON-string condition form, the
subscription checks, the loader's error paths and the CLI's exit codes. The
Terraform tests plan against `mock_provider "oci"` and assert the condition
carries the configured event types.

## Deployment status

**Not deployed.** No topic, subscription or events rule has been created in a
live tenancy. The Terraform has been through `terraform fmt -check`, `terraform
validate` and `terraform test` with a mocked provider only, and the
specifications in `samples/` are hand-written fixtures with placeholder OCIDs.
A real deployment needs a tenancy OCID, a compartment, permissions to create
topics and rules, and a subscription endpoint that can receive a confirmation
message, none of which are configured here.

## Layout

```
eventroute/        specification model, rules, CLI
samples/           one clean and one deliberately broken specification
docs/              rule reference and specification shape
terraform/modules/ topic, subscriptions and events rule
terraform/environments/dev  environment plus mocked tests
tests/             unittest suite
```
