# Sentinel source-only rebuild candidate

Source commit: 3781297
Build services (including optional jobs): 26
Unique images: 20
Third-party base wrappers: 15

This ZIP contains NO Docker image archives, Docker volumes, old Jenkins state,
database backups, virtualenv, node_modules, or real .env secrets.

## Fresh installation (ONLY when JFrog/internal dependency network is available)

1. Install Docker Engine + Compose on the target (not bundled here).
2. Copy `.env.example` to `.env` and set fresh credentials and all JFROG_* values.
3. All JFROG_IMAGE_* variables must identify mirrored products accessible from
   the target. The upstream image names/versions are in
   `docs/DOCKERFILE-IMAGE-MAP.tsv`.
4. Ensure the required Python lock artifacts, npm tarballs, system packages and
   each vendor base image are served by approved JFrog repos. The Python
   `uv.lock` and npm lockfile were NOT re-locked against JFrog during packaging.
5. Run: `docker compose config --quiet`
6. Run: `docker compose up -d --build`
7. Optional one-off jobs: `docker compose --profile jobs build train validator`.

### Known unresolved requirements

* The target must reach JFrog or have all required offline Docker bases and
  dependency artifacts preinstalled. With ZERO network and ZERO images,
  building containers from Dockerfiles is technically impossible.
* Vendor Dockerfiles are thin `FROM` wrappers. They are not full source builds
  of PostgreSQL, ClearML Server, Jenkins, etc.
* In the current Compose, Jenkins UI exists but original pipelines create
  Kubernetes-native jobs and will need porting before they work in Compose.
* Fresh ClearML Serving requires creation of a serving task, models, access
  keys, datasets and a working inference endpoint. Placeholder keys do not
  create these resources automatically.
* Loki ingestion from Docker containers is not yet configured.
* Python/uv, npm and APT/JFrog-only provenance has NOT been certified by a
  clean no-cache build or traffic audit. Existing Dockerfiles run apt-get.
* This candidate has been inspected statically only; it has not been
  verified with a clean-room full-stack build and runtime test.

Legacy `start-offline.sh`, `.offline-state-restored` and migration state do NOT
belong to this fresh-rebuild release. They are excluded.
