resource "oci_logging_log_saved_search" "errors" {
  compartment_id = var.compartment_ocid
  name           = var.name
  query          = var.query

  freeform_tags = {
    project = "oci-observability-slo-engine"
  }
}
