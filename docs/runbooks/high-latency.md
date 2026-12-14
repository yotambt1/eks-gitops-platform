# HighLatencyP95

## Check
- `kubectl -n shop top pods` and `kubectl -n shop get hpa`: is the HPA already at max?
- Traffic spike in "Requests by service"?
- For orders: catalog latency (orders waits on it, timeout 2s)

## Fix
- Raise `autoscaling.maxReplicas` in `gitops/values/<env>/<service>.yaml`, then commit and push
- If it came with a release: revert the tag bump
