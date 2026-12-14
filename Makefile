COMPOSE = docker compose -f local/docker-compose.yml

.PHONY: up down test lint render

up:      ## run both services + traffic + Prometheus + Grafana locally
	$(COMPOSE) up -d --build
	@echo "orders http://localhost:8002/docs | catalog http://localhost:8001/docs | Grafana http://localhost:3000"

down:
	$(COMPOSE) down

test:
	cd services/catalog && pytest -q
	cd services/orders && pytest -q

lint:
	ruff check .
	terraform -chdir=terraform fmt -check -recursive

render:  ## show the manifests ArgoCD will apply for staging
	@for s in catalog orders; do helm template $$s charts/microservice -f gitops/values/staging/$$s.yaml; done
