output "topic_id" {
  value = oci_ons_notification_topic.slo.id
}

output "alarm_ids" {
  value = [
    oci_monitoring_alarm.fast_burn.id,
    oci_monitoring_alarm.slow_burn.id,
    oci_monitoring_alarm.budget_exhausted.id,
  ]
}

output "test_surface" {
  value = {
    alarm_count = 3
    enabled     = alltrue([for a in [oci_monitoring_alarm.fast_burn, oci_monitoring_alarm.slow_burn, oci_monitoring_alarm.budget_exhausted] : a.is_enabled])
    severities  = [oci_monitoring_alarm.fast_burn.severity, oci_monitoring_alarm.slow_burn.severity, oci_monitoring_alarm.budget_exhausted.severity]
    namespaces  = distinct([oci_monitoring_alarm.fast_burn.namespace, oci_monitoring_alarm.slow_burn.namespace, oci_monitoring_alarm.budget_exhausted.namespace])
    queries     = [oci_monitoring_alarm.fast_burn.query, oci_monitoring_alarm.slow_burn.query, oci_monitoring_alarm.budget_exhausted.query]
    pending     = [oci_monitoring_alarm.fast_burn.pending_duration, oci_monitoring_alarm.slow_burn.pending_duration, oci_monitoring_alarm.budget_exhausted.pending_duration]
    same_topic  = length(distinct([for a in [oci_monitoring_alarm.fast_burn, oci_monitoring_alarm.slow_burn, oci_monitoring_alarm.budget_exhausted] : a.destinations[0]])) == 1
  }
}
