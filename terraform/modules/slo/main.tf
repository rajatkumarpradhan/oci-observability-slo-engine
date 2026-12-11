resource "oci_ons_notification_topic" "slo" {
  compartment_id = var.compartment_ocid
  name           = "slo-alerts"

  freeform_tags = {
    project = "oci-observability-slo-engine"
  }
}

resource "oci_ons_subscription" "slo_email" {
  compartment_id = var.compartment_ocid
  topic_id       = oci_ons_notification_topic.slo.id
  protocol       = "EMAIL"
  endpoint       = var.alarm_email
}

resource "oci_monitoring_alarm" "fast_burn" {
  compartment_id        = var.compartment_ocid
  display_name          = "slo-fast-burn"
  destinations          = [oci_ons_notification_topic.slo.id]
  is_enabled            = true
  metric_compartment_id = var.compartment_ocid
  namespace             = var.metric_namespace
  query                 = "${var.error_metric}[${var.fast_window}].sum() > ${var.fast_threshold}"
  severity              = "CRITICAL"
  pending_duration      = "PT5M"
  message_format        = "ONS_OPTIMIZED"
  body                  = "Fast burn window is over its burn-rate threshold. Check the SLO engine decision before paging anyone."

  freeform_tags = {
    project = "oci-observability-slo-engine"
  }
}

resource "oci_monitoring_alarm" "slow_burn" {
  compartment_id        = var.compartment_ocid
  display_name          = "slo-slow-burn"
  destinations          = [oci_ons_notification_topic.slo.id]
  is_enabled            = true
  metric_compartment_id = var.compartment_ocid
  namespace             = var.metric_namespace
  query                 = "${var.error_metric}[${var.slow_window}].sum() > ${var.slow_threshold}"
  severity              = "WARNING"
  pending_duration      = "PT15M"
  message_format        = "ONS_OPTIMIZED"
  body                  = "Slow burn window is spending budget faster than the objective allows."

  freeform_tags = {
    project = "oci-observability-slo-engine"
  }
}

resource "oci_monitoring_alarm" "budget_exhausted" {
  compartment_id        = var.compartment_ocid
  display_name          = "slo-budget-exhausted"
  destinations          = [oci_ons_notification_topic.slo.id]
  is_enabled            = true
  metric_compartment_id = var.compartment_ocid
  namespace             = var.metric_namespace
  query                 = "${var.error_metric}[1d].sum() > ${var.daily_budget_events}"
  severity              = "CRITICAL"
  pending_duration      = "PT30M"
  message_format        = "ONS_OPTIMIZED"
  body                  = "The daily error budget is spent. Freeze risky changes until the window resets."

  freeform_tags = {
    project = "oci-observability-slo-engine"
  }
}
