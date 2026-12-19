module "event_routing" {
  source = "../../modules/event_routing"

  compartment_id    = var.compartment_id
  topic_name        = var.topic_name
  subscriptions     = var.subscriptions
  rule_display_name = var.rule_display_name
  event_types       = var.event_types
}
