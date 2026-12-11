variable "compartment_ocid" {
  type = string
}

variable "name" {
  type    = string
  default = "slo-error-budget-events"
}

variable "query" {
  type    = string
  default = "severity = 'ERROR'"
}
