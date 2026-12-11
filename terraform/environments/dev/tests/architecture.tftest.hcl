mock_provider "oci" {}

variables {
  tenancy_ocid     = "ocid1.tenancy.oc1..tftestplaceholder"
  compartment_ocid = "ocid1.compartment.oc1..tftestplaceholder"
  alarm_email      = "ops@example.com"
}

run "slo_alarms_are_wired" {
  command = apply

  assert {
    condition     = output.slo_surface.alarm_count == 3
    error_message = "Expected three SLO alarms: fast burn, slow burn, budget exhausted."
  }

  assert {
    condition     = output.slo_surface.enabled
    error_message = "Every SLO alarm must be enabled."
  }

  assert {
    condition     = output.slo_surface.severities == ["CRITICAL", "WARNING", "CRITICAL"]
    error_message = "Fast burn and budget exhaustion page; slow burn only warns."
  }

  assert {
    condition     = length(output.slo_surface.namespaces) == 1 && one(output.slo_surface.namespaces) == "oci_lbaas"
    error_message = "All three alarms must read the same metric namespace."
  }

  assert {
    condition     = output.slo_surface.same_topic
    error_message = "All alarms must notify the single SLO topic."
  }

  assert {
    condition     = can(regex("14.4", output.slo_surface.queries[0]))
    error_message = "The fast burn alarm query must carry the fast threshold."
  }

  assert {
    condition     = output.slo_surface.pending[1] == "PT15M"
    error_message = "The slow burn alarm should hold for 15 minutes before notifying."
  }

  assert {
    condition     = output.search_surface.has_filter
    error_message = "The saved search must filter on something, not scan every log."
  }
}

run "thresholds_are_configurable" {
  command = apply

  variables {
    fast_threshold = 2.0
    slow_threshold = 1.5
  }

  assert {
    condition     = can(regex("2", output.slo_surface.queries[0]))
    error_message = "A tighter fast threshold must reach the alarm query."
  }
}
