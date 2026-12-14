# CatalogDependencyFailing

orders can't reach catalog (`catalog_call_errors_total` is rising), so customers can't place orders.

## Check
- `kubectl -n shop get pods -l app.kubernetes.io/name=catalog`: are pods running and ready?
- `kubectl -n shop get endpoints catalog`: if empty, no ready pods sit behind the service
- Error reason label: `timeout` means catalog is slow, `connection` means it's down or unreachable

## Fix
- catalog down after a deploy: revert its tag bump
- catalog slow: scale it (values file, then commit)
- Note: orders' readiness probe checks catalog, so orders pods turn NotReady while catalog is down. That's expected, not a second problem.
