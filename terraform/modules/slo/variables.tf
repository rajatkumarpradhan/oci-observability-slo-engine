variable "compartment_ocid" {
  type = string
}

variable "alarm_email" {
  type = string
}

variable "metric_namespace" {
  type        = string
  default     = "oci_lbaas"
  description = "Monitoring namespace the SLO metrics live in."
}

variable "error_metric" {
  type        = string
  default     = "HttpResponses5xx"
  description = "Metric that counts failed requests. Confirm the exact name in your tenancy before applying."
}

variable "fast_window" {
  type    = string
  default = "5m"
}

variable "slow_window" {
  type    = string
  default = "1h"
}

variable "fast_threshold" {
  type    = number
  default = 14.4
}

variable "slow_threshold" {
  type    = number
  default = 6.0
}

variable "daily_budget_events" {
  type        = number
  default     = 200
  description = "Failed events allowed per day by the objective at current traffic."
}
