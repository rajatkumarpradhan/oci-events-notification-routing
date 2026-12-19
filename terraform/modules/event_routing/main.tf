locals {
  watched_compartment = var.watch_compartment_id != "" ? var.watch_compartment_id : var.compartment_id
  condition = jsonencode({
    eventType     = var.event_types
    compartmentId = local.watched_compartment
  })
}

resource "oci_ons_notification_topic" "this" {
  compartment_id = var.compartment_id
  name           = var.topic_name
  description    = "Events published by the ${var.rule_display_name} rule."
  freeform_tags  = var.freeform_tags
}

resource "oci_ons_subscription" "this" {
  count = length(var.subscriptions)

  compartment_id = var.compartment_id
  topic_id       = oci_ons_notification_topic.this.id
  protocol       = var.subscriptions[count.index].protocol
  endpoint       = var.subscriptions[count.index].endpoint
  freeform_tags  = var.freeform_tags
}

resource "oci_events_rule" "this" {
  compartment_id = var.compartment_id
  display_name   = var.rule_display_name
  is_enabled     = var.rule_is_enabled
  condition      = local.condition
  description    = "Routes ${join(", ", var.event_types)} to the ${var.topic_name} topic."
  freeform_tags  = var.freeform_tags

  actions {
    actions {
      action_type = "ONS"
      is_enabled  = true
      topic_id    = oci_ons_notification_topic.this.id
      description = "publish to ${var.topic_name}"
    }
  }
}
