output "saved_search_id" {
  value = oci_logging_log_saved_search.errors.id
}

output "test_surface" {
  value = {
    name       = oci_logging_log_saved_search.errors.name
    query      = oci_logging_log_saved_search.errors.query
    has_filter = can(regex("severity", oci_logging_log_saved_search.errors.query))
  }
}
