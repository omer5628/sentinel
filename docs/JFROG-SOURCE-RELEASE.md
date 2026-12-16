# Sentinel source-only JFrog configuration

This is a **fresh-install source archive**, not a restoration of the old
Kubernetes/Jenkins/ClearML environment. It includes **no Docker images**,
volumes, database snapshots, Jenkins home or existing credentials.

## What is known

JFrog Docker client UI (provided by the user):

- Docker registry login host: `mirror.artifactory.elta.iai`
- Docker repository key: `docker`
- Repository-path pull prefix: `mirror.artifactory.elta.iai/docker/<image>:<tag>`

The release `.env.example` includes **candidate** Docker image paths using
that prefix. **Availability, correct namespace, authorization and whether
GHCR images are mirrored are not verified.**

## What is still missing

Three keys intentionally remain empty unless supplied to the release script as
environment variables:

- `JFROG_UV_TOOL_IMAGE`: original upstream was
  `ghcr.io/astral-sh/uv:python3.10-alpine`. Confirm an internal mirrored tag.
- `JFROG_PYPI_INDEX_URL`: copy full HTTPS **simple index** URL from JFrog
  PyPI Set Me Up (do not guess the repository name).
- `JFROG_NPM_REGISTRY_URL`: copy full HTTPS registry URL from JFrog npm
  Set Me Up (do not guess the repository name).

All three must be accessible from the **new computer**. Provide authentication
outside the ZIP; keep `.env` private and out of version control.

## Fresh setup on the target

1. Install Docker Engine with the Compose plugin by your approved method.
2. Extract the ZIP and `cd sentinel`.
3. `cp .env.example .env && chmod 600 .env`.
4. Configure fresh passwords, ClearML IDs, all JFrog variables and registry
   authentication. Do not copy old environment credentials blindly.
5. `docker login mirror.artifactory.elta.iai` with a credential or token in your terminal.
6. `bash scripts/build_jfrog.sh --check` to validate settings without network.
7. `bash scripts/build_jfrog.sh --build` to build including the optional jobs.
8. `bash scripts/build_jfrog.sh --up` to start default services.

## Guardrails and unresolved runtime requirements

- Release Dockerfiles remove their public Docker `ARG` fallbacks.
- Python release builders first run `uv lock --refresh` with the **configured
  private default index**. Only then is `uv sync` executed. The packaged old
  `uv.lock` still contains public PyPI URLs and must not be used unmodified
  for an offline/JFrog-only build. The **effective relock result has not been
  tested** and may change dependencies or fail if packages are unavailable.
- Frontend builds set `npm_config_registry` and
  `npm_config_replace_registry_host=always` so original npmjs.org tarball
  entries should be redirected through JFrog. Verify with network logs.
- Source-tree Dockerfiles, Jenkinsfiles, Helm charts and other scripts may
  retain references to public registries. This script configures the
  Compose-based release path, not every legacy/alternate execution path.
- `apt-get purge` in Python runtime stages has not been tested on a clean base.
- Real application readiness requires creating new ClearML tasks, datasets,
  model IDs, Jenkins configuration, credentials and checking startup order.
  Existing Kubernetes Jenkinsfiles do not automatically work with Compose.
- Image paths here are **candidates**, not a guarantee that the JFrog repo
  proxies Docker Hub, GHCR and all vendor tags.
- No network request, image pull/build or fresh full-stack runtime test was
  done while preparing this source ZIP. This is **not** a JFrog-only build
  certification.
