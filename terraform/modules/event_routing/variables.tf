variable "compartment_id" {
  description = "Compartment that owns the topic and the rule."
  type        = string

  validation {
    condition     = can(regex("^ocid1\\.compartment\\.", var.compartment_id))
    error_message = "compartment_id must be a compartment OCID."
  }
}

variable "topic_name" {
  description = "Notification topic name."
  type        = string
  default     = "platform-oncall"

  validation {
    condition     = can(regex("^[A-Za-z0-9_-]{1,255}$", var.topic_name))
    error_message = "topic_name must be 1-255 letters, digits, underscores or hyphens."
  }
}

variable "subscriptions" {
  description = "Notification subscriptions for the topic."
  type = list(object({
    protocol = string
    endpoint = string
  }))
  default = []

  validation {
    condition     = alltrue([for subscription in var.subscriptions : contains(["EMAIL", "HTTPS", "PAGERDUTY", "SLACK", "CUSTOM_HTTPS"], subscription.protocol)])
    error_message = "subscription protocols must be EMAIL, HTTPS, PAGERDUTY, SLACK or CUSTOM_HTTPS."
  }

  validation {
    condition     = alltrue([for subscription in var.subscriptions : subscription.protocol != "HTTPS" || startswith(subscription.endpoint, "https://")])
    error_message = "an HTTPS subscription needs an https:// endpoint."
  }

  validation {
    condition     = alltrue([for subscription in var.subscriptions : subscription.protocol != "EMAIL" || can(regex("@", subscription.endpoint))])
    error_message = "an EMAIL subscription needs an address."
  }
}

variable "rule_display_name" {
  description = "Events rule name."
  type        = string
  default     = "bucket-writes-to-oncall"
}

variable "rule_is_enabled" {
  description = "Whether the rule is enabled."
  type        = bool
  default     = true
}

variable "event_types" {
  description = "Event types the rule matches. Wildcards are rejected."
  type        = list(string)
  default     = ["com.oraclecloud.objectstorage.createbucket"]

  validation {
    condition     = length(var.event_types) > 0 && alltrue([for event_type in var.event_types : event_type != "*" && length(split(".", event_type)) >= 3])
    error_message = "event_types must be fully qualified event names; a wildcard matches the whole tenancy and is refused."
  }
}

variable "watch_compartment_id" {
  description = "Compartment the condition filters on. Empty means the rule compartment."
  type        = string
  default     = ""

  validation {
    condition     = var.watch_compartment_id == "" || can(regex("^ocid1\\.compartment\\.", var.watch_compartment_id))
    error_message = "watch_compartment_id must be empty or a compartment OCID."
  }
}

variable "freeform_tags" {
  description = "Free-form tags applied to every resource."
  type        = map(string)
  default     = {}
}
