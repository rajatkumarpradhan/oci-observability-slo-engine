variable "tenancy_ocid" {
  type = string
}

variable "region" {
  type    = string
  default = "ap-mumbai-1"
}

variable "compartment_ocid" {
  type = string
}

variable "alarm_email" {
  type = string
}

variable "metric_namespace" {
  type    = string
  default = "oci_lbaas"
}

variable "error_metric" {
  type    = string
  default = "HttpResponses5xx"
}

variable "fast_threshold" {
  type    = number
  default = 14.4
}

variable "slow_threshold" {
  type    = number
  default = 6.0
}
