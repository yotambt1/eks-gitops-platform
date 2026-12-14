# HighErrorRate

More than 5% of a service's requests return 5xx.

## Check
- Which service and endpoint: Grafana "Requests by service"
- Did ArgoCD just sync a new version? `argocd app history <service>-<env>`, or check the last commit to `gitops/values/`
- Pod logs: `kubectl -n shop logs deploy/<service> --since=15m | grep -i error`
- For orders: is catalog healthy? (see `catalog-dependency.md`)

## Fix
- Started with a deploy: **revert the commit** that bumped the tag (`git revert <sha> && git push`). ArgoCD rolls back by itself. Don't `kubectl edit` the cluster: selfHeal will undo it.
- Otherwise open a ticket with the service, the time window, the graph and the error lines.
