# Unit tests for the event routing module. The provider is mocked, so the
# tests plan the resources and assert on planned values without credentials.
mock_provider "oci" {}

variables {
  tenancy_ocid   = "ocid1.tenancy.oc1..aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  region         = "ap-mumbai-1"
  compartment_id = "ocid1.compartment.oc1..aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}

run "plans_a_rule_with_one_subscription" {
  command = plan

  assert {
    condition     = module.event_routing.topic_name == "platform-oncall"
    error_message = "the topic should carry the configured name."
  }

  assert {
    condition     = module.event_routing.subscription_count == 1
    error_message = "the default subscription should be created."
  }

  assert {
    condition     = can(regex("com\\.oraclecloud\\.objectstorage\\.createbucket", module.event_routing.rule_condition))
    error_message = "the condition should carry the configured event type."
  }
}

run "honours_a_longer_event_list" {
  command = plan

  variables {
    event_types   = ["com.oraclecloud.objectstorage.createbucket", "com.oraclecloud.objectstorage.deletebucket"]
    subscriptions = []
  }

  assert {
    condition     = module.event_routing.subscription_count == 0
    error_message = "an empty subscription list should create no subscriptions."
  }

  assert {
    condition     = can(regex("deletebucket", module.event_routing.rule_condition))
    error_message = "every configured event type should reach the condition."
  }
}

run "rejects_a_wildcard_event_type" {
  command = plan

  variables {
    event_types = ["*"]
  }

  expect_failures = [var.event_types]
}

run "rejects_an_http_subscription_endpoint" {
  command = plan

  variables {
    subscriptions = [{ protocol = "HTTPS", endpoint = "http://hooks.example.com/x" }]
  }

  expect_failures = [var.subscriptions]
}
