#!/usr/bin/env bash

set -eo pipefail

# List of all known toolboxes and their configurations
declare -A TOOLBOXES

TOOLBOXES["llama-vulkan-radv"]="docker.io/kyuz0/amd-strix-halo-toolboxes:vulkan-radv"
TOOLBOXES["llama-vulkan-radv-performance"]="docker.io/kyuz0/amd-strix-halo-toolboxes:vulkan-radv-performance"
TOOLBOXES["llama-rocm-10.0"]="docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0"
TOOLBOXES["gufo-rocm-10.0"]="docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0-gufo"
TOOLBOXES["llama-rocm-10.0-engramhalo"]="docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0-engramhalo"
TOOLBOXES["llama-rocm-10.0-strix-llama"]="docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0-strix-llama"
TOOLBOXES["llama-rocm-7.2.4-rdma-fix"]="docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-7.2.4-rdma-fix"
TOOLBOXES["llama-rocm-7.2.4-turboquant"]="docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-7.2.4-turboquant"
TOOLBOXES["llama-rocm-10.0-rocmfpx"]="docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0-rocmfpx"
TOOLBOXES["llama-vulkan-rocmfpx"]="docker.io/kyuz0/amd-strix-halo-toolboxes:vulkan-rocmfpx"
TOOLBOXES["llama-therock-nightly"]="docker.io/kyuz0/amd-strix-halo-toolboxes:therock-nightly"

function usage() {
  echo "Usage: $0 [all|toolbox-name1 toolbox-name2 ...]"
  echo "Available toolboxes:"
  echo
  echo "Stable:"
  echo "  - llama-vulkan-radv"
  echo "  - llama-rocm-10.0"
  echo
  echo "Experimental / Custom:"
  echo "  - gufo-rocm-10.0"
  echo "  - llama-rocm-10.0-engramhalo"
  echo "  - llama-rocm-10.0-strix-llama"
  echo "  - llama-vulkan-radv-performance"
  echo "  - llama-rocm-7.2.4-rdma-fix"
  echo "  - llama-rocm-10.0-rocmfpx"
  echo "  - llama-vulkan-rocmfpx"
  echo "  - llama-rocm-7.2.4-turboquant"
  echo "  - llama-therock-nightly"
  exit 1
}

# Both managers expose the host /dev tree and inherit the host ulimits.
# Toolbx does not forward arbitrary trailing arguments to Podman.
TOOLBOX_CMD=toolbox
if [[ -f /etc/os-release ]]; then
  . /etc/os-release
  if [[ $ID == ubuntu || $ID == debian || " ${ID_LIKE:-} " == *" debian "* ]]; then
    TOOLBOX_CMD=distrobox
    export DBX_CONTAINER_MANAGER=podman
  fi
fi

# Check dependencies
DEPENDENCIES=("podman" "$TOOLBOX_CMD")
for cmd in "${DEPENDENCIES[@]}"; do
  if ! command -v "$cmd" > /dev/null; then
    if [ "$cmd" = "distrobox" ]; then
      echo "Error: 'distrobox' is not installed. Debian-based distributions (like Ubuntu) must use distrobox instead of toolbox." >&2
      echo "Please install distrobox (e.g., sudo apt install distrobox) and try again." >&2
    else
      echo "Error: '$cmd' is not installed." >&2
    fi
    exit 1
  fi
done

if [ "$#" -lt 1 ]; then
  usage
fi

# Determine which toolboxes to refresh
if [ "$1" = "all" ]; then
  SELECTED_TOOLBOXES=("${!TOOLBOXES[@]}")
else
  SELECTED_TOOLBOXES=()
  for arg in "$@"; do
    if [[ -v TOOLBOXES["$arg"] ]]; then
      SELECTED_TOOLBOXES+=("$arg")
    else
      echo "Error: Unknown toolbox '$arg'"
      usage
    fi
  done
fi

create_box() {
  if [[ $TOOLBOX_CMD == distrobox ]]; then
    distrobox create --yes --name "$1" --image "$2"
  else
    toolbox create --image "$2" "$1"
  fi
}

for name in "${SELECTED_TOOLBOXES[@]}"; do
  image=${TOOLBOXES[$name]}
  if [[ $name != *vulkan* && -n ${HSA_OVERRIDE_GFX_VERSION:-} ]]; then
    echo "Warning: HSA_OVERRIDE_GFX_VERSION is set. Check that the GPU reports gfx1151." >&2
  fi

  echo "Pulling $image before replacing $name"
  podman pull "$image"

  backup=
  if podman container exists "$name"; then
    # Never replace an unrelated container, including one owned by the other manager.
    owner=$(podman inspect --type container --format '
      {{- if eq (index .Config.Labels "manager") "distrobox" -}}
        distrobox
      {{- else if or (eq (index .Config.Labels "com.github.containers.toolbox") "true")
                     (eq (index .Config.Labels "com.github.debarshiray.toolbox") "true") -}}
        toolbox
      {{- end -}}' "$name")
    if [[ $owner != "$TOOLBOX_CMD" ]]; then
      echo "Refusing to replace $name. It is not managed by $TOOLBOX_CMD." >&2
      exit 1
    fi
    backup="$name.previous.$$"
    podman rename "$name" "$backup"
  elif [[ $? != 1 ]]; then
    echo "Could not check for $name" >&2
    exit 1
  fi

  if create_box "$name" "$image" && podman container exists "$name"; then
    if [[ -n $backup ]]; then
      podman rm -f "$backup"
    fi
    echo "$name refreshed"
  else
    echo "Creation failed for $name" >&2
    if [[ -n $backup ]]; then
      echo "Restoring $backup" >&2
      if podman container exists "$name"; then
        podman rename "$name" "$name.failed.$$"
      fi
      podman rename "$backup" "$name"
    fi
    exit 1
  fi
done
