output "topic_id" {
  value = module.slo.topic_id
}

output "alarm_ids" {
  value = module.slo.alarm_ids
}

output "saved_search_id" {
  value = module.savedsearch.saved_search_id
}

output "slo_surface" {
  value = module.slo.test_surface
}

output "search_surface" {
  value = module.savedsearch.test_surface
}
