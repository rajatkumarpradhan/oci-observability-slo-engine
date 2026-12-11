module "slo" {
  source = "../../modules/slo"

  compartment_ocid = var.compartment_ocid
  alarm_email      = var.alarm_email
  metric_namespace = var.metric_namespace
  error_metric     = var.error_metric
  fast_threshold   = var.fast_threshold
  slow_threshold   = var.slow_threshold
}

module "savedsearch" {
  source = "../../modules/savedsearch"

  compartment_ocid = var.compartment_ocid
}
