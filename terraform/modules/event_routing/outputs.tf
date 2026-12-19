output "topic_id" {
  description = "OCID of the notification topic."
  value       = oci_ons_notification_topic.this.id
}

output "topic_name" {
  description = "Name of the notification topic."
  value       = oci_ons_notification_topic.this.name
}

output "subscription_count" {
  description = "Number of subscriptions on the topic."
  value       = length(var.subscriptions)
}

output "rule_id" {
  description = "OCID of the events rule."
  value       = oci_events_rule.this.id
}

output "rule_condition" {
  description = "JSON condition the rule matches on."
  value       = oci_events_rule.this.condition
}

output "rule_is_enabled" {
  description = "Whether the rule is enabled."
  value       = oci_events_rule.this.is_enabled
}
