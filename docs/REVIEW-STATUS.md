# Sentinel Compose integration candidate (commit 3781297)

## Status

**Static review candidate only: not tested by `docker compose config`, not built, not started, and not a complete all-in-one release.**

This overlay is meant to be reviewed and copied onto the *existing, complete* `~/sentinel` checkout. It is not a standalone project and must not be used to replace the current `docker-compose.yaml`, Kubernetes, Helm or running containers.

It covers 14 services: RabbitMQ, Redis, PostgreSQL, Sentinel API, Worker, inference runner, inference logger, UI API, React/Nginx frontend, Prometheus, Alertmanager, Loki, Jaeger, and Grafana. Verify with static Docker Compose config on your machine first.

## Deliberately NOT integrated yet

- ClearML Server's seven existing Compose services and their storage/credentials: its actual `~/clearml-server/docker-compose.yml` was not provided.
- ClearML Serving inference + Triton, model registration, canary and endpoint wiring: the relevant serving Helm chart/templates/settings were not included in the upload.
- Jenkins and pipeline triggers/plugins/state: Jenkins is currently Helm-managed; no standalone Jenkins Compose design has been validated.
- Promtail/host log ingestion: Loki server and Grafana datasource are configured, but Docker logs are not being shipped into Loki yet.
- Automated retraining and canary promotion: not ported from Kubernetes Jenkins Jobs.
- Air-gapped image builds: Dockerfiles use `uv sync` / `npm ci`; dependency caches alone don't ensure all build inputs exist offline.

## Verified source mismatch

`infra/sql/init.sql` lacks `inference_log` and immutable history trigger present in `charts/sentinel/templates/postgres-init-configmap.yaml`; the overlay generates `infra/compose/postgres-init.sql` from that Helm ConfigMap. PostgreSQL applies this only on initial creation of an EMPTY Docker volume. Existing DB volumes need reviewed migrations, NOT deletion/re-initialization.

The frontend references `/api/*` (UI API), not the prediction API. New nginx config forwards `/api/*` to `ui-api:8001`; `api` remains the prediction service at port 8000. UI API can start the Producer process on demand but it requires valid ClearML credentials and a restored MNIST dataset.

`frontend/Dockerfile` was reported on disk but omitted from the review ZIP (apparently untracked or not selected). This overlay adds `Dockerfile.ui-compose` rather than replacing the unknown existing file.

**Important:** The frontend has hard-coded external links for Jenkins 8082, ClearML 8080, etc.; those components and ports are not all provided by this candidate. Also model-specific assumptions remain in `sentinel.serving.api`, UI labels, and PostgreSQL constraints.

## Safe next step on the original workstation

1. Review the overlay contents. Do not overwrite any existing file without comparing.
2. Validate static Compose configuration in the existing source checkout; do not start containers on the original workstation:

   ```bash
   cp .env.compose.example .env.compose.review
   # replace example passwords locally; do not upload or commit the file
   docker compose --env-file .env.compose.review -f compose.release.yaml config --quiet
   docker compose --env-file .env.compose.review -f compose.release.yaml config --services
   ```

3. Before attempting runtime validation, provide a sanitized copy of the *actual* ClearML Server Compose plus serving chart requirements and runtime env. Do not upload genuine passwords, API keys, tokens, or secret content.
4. Runtime test should occur only on the new destination machine, after image availability and offline build inputs are checked. No clones on the current source machine.

## Final release target

Once all remaining services are wired, tested and restored on the destination machine, adapt the default `docker-compose.yaml` so `docker compose up -d --build` launches all required long-running services. Training and retraining should remain explicit one-off workflows, not permanent daemons. Package a clean project release separately from the encrypted state/image migration archive.
