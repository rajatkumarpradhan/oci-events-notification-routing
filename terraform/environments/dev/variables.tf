variable "tenancy_ocid" {
  description = "Tenancy OCID used to authenticate the provider."
  type        = string

  validation {
    condition     = can(regex("^ocid1\\.tenancy\\.", var.tenancy_ocid))
    error_message = "tenancy_ocid must be an OCI tenancy OCID."
  }
}

variable "region" {
  description = "Region of the topic and rule."
  type        = string
  default     = "ap-mumbai-1"
}

variable "compartment_id" {
  description = "Compartment that owns the topic and rule."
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
}

variable "subscriptions" {
  description = "Notification subscriptions."
  type = list(object({
    protocol = string
    endpoint = string
  }))
  default = [
    { protocol = "EMAIL", endpoint = "oncall@example.com" },
  ]

  validation {
    condition     = alltrue([for subscription in var.subscriptions : contains(["EMAIL", "HTTPS", "PAGERDUTY", "SLACK", "CUSTOM_HTTPS"], subscription.protocol)])
    error_message = "subscription protocols must be EMAIL, HTTPS, PAGERDUTY, SLACK or CUSTOM_HTTPS."
  }

  validation {
    condition     = alltrue([for subscription in var.subscriptions : subscription.protocol != "HTTPS" || startswith(subscription.endpoint, "https://")])
    error_message = "an HTTPS subscription needs an https:// endpoint."
  }
}

variable "rule_display_name" {
  description = "Events rule name."
  type        = string
  default     = "bucket-writes-to-oncall"
}

variable "event_types" {
  description = "Event types the rule matches."
  type        = list(string)
  default     = ["com.oraclecloud.objectstorage.createbucket"]

  validation {
    condition     = length(var.event_types) > 0 && alltrue([for event_type in var.event_types : event_type != "*" && length(split(".", event_type)) >= 3])
    error_message = "event_types must be fully qualified event names; a wildcard is refused."
  }
}
