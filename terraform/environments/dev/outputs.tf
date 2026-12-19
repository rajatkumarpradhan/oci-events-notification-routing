output "topic_id" {
  description = "OCID of the notification topic."
  value       = module.event_routing.topic_id
}

output "topic_name" {
  description = "Name of the notification topic."
  value       = module.event_routing.topic_name
}

output "subscription_count" {
  description = "Number of subscriptions on the topic."
  value       = module.event_routing.subscription_count
}

output "rule_condition" {
  description = "JSON condition the rule matches on."
  value       = module.event_routing.rule_condition
}
