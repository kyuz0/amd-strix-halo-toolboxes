# Run llama-server with Docker Compose

Use the published images directly. Follow the [Strix Halo host guide](https://strix-halo-toolboxes.com/#config) first. ROCm needs access to `/dev/kfd` and `/dev/dri`. Vulkan RADV needs only `/dev/dri`.

## Prepare the host

Run these commands from a new project directory on Linux. Use a dedicated models directory. The server discovers GGUF files there and loads one model at a time. Put the shards of each split model together in its own subdirectory.

```sh
mkdir -p models
export RENDER_GID="$(getent group render | cut -d: -f3)"
export VIDEO_GID="$(getent group video | cut -d: -f3)"
```

For Docker Engine, save the following as `compose.yaml`. The two services share a local port, so select one at a time. The server is reachable only from the host.

```yaml
x-server: &server
  ports:
    - "127.0.0.1:8080:8080"
  volumes:
    - ./models:/models:ro
  group_add:
    - "${RENDER_GID:?Set RENDER_GID}"
    - "${VIDEO_GID:?Set VIDEO_GID}"
  command:
    - llama-server
    - --host
    - 0.0.0.0
    - --port
    - "8080"
    - --models-dir
    - /models
    - --models-max
    - "1"
    - -ngl
    - "999"
    - -fa
    - "1"
    - --load-mode
    - none

services:
  rocm:
    <<: *server
    profiles: [rocm]
    image: docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0
    devices:
      - /dev/dri:/dev/dri
      - /dev/kfd:/dev/kfd
  vulkan:
    <<: *server
    profiles: [vulkan]
    image: docker.io/kyuz0/amd-strix-halo-toolboxes:vulkan-radv
    devices:
      - /dev/dri:/dev/dri
```

On SELinux hosts, use `./models:/models:ro,z` if the dedicated directory needs a shared container label.

### Rootless Podman with crun

When Docker Compose connects to Podman’s rootless socket, replace the entire `group_add` block in `x-server` with the following lines. This [crun annotation](https://github.com/containers/crun/blob/main/crun.1.md) preserves the host user’s supplementary groups. Confirm your host user already has GPU access.

```yaml
  annotations:
    run.oci.keep_original_groups: "1"
```

You can also use the [direct Podman commands](../README.md#rootless-podman).

## Start and verify

Set `BACKEND=vulkan` for RADV or use ROCm below. Run the commands in the same shell as the group exports.

```sh
export BACKEND=rocm
docker compose --profile "$BACKEND" config
docker compose --profile "$BACKEND" pull
docker compose --profile "$BACKEND" up -d
docker compose --profile "$BACKEND" exec -T "$BACKEND" llama-cli --list-devices
docker compose --profile "$BACKEND" logs --tail 40
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/v1/models
```

Confirm that the device list includes your Radeon GPU. The health endpoint checks the server and can succeed even without GPU access. Open [the WebUI](http://127.0.0.1:8080/) and select a model. An empty model list means the router has no models to offer. Check the mount and restart the service after adding files.

Before switching backends, stop the selected service.

```sh
docker compose --profile "$BACKEND" down
```
