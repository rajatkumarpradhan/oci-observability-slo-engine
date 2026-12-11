# oci-observability-slo-engine

Error budgets, burn rates and multi-window SLO alerting for **OCI Monitoring**, with the alarms in Terraform and the maths in a dependency-free Python engine you can run anywhere.

Code and local tests only. Nothing here is deployed.

## Deployment status

**Not deployed. No alarm, topic or saved search in this repository exists in any tenancy.**

- The Terraform is formatted, initialized with `-backend=false`, validated, and exercised with `terraform test` against a **mocked provider** (`mock_provider "oci"`). Mocked applies prove wiring and assertions, not that a live tenancy accepts these queries.
- The metric names (`oci_lbaas` namespace, `HttpResponses5xx`) are examples. Confirm the real metric names for your service before applying; the alarm queries are only as good as the metric they read.
- The Python tests and the demo run offline on hand-written JSON. `slo/sample_slo.json` is a **simulated** document with made-up counts.
- CI runs the same offline checks. Green CI means the code formats, validates and passes its tests. It does not mean an alarm exists.
- Alarms, a notification topic and an email subscription are billable resources outside the free tier. Applying this needs an approved tenancy and an email endpoint.

## What it builds

```
terraform/
  modules/slo/            ONS topic + email subscription + three monitoring alarms
  modules/savedsearch/    oci_logging_log_saved_search over the error logs
  environments/dev/       wires both modules, tfvars example, terraform test
slo/
  burn_rate.py            error budget, burn rate, multi-window decision
  sample_slo.json         simulated sample document
tests/
  test_burn_rate.py
  test_hcl_hygiene.py
```

### The three alarms

| Alarm | Window | Severity | Pending | Meaning |
| --- | --- | --- | --- | --- |
| `slo-fast-burn` | 5m | CRITICAL | 5m | Budget is going fast right now |
| `slo-slow-burn` | 1h | WARNING | 15m | Spending faster than the objective allows, but not a cliff |
| `slo-budget-exhausted` | 1d | CRITICAL | 30m | The day's budget is gone, stop shipping risky changes |

All three read one namespace, notify one topic, and carry a `pending_duration` so a single bad minute does not page anyone. `terraform test` asserts the count, the severities, the pending durations, that every alarm is enabled, and that they share a destination.

### The engine

```bash
python3 slo/burn_rate.py < slo/sample_slo.json
```

It computes:

- `burn_rate`: observed failure fraction divided by the failure fraction the objective allows. 1.0 is exactly sustainable.
- `error_budget_remaining`: 1.0 untouched, 0.0 spent.
- `budget_minutes`: minutes of full outage the objective permits across the window (99.9% over 28 days is 40.32 minutes).
- `decision`: the multi-window rule. `page` only when **both** the fast and slow windows are over their thresholds, `ticket` when the slow window alone is hot, `ok` otherwise.

That rule is the point: a short spike lights up the fast window but not the slow one, so nobody is woken for it. The sample document deliberately has both windows hot and prints `"decision": "page"`.

Supply one observed window (`observed`) or two (`observed_fast`, `observed_slow`). Two windows is what the page decision is designed for; one window is treated as both.

## Tests

```bash
python3 -m unittest discover -s tests -v          # 37 tests
terraform fmt -check -recursive terraform
terraform -chdir=terraform/environments/dev init -backend=false
terraform -chdir=terraform/environments/dev validate
terraform -chdir=terraform/environments/dev test    # 2 runs, 9 assertions
```

- `test_burn_rate.py` (28 tests): validation of SLO documents, the arithmetic (sustainable spend gives burn rate 1.0, twice sustainable gives 2.0, exhausted budget floors at zero), the multi-window decisions, and the CLI entry point including the two-window path.
- `test_hcl_hygiene.py` (9 tests): no real OCIDs or key material, no `terraform.tfvars`, module files present, exactly three alarms, all enabled, saved search has a query, environment wires both modules, workflow exists.
- `tests/architecture.tftest.hcl`: 2 runs, 9 assertions on the mocked provider.

## Using it for real (not done here)

1. Confirm the metric namespace and the failure metric for your service in a live tenancy.
2. Decide the objective and window, then derive thresholds: a 99.9% objective over 28 days with a 14.4x fast threshold and a 6x slow threshold is the common multi-window setup.
3. Apply in a non-production tenancy first, drive real errors, and watch which alarms fire.
4. Only then point it at production, with the email endpoint you actually monitor.

## License

MIT.
