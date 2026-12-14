# EKS GitOps Platform

[![CI](https://github.com/yotambt1/eks-gitops-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/yotambt1/eks-gitops-platform/actions/workflows/ci.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-blue)

> **Status:** not deployed to a live AWS account. The infrastructure and manifests are validated in CI (`terraform validate`, `helm lint`, kubeconform), and the services run locally with `make up`.

A production-style platform for running microservices on AWS EKS, deployed with GitOps.
The two services (a small shop: **catalog** and **orders**) are deliberately simple; the point is the platform around them: infrastructure as code, a reusable Helm chart, ArgoCD, CI/CD with environment promotion, monitoring and runbooks.

```mermaid
flowchart LR
  DEV[git push] --> CI[GitHub Actions<br/>test · lint · scan]
  CI -->|build + push| ECR[(ECR)]
  CI -->|commit new tag| GIT[(gitops/values/staging)]
  GIT -->|watches| ARGO[ArgoCD]
  ARGO -->|sync| EKS
  subgraph EKS[EKS cluster]
    ORD[orders] -->|reserve stock| CAT[catalog]
    PROM[kube-prometheus-stack] -.->|ServiceMonitor| ORD & CAT
  end
  PR[Promote PR] -->|merge = approval| GITP[(gitops/values/prod)] --> ARGO
  TF[Terraform] -.->|VPC · EKS · ECR · ArgoCD| AWS[(AWS)]
```

## How a change reaches production

1. **PR**: CI runs tests and lint per service, renders the chart for every environment, validates it against the Kubernetes and CRD schemas, runs `terraform validate` and scans the images with Trivy.
2. **Merge to main**: images are built and pushed to ECR, tagged with the commit SHA. The workflow writes that tag into `gitops/values/staging/*.yaml` and commits it.
3. **ArgoCD** in the staging cluster sees the commit and rolls out the new version (rolling update, zero unavailable pods).
4. **Promote**: the *Promote to prod* workflow opens a PR that copies the staging tags to `gitops/values/prod`. Merging the PR is the approval.
5. **Rollback** = `git revert` of the tag commit. ArgoCD self-heals, so manual changes made with `kubectl` don't stick, and git stays the source of truth.

CI never holds cluster credentials. Its AWS access uses OIDC: no stored keys, and the role can only push to ECR.

## What's inside

| Area | What | Where |
|---|---|---|
| Services | `catalog` (products, stock reservation) and `orders` (calls catalog, handles timeouts, readiness depends on catalog). Prometheus metrics and tests in both | `services/` |
| Helm | **One** chart for every service: Deployment, Service, HPA, PDB, Ingress (ALB), ServiceMonitor; non-root, read-only filesystem, all capabilities dropped | `charts/microservice` |
| GitOps | ArgoCD app of apps per environment: services, kube-prometheus-stack, alert rules. Automated sync with prune and self-heal | `gitops/` |
| AWS | Terraform: VPC across 3 AZs, EKS with a managed node group, ECR (immutable tags, scan on push, lifecycle), S3/DynamoDB remote state, ArgoCD and the root app bootstrapped with Helm | `terraform/` |
| CI/CD | `ci.yml` (checks), `release.yml` (build → ECR → bump staging), `promote.yml` (PR to prod) | `.github/workflows` |
| Monitoring | PrometheusRules: error rate, p95 latency, catalog dependency failing, crash loops; Grafana dashboard | `gitops/monitoring`, `local/grafana` |
| On-call | A runbook for every alert | `docs/runbooks` |

## Run locally

```bash
make up      # catalog, orders, a traffic generator, Prometheus, Grafana
make test
```
- orders API: http://localhost:8002/docs
- Grafana: http://localhost:3000 (dashboard "Shop – Services")

Try stopping catalog (`docker compose -f local/docker-compose.yml stop catalog`) and watch orders turn NotReady and `catalog_call_errors_total` climb.

## Deploy to AWS

> EKS, the nodes and NAT cost money while running. Run `terraform destroy` when you're done.

```bash
# one-time: Terraform state bucket + lock table
terraform -chdir=terraform/bootstrap apply -var state_bucket=<unique-name>
# put the bucket name in terraform/envs/*.backend.hcl
cd terraform
terraform init -backend-config=envs/staging.backend.hcl
terraform apply -var-file=envs/staging.tfvars   # VPC, EKS, ECR, ArgoCD + root app
$(terraform output -raw kubeconfig_command)
```
Then:
- replace the placeholder registry `123456789012.dkr.ecr...` in `gitops/values/` with `terraform output ecr_registry`
- create an IAM role for GitHub OIDC (push to ECR only) and save its ARN as the repository variable `AWS_ROLE_ARN`
- the ALB Ingress needs the AWS Load Balancer Controller in the cluster (not included yet; see below)

## Next steps
- AWS Load Balancer Controller and ExternalDNS as ArgoCD apps, with IAM through EKS Pod Identity
- Secrets from AWS Secrets Manager via External Secrets Operator (the Grafana password is a placeholder today)
- Postgres (RDS) for orders instead of in-memory storage
- Argo Rollouts for canary releases driven by the error-rate metric
