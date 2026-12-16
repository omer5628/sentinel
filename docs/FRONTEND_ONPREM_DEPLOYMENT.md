# Sentinel frontend containerization — isolated test profile

This change adds only new files. It does not update Worker code, existing Helm values,
or any running Kubernetes resource. The new frontend workload is opt-in and is disabled
when `values-frontend-local.yaml` is omitted.

## Prerequisites

- The current `frontend/package.json` and `frontend/package-lock.json` are used as-is.
- Node/npm dependencies and Docker base images are available during the build stage.
- All required runtime images are preloaded into the isolated Minikube profile.
- The existing `sentinel-api` Service listens on the port specified by `api.service.port`.

## Build on a connected build machine

```bash
docker build --pull=false -f frontend/Dockerfile -t sentinel-frontend:offline-v1 ./frontend
```

The build may need npm registry access (npm ci) if dependencies are not cached.
**This does not prove an offline build.** The resulting runtime image contains only
Nginx and precompiled static assets; it does not run npm or Vite.

## Validate the Helm rendering without deployment

```bash
helm lint charts/sentinel \
  -f charts/sentinel/values-dev.yaml \
  -f charts/sentinel/values-offline-local.yaml \
  -f charts/sentinel/values-frontend-local.yaml

helm template sentinel-offline charts/sentinel \
  --namespace sentinel-offline-test \
  -f charts/sentinel/values-dev.yaml \
  -f charts/sentinel/values-offline-local.yaml \
  -f charts/sentinel/values-frontend-local.yaml > /tmp/sentinel-with-frontend.yaml
```

## Load locally, without changing the original Kubernetes profile

```bash
minikube -p sentinel-offline-e2e image load sentinel-frontend:offline-v1
minikube -p sentinel-offline-e2e image ls | grep sentinel-frontend
```

Do not deploy until the image has been loaded, existing values and rendered manifests
have been reviewed, and the target cluster/context is explicitly confirmed.

## Functional limitations still requiring work

- The existing `App.jsx` service shortcuts use `localhost:<port>` when not running
  behind the previous workstation proxy. These URLs point to the **browser user's**
  machine and must be replaced with configurable On-Premise URLs or suitable ingress
  routes before claiming the whole UI is production-ready.
- This image has not been built or run in an air-gapped cluster by the author of
  these files. Validate `/`, `/healthz`, `/api/status`, `/api/events`, and the labeling
  page against the real API after deploying to the isolated test cluster.
- ClearML Serving, Jenkins, frontend authentication, TLS, and Egress isolation are
  outside this frontend-only change.
- Base image tags are not immutable digests. Pin digests and supply image archives or
  a local registry for fully reproducible offline delivery.
