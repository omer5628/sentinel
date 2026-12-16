# Sentinel full-stack Docker Compose: STATIC CANDIDATE (commit 3781297)

This candidate adds **7 ClearML Server services, 2 ClearML Serving services, 1 Jenkins controller**, plus optional one-off `train` and `validator` tasks, to the 14-service core Compose. The default stack has **24 running services** (14+7+2+1); train and validator are optional profiles. It is **not a validated full release**.

## Source and specific decisions

- Origin: `sentinel-compose-review.zip` and user-provided runtime inventory, Git `3781297`.
- ClearML Server uses 7 services: `clearml-redis`, `clearml-mongo`, `clearml-elasticsearch`, `clearml-apiserver`, `clearml-fileserver`, `clearml-webserver`, `clearml-async-delete`. Naming prevents mixing Sentinel Redis with ClearML Redis. ClearML Server command and volume targets follow the official ClearML Server Compose, but host paths are replaced with **named volumes**. Restore data from migration archives into these volumes **before first start**.
- ClearML Serving uses image tags **1.3.1**, matching deployed K8s rather than the separately downloaded 1.3.2; URLs and secrets are environment configurable. `CLEARML_SERVING_TASK_ID` MUST refer to an existing serving task in restored ClearML state; *not* guessed or generated.
- Jenkins uses `docker.io/jenkins/jenkins:2.568.3-jdk21` and a named `jenkins_home` volume. Original K8s controller used a config-reload sidecar; that sidecar is not copied to standalone Docker. Jenkins pipelines that use Kubernetes Jobs and agents **cannot operate purely inside Docker Compose without separately configuring a usable Kubernetes cluster and credentials**. Controller UI alone is not equivalent to the original CI/CD system.
- UI API uses `sentinel-worker:compose-candidate`, not `sentinel-api:compose-candidate`, so its managed Producer has `/app/conf` (copied by `Dockerfile.worker`). No Worker code has been modified.
- `train` and `validator` are `profiles: [jobs]`, not long-running services. These Dockerfiles still need build validation; training may use dataset paths or credentials not provisioned here.
- Inference predictions still depend on restoring the model, serving task, correct canary endpoint and artifact URLs. Test `/live` is NOT proof of model readiness.
- The base version has Loki but lacks Docker log forwarding. **Loki ingestion is not implemented by this candidate**. Kubernetes Promtail config does not apply as-is to Docker. Do not mount the Docker socket into a logger without assessing its privilege.
- Alertmanager-to-Jenkins triggering is intentionally disabled in `infra/compose/alertmanager.yml` until webhook credentials and security are configured.

## Safe static review (original GCP workstation)

Upload this ZIP via Workstations Explorer and extract into `~/sentinel` using `unzip -n` (does not overwrite preexisting files). The package includes base overlay assets as well as the full candidate. **Do not run `up` on the original workstation**: the original ClearML Server and Minikube services already use some of these ports.

```bash
cd ~/sentinel
unzip -n ~/sentinel-compose-full-candidate-3781297.zip

docker compose \
  --env-file .env.compose.full.example \
  -f compose.full.candidate.yaml config --quiet

docker compose \
  --env-file .env.compose.full.example \
  -f compose.full.candidate.yaml config --services
```

These commands only parse configuration and do not start containers.

## Requirements on the NEW machine, before runtime

1. Verify Ubuntu target and Docker, load image tar archives and restore data and secrets from the encrypted migration bundles. The images available from the image tar should be matched against Compose refs; some `latest` tags are not immutable.
2. Restore ClearML Server MongoDB, Elasticsearch (logical export is **not** a native snapshot), fileserver and storage, Jenkins Home+master key, Sentinel PostgreSQL, and other databases and volumes consistently before first boot. The previous live archives are not necessarily application-consistent. Preserve original machine until success.
3. Make a private `.env` containing strong, real secret values. `CLEARML_SERVING_TASK_ID` must correspond to the recovered serving task. Confirm model assets and URLs accessible *from within* containers, not only on the host.
4. Review target host ports and disk. The example values are suitable for static checks only, with `CHANGE_ME` placeholders; never run live with those placeholders. ClearML webserver and Jenkins bind to host 127.0.0.1 for protection.
5. Air-gapped `docker compose up -d --build` **is not yet certified**. Existing Dockerfiles invoke uv/npm/APT at image build time; source migration images can be loaded, but `--build` may still demand local wheelhouse/npm registry/apt packages. Avoid any offline guarantee until this is actually verified.
6. Jenkins jobs that create Kubernetes-native Helm Jobs will require a Kubernetes cluster even if all other Docker Compose services are up. This is an architectural gap to fix for the user's final one-command goal.

## Future command after validation (NOT to be run now)

```bash
docker compose --env-file .env -f compose.full.candidate.yaml up -d --build
```

**Do not replace the existing `docker-compose.yaml` with this candidate.** Only after runtime verification should the new project release make `compose.yaml` the default and support `docker compose up -d --build` as requested. No Dockerfiles or Worker source files were changed in this package.
