# AMD Strix Halo Llama.cpp Toolboxes

Pre-built `llama.cpp` containers for running LLMs with Vulkan or ROCm acceleration on **AMD Ryzen AI Max “Strix Halo”** integrated GPUs (`gfx1151`).

> [!IMPORTANT]
> This repository is part of the **[Strix Halo AI Toolboxes](https://strix-halo-toolboxes.com/)** project. Follow the central guide for the recommended host setup, including unified-memory allocation and OS-specific configuration.

## Recommended setup: AI Toolbox Cockpit

[AI Toolbox Cockpit](https://github.com/kyuz0/ai-toolbox-cockpit) is the preferred way to install, launch, and update these toolboxes. It provides tested, pre-configured profiles; supports Toolbx and Distrobox; and can run supported servers directly with Podman or Docker, so Toolbx is not required.

```bash
pipx install git+https://github.com/kyuz0/ai-toolbox-cockpit.git
ai-toolbox-cockpit
```

The repository's [`refresh-toolboxes.sh`](refresh-toolboxes.sh) remains available for manual Toolbx and Distrobox refreshes. The Cockpit is recommended for normal installation and updates.

For automatic Framework cooling and TuneD profile switching, see the [GPU workload watcher](systemd/gpu-workload-watch/README.md). It detects llama.cpp, DS4, hipfire, vLLM, and the Halogen Flash API server, including containerized processes.

### Strix Halo Engine Lab

[Pull and run the hardware-tested profiles](docs/STRIX_HALO_ENGINE_LAB.md) for DeepSeek V4.1 Flash 1017 with adaptive DSpark on a Gorgon USB4 pair and Qwen3.8 Flash Next with distillG MTP on one Gorgon. AI Toolbox Cockpit installs the published image and provides pinned model downloads, native preparation, context and speculative-decoding controls.

The [ROCm 10.1 recipe](toolboxes/Dockerfile.rocm-10.1-strix-engine-lab) pins engine `87699d4`, Trellis `a34516bf` and the DeepSeek raw-HTTP fixed-output patch. The guide identifies the tested immutable image and exact model assets.

### ❤️ Support

This is a hobby project maintained in my spare time. If you find these toolboxes and tutorials useful, you can **[buy me a coffee](https://buymeacoffee.com/dcapitella)** to support the work! ☕

## 📺 Video Demo

[![Watch the YouTube Video](https://img.youtube.com/vi/wCBLMXgk3No/maxresdefault.jpg)](https://youtu.be/wCBLMXgk3No)

## Table of Contents

- [Supported Toolboxes](#supported-toolboxes)
- [Radiance ROCm 10.1 toolbox](#radiance-rocm-101-toolbox)
- [Temporary llama.cpp ROCm inference workaround](#temporary-llamacpp-rocm-inference-workaround)
- [Manual container setup](#manual-container-setup)
- [Legacy Benchmark Archive](#legacy-benchmark-archive)
- [Memory Planning and VRAM Estimator](#memory-planning-and-vram-estimator)
- [Building Locally](#building-locally)
- [Distributed Inference](#distributed-inference)
- [More Documentation](#more-documentation)
- [References](#references)


## Supported Toolboxes

> [!WARNING]
> **Deprecation Notice for `-mtp` toolboxes**: MTP support was recently merged into the main branch of `llama.cpp`. It is now available with all updates in the standard toolboxes. Please do **not** use the deprecated `-mtp` toolboxes.

You can check the containers on DockerHub: [kyuz0/amd-strix-halo-toolboxes](https://hub.docker.com/r/kyuz0/amd-strix-halo-toolboxes/tags).

### Stable Toolboxes

These are stable, tested containers that are automatically rebuilt whenever the `llama.cpp` master branch is updated.

| Container Tag | Backend/Stack | Purpose / Notes |
| :--- | :--- | :--- |
| `vulkan-radv` | Vulkan (Mesa RADV) | Most stable and compatible. Recommended for most users and all models. |
| `rocm-10.0` | ROCm 10.0 (Fedora 44) | Latest stable ROCm Core SDK build, using AMD's supported gfx1151 package set. |

### Experimental / Custom Toolboxes

The standalone Loom image is `docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0-loom`. It runs the official [Loom runtime](https://rocm.github.io/hrx-system/loom/) with Inkling 2 Mini Q4 XL/DSpark and Qwen4-35B-A3B Q4_K_M/MTP on gfx1151. It provides the native chat API and dashboard. The `poll-loom` workflow checks PyPI every four hours and rebuilds for a new `hrx-loom` release; recipe changes also trigger builds. Each build pins its release version and publishes rolling and timestamped image tags. Manual builds use the **Build & Publish Loom** workflow, with an optional exact `loom_version`.

Use AI Toolbox Cockpit's **Loom** backend to download the pinned model package and bind its target/drafter weights. The image also provides `loom-server --package /models/Inkling-2-Mini-Loom-53127fe1/package/model.json --context 1048576 --speculation dspark`. Mount your models directory at `/models`, pass `/dev/dri` and `/dev/kfd`, and publish port8000 to localhost. Use `--speculation disabled` for ordinary decoding; `--draft-tokens` overrides the package's draft depth. Context accepts any positive integer; the engine determines capacity. This profile covers text input. The separate `hrx-staging` image runs HRX-enabled llama.cpp.

For **Qwen4-35B-A3B**, select the pinned Qwen4 package in Cockpit. It includes the Q5_0 Engram table, MTP weights and BF16 image encoder. The native chat API accepts text and images. The current `188cdd6e` package uses Q8_0 MTP weights and a native 1M window. Its launcher options are `--model-name Qwen4-35B-A3B --preset chat --context 1048576 --speculation mtp --draft-tokens 2 --rows 4 --pool-backing elastic --active-completion --memory-bytes 83000000000`; use `--speculation disabled` for ordinary decoding.

These use nightly or custom backend stacks. Their rebuild policy is noted below.

| Container Tag | Backend/Stack | Purpose / Notes |
| :--- | :--- | :--- |
| `radiance-rocm-10.1` | Radiance + ROCm 10.1 | Native Qwen4 IQ8R-RTN with bundled DFlash2 on 128 GB gfx1151; manual stable-release build. |
| `rocm-10.0-maya` | Maya + ROCm 10.0 (Experimental) | GLM-5.3-Flash Maya-S24 with MTP and DeepSeek-V4.1-Flash-1017 Maya-S with DSpark on 128 GB Strix Halo. Tracks the latest stable Maya release, checked every four hours. |
| `rocm-10.0-gufo` | Gufo + ROCm 10.0 (Experimental) | Builds [Gufo upstream main](https://github.com/gufo-org/gufo/tree/main), including the merged [benchmark API changes](https://github.com/gufo-org/gufo/pull/286) and [opt-in server progress logging](https://github.com/gufo-org/gufo/pull/289). The previous fork image was validated on Qwen3.8 Flash Next UD-Q4_K_XL with shared-Q8 MTP, DeepSeek V4 Flash 0731 mixed IQ2/Q2/Q8 with DSpark, and Qwen3.8 27B UD-Q4_K_XL. Automatically rebuilt when upstream main changes; checked every four hours. Manual builds use workflow argument `rocm-10.0-gufo`. |
| `rocm-10.0-engramhalo` | ROCm 10.0 (Experimental) | ROCm 10.0 port of [`Aristo94/EngramHalo.cpp:strix-halo-qwen4exp`](https://github.com/Aristo94/EngramHalo.cpp/tree/strix-halo-qwen4exp), tuned for Qwen3.8-Flash-Next on Strix Halo with sparse QSA gather, SSD-backed engram loading, and a standalone MTP sidecar. The fork's published validation uses ROCm 7.14; this ROCm 10.0 image is experimental and manual-build only. Read the [required configuration and limitations](https://github.com/Aristo94/EngramHalo.cpp/blob/strix-halo-qwen4exp/docs/strix-halo/README.md) before use. |
| `rocm-10.0-strix-llama` | ROCm 10.0 (Experimental) | Builds [`halo-box/strix-llama.cpp:master`](https://github.com/halo-box/strix-llama.cpp) against a **retained-PM4 ROCr + HIP** runtime compiled from [`pwilkin/rocm-systems:ilintar-experiments`](https://github.com/pwilkin/rocm-systems/tree/ilintar-experiments). Measured on Qwen3.8-Flash-Next Q4_K_XL with Unsloth's shared Q8 MTP head: 1207 t/s prompt processing (`pp2048`, depth 0), 1055 t/s at depth 32k, 43.9 t/s decode. Automatically rebuilt by the `poll-strix-llama` workflow when the fork's `master` moves. It compiles the ROCm runtime, so it takes a few minutes more than other toolboxes to build. See [local build steps, the measured launch flags, and the bisection switches](docs/building.md#retained-pm4-strix-halo-build-rocm-100-strix-llama). |
| `vulkan-radv-performance` | Vulkan (Mesa RADV, Fedora 44) | Experimental build tracking [`Nathanw1014/llama.cpp:strix-halo-vulkan`](https://github.com/Nathanw1014/llama.cpp/tree/strix-halo-vulkan), with Strix Halo-focused flash-attention, KV-cache, lightning-indexer, and matrix/MoE performance work. Manual build only. |
| `rocm-10.0-rocmfpx` | ROCm 10.0 (Custom) | HIP-only `ROCmFPX/ROCmFPX` build for `gfx1151` with ROCmI4/W4A4 and ROCmFP3/FP4/FP6/FP8 weight formats, MTP speculative decoding, and agent-aware presets. Auto-built on upstream changes. |
| `vulkan-rocmfpx` | Vulkan (Custom) | Vulkan-only `ROCmFPX/ROCmFPX` build with ROCmFPX weight formats. No ROCm dependency. Auto-built on upstream changes. |
| `rocm-7.2.4-rdma-fix` | ROCm 7.2.4 (Custom) | Test build from `kyuz0/llama.cpp:fix/rpc-rdma-inline-fallback`, which retries RDMA QP creation without inline data. Manual build only. |
| `rocm-7.2.4-turboquant` | ROCm 7.2.4 (Custom) | Custom TurboQuant build for AMD Strix Halo. Manual build only. |
| `therock-nightly` | TheRock Nightly | Tracks the latest TheRock `gfx1151` nightly tarball from AMD's current `nightly.repo.amd.com` release stream using the [official release layout](https://github.com/ROCm/TheRock/blob/main/RELEASES.md). A dedicated poller auto-builds it when AMD publishes a new tarball. |
| `hrx-staging` | HRX (Experimental) | Builds AMD's [HRX-enabled llama.cpp staging tree](https://github.com/ROCm/ggml-staging-automation) with its pinned `hrx-system`, `llama.cpp`, and TheRock revisions. The upstream build bundles the runtime libraries, so the image needs no separate ROCm installation. Intended here for Strix Halo (`gfx1151`) on Linux; model coverage is still evolving. Manual build only. See [local build and validation steps](docs/building.md#experimental-hrx-toolbox). |

### Radiance ROCm 10.1 toolbox

The [Radiance recipe](toolboxes/Dockerfile.radiance-rocm-10.1) builds the native engine for gfx1151. Radiance 2.6.0 was tested on 128 GB Strix Halo with [Qwen4-35B-A3B IQ8R-RTN](https://huggingface.co/StillDeadcode/qwen4-35b-a3b-iq8r-rtn/tree/7e3f4bfd8a54687af4be6066ee30508b51b7e84b), including a sampled response, active DFlash2 and 1,048,320 input plus 256 output tokens. The 58.2 GB `.rad` file contains the model, n-gram table and drafter; GGUF files are not accepted by this engine.

Use one session and an 80 GiB GPU allocation for this model on 128 GB hosts. Save the following as `server.yaml`:

```yaml
server:
  host: 127.0.0.1
  port: 18949
cards: [0]
models:
  Qwen4-35B-A3B:
    model: /models/qwen4-35b-a3b-iq8r-df2.rad
    max-model-len: 1048576
    max-num-seqs: 1
    gpu-memory-mib: 81920
    kv-cache-dtype: bf16
    num-speculative-tokens: 7
    reasoning-effort: high
```

```sh
podman run --rm -it --network host \
  --device /dev/kfd --device /dev/dri --group-add keep-groups \
  --security-opt label=disable --security-opt seccomp=unconfined \
  -v /absolute/path/to/native-model-directory:/models:ro \
  -v "$PWD/server.yaml":/server.yaml:ro \
  docker.io/kyuz0/amd-strix-halo-toolboxes:radiance-rocm-10.1 \
  radiance --config /server.yaml
```

The API listens at `http://127.0.0.1:18949/v1`. Set `num-speculative-tokens: 0` to disable speculative decoding. The [publication workflow](.github/workflows/build-radiance.yml) accepts the latest stable release or an exact source commit and publishes both an immutable tag and the rolling channel.

### Maya ROCm 10.0 toolbox

The [Maya recipe](toolboxes/Dockerfile.rocm-10.0-maya) builds the native GLM and DeepSeek engines for gfx1151. The dedicated [release poller](.github/workflows/poll-maya.yml) follows the latest stable upstream release. Every build resolves and verifies an immutable source commit, checks CLI startup and dependencies, and publishes a timestamped image plus the experimental `rocm-10.0-maya` channel. `maya-version` prints the source and runtime provenance. CI startup checks do not replace GPU model qualification.

In AI Toolbox Cockpit, select **AMD Strix Halo → Maya**. In **Models**, select **GLM-5.3-Flash Maya-S24** (94.7 GB, MTP included) or **DeepSeek-V4.1-Flash-1017 Maya-S** (339.5 GB plus an 8 GB DSpark sidecar), download the pinned files, then select **Prepare for Maya**. Server Mode offers target-only generation or the model's native speculative mode, with one sequence and up to 68,096 context tokens. DeepSeek reads its Engram tables and nonresident experts from NVMe; the disk footprint is larger than the required physical memory.

For manual use, `maya-prepare --help` and `maya-serve --help` describe the same preparation and launch options. Mount the model directory at the same absolute path for both commands: generated packs refer to the original weights in place. Use the standard AMD `/dev/kfd` and `/dev/dri` device mounts, retained Podman groups and host IPC. The image has a normal shell entry and supports Toolbx/Distrobox installation.

### Gufo ROCm 10.0 toolbox

Gufo MP4 export uses Fedora’s OpenH264 encoder at a target bitrate of 12 Mbit/s. The image sets `GUFO_FFMPEG` to a wrapper that translates Gufo’s x264 options for this encoder.

[`toolboxes/Dockerfile.rocm-10.0-gufo`](toolboxes/Dockerfile.rocm-10.0-gufo) builds the standalone [Gufo](https://github.com/gufo-org/gufo) engine from upstream `main` against the gfx1151 ROCm 10.0 package set. The `poll-gufo` workflow checks upstream every four hours and rebuilds when its commit differs from the published image revision. Recipe and build-workflow changes also trigger a rebuild. Each build uses an exact upstream commit, records it in the image and binary, and checks version/help before publication. Manual builds select `rocm-10.0-gufo`. Use the optional `gufo_commit` input to select an exact upstream main commit. The Dockerfile defaults to reviewed upstream commit `425e3513cfe62d99646f0222c471b24506223505` for local builds. The published experimental channel is `docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0-gufo`.

```sh
podman pull docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0-gufo
podman run --rm -it --name gufo-server \
  --userns keep-id --security-opt label=disable \
  --device /dev/kfd --device /dev/dri --group-add keep-groups --ipc=host \
  -p 127.0.0.1:18080:18080 \
  -v /absolute/path/to/Qwen3.8-Flash-Next-GGUF:/models:ro \
  docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0-gufo \
  gufo serve --host 0.0.0.0 --port 18080 --sessions 1 llm \
  --model /models/UD-Q4_K_XL/Qwen3.8-Flash-Next-UD-Q4_K_XL-00001-of-00004.gguf \
  --context 133760 --max-tokens 8192 \
  --served-model-name Qwen3.8-Flash-Next-UD-Q4_K_XL
```

Add `--log-progress` to show prefill, decode, speed, and speculative-acceptance progress in the server output.
Point `--model` at the first shard; Gufo loads the remaining numbered shards.
Add `--speculative mtp --mtp-model /models/MTP/mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf` for the tested Flash Next MTP path.
DeepSeek uses its own `--dspark-model` sidecar flag. Keep these auxiliary GGUFs separate from the target weights.

The Gufo image builds XRT core, coreutil and the AMD XDNA userspace plugin from the pinned xdna-driver source and its XRT submodule.
A separate build stage compiles Gufo's NPU programs and Linux dispatch libraries from the same Gufo revision using IRON, Peano and XRT's `xclbinutil`.

For NPU speech, expose `/dev/accel/accel0` to the container, grant its user access to the device's render group, and run `gufo serve tts --model /models/VoiceDesign --npu`.
The host needs working IOMMU shared virtual addressing (SVA).
The Gufo process also needs sufficient locked memory for XRT buffer mappings; running as a rootless container, VoiceDesign 1.7B service synthesized successfully with an 8 GiB soft and hard memlock limit (`--ulimit memlock=8589934592:8589934592` in Podman).

This was tested with NPU runtime power control set to `on`.
Budget host memory for the NPU as well as the integrated GPU, which share system RAM; the numbers provided above are meant to be a reference point - your specific requirements may differ.

To qualify the NPU changes against an existing Gufo runtime, pass its immutable image reference as `GUFO_RUNTIME` and its full revision (from `gufo --version`) as `GUFO_COMMIT`.
The build verifies the revision before shipping the designs.
Omit `GUFO_RUNTIME` for a full source build.


> [!IMPORTANT]
> `rocm-10.0-engramhalo` is the exception to the usual Strix Halo `--load-mode none`
> guidance. Its SSD-resident engram profile requires `-lm mmap --lazy-mode on`;
> `--load-mode none` disables that path. With the external MTP
> sidecar, use one slot and at most `-c 163840` until the fork validates larger
> MTP contexts. AI Toolbox Cockpit includes this tested profile and its notes.

> Legacy images (`rocm-6.4.2`, `rocm-6.4.3`, `rocm-7.1.1`) are excluded from these lists.

The images include RDMA support for llama.cpp RPC. On Linux hosts with a
RoCEv2-capable NIC, llama.cpp automatically negotiates the RDMA transport when
available and otherwise falls back to TCP.

Toolbx and Distrobox expose host devices and inherit host resource limits. For RDMA, check access to `/dev/infiniband` and the locked memory limit (`ulimit -l`) inside the container. For direct Podman runs with RDMA, add `--device /dev/infiniband` and ensure the host user has the required group access and memlock allowance.

## Manual container setup

Follow the [host setup guide](https://strix-halo-toolboxes.com/#config) for firmware, unified memory and GPU access. For the driver’s shared memory limit, see [AMD’s TTM instructions](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/install/installryz/native_linux/install-ryzen.html#configure-shared-memory). The `amd-ttm` utility reports the current limit. Choose a value that leaves enough RAM for the OS and other applications. Verify the memory reported by `llama-cli --list-devices` after rebooting.

### 1. Create and enter a container

Choose one backend. Toolbx uses the host device tree directly.

```sh
toolbox create --image docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0 llama-rocm-10.0
toolbox enter llama-rocm-10.0
```

For Vulkan RADV, use the following commands instead.

```sh
toolbox create --image docker.io/kyuz0/amd-strix-halo-toolboxes:vulkan-radv llama-vulkan-radv
toolbox enter llama-vulkan-radv
```

On Ubuntu or Debian with Distrobox and Podman, run these commands on the host.

```sh
export DBX_CONTAINER_MANAGER=podman
distrobox create --name llama-rocm-10.0 --image docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0
distrobox enter llama-rocm-10.0
```

For a standalone server, see [Docker Compose](docs/docker-compose-how-to.md) or [rootless Podman](#rootless-podman).

The RADV image includes FFmpeg and ffprobe for video uploads.

### 2. Check GPU Access
Inside the toolbox:

```sh
llama-cli --list-devices
```

On Strix Halo, check that ROCm detects `gfx1151` or the expected Radeon device. A stale `HSA_OVERRIDE_GFX_VERSION` in your host shell can cause Distrobox to report another architecture. Remove an obsolete override from your shell startup files, run `unset HSA_OVERRIDE_GFX_VERSION` on the host and re-enter the container.

### 3. Download a model on the host

Open a second terminal **on the host** and run the following commands from your home directory. Toolbx and Distrobox share this directory. Install the Hugging Face CLI with `pipx install huggingface_hub` if `hf` is missing. Run `pipx ensurepath` and open a new terminal if needed. Use `hf auth login` for gated models.

For example, download both BF16 shards of Qwen3 Coder 30B.

```bash
HF_XET_HIGH_PERFORMANCE=1 hf download unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF \
  BF16/Qwen3-Coder-30B-A3B-Instruct-BF16-00001-of-00002.gguf \
  --local-dir models/qwen3-coder-30B-A3B/

HF_XET_HIGH_PERFORMANCE=1 hf download unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF \
  BF16/Qwen3-Coder-30B-A3B-Instruct-BF16-00002-of-00002.gguf \
  --local-dir models/qwen3-coder-30B-A3B/
```

For conversion from Hugging Face weights, use a host checkout of [llama.cpp](https://github.com/ggml-org/llama.cpp) and a separate Python environment. From that checkout, install the converter’s matching dependencies.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements/requirements-convert_hf_to_gguf.txt
.venv/bin/python convert_hf_to_gguf.py --help
```

### 4. Run inference

Return to the container terminal and run `cd ~` so the model paths match the host downloads.

> ⚠️ **IMPORTANT**: Always use **flash attention** (`-fa 1`) and **resident loading** (`--load-mode none`) on Strix Halo to avoid crashes/slowdowns.

**Server Mode (API):**
```sh
llama-server -m models/qwen3-coder-30B-A3B/BF16/Qwen3-Coder-30B-A3B-Instruct-BF16-00001-of-00002.gguf \
  -c 8192 -ngl 999 -fa 1 --load-mode none
```

**Router Mode:**
> Uses [`models.ini`](docs/models.ini.example) preset configuration for multi-model routing.
```sh
llama-server --models-preset models.ini --host 0.0.0.0 --port 8080 --models-max 1 --parallel 1
```

**CLI Mode:**
```sh
llama-cli --load-mode none -ngl 999 -fa 1 \
  -m models/qwen3-coder-30B-A3B/BF16/Qwen3-Coder-30B-A3B-Instruct-BF16-00001-of-00002.gguf \
  -p "Write a Strix Halo toolkit haiku."
```

### 5. Manual updates

Stop active workloads and save changes stored only inside the container. Run the script from the repository on the host. It uses Distrobox with Podman on Ubuntu, Debian and Debian derivatives, and Toolbx elsewhere. It pulls first and restores the previous container name if creation fails. A successful replacement discards the old container’s writable layer.

```bash
./refresh-toolboxes.sh llama-rocm-10.0
```

Use `all` to create or replace **every** listed toolbox, including experimental images.

### Rootless Podman

With Podman and crun, `--group-add keep-groups` keeps your host GPU permissions. Check access from the host with either command.

```sh
podman run --rm --device /dev/dri --device /dev/kfd --group-add keep-groups docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0 llama-cli --list-devices
podman run --rm --device /dev/dri --group-add keep-groups docker.io/kyuz0/amd-strix-halo-toolboxes:vulkan-radv llama-cli --list-devices
```

Replace `MODEL.gguf` with a filename under `~/models`. Use the first shard for a split model.

```sh
podman run --rm --device /dev/dri --device /dev/kfd --group-add keep-groups \
  -v "$HOME/models:/models:ro" -p 127.0.0.1:8080:8080 \
  docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-10.0 \
  llama-server --host 0.0.0.0 --port 8080 -m /models/MODEL.gguf \
  -c 8192 -ngl 999 -fa 1 --load-mode none
```

For RADV, use the `vulkan-radv` tag and omit `--device /dev/kfd`. On SELinux hosts, use `:ro,z` only for a dedicated model directory that can be relabelled for shared container access.

## Legacy Benchmark Archive

Maintenance of [the original benchmark runner](benchmark/run_benchmarks.sh) has ended. Its source and historical outputs remain available for reference.

The benchmark results in this repository are legacy and are no longer updated. For recent benchmarks, improved methodology, and interactive benchmark curves, visit [local-llm-benchmarks.dev](https://local-llm-benchmarks.dev/).

The previous results remain available as an archive in the [interactive viewer](https://kyuz0.github.io/amd-strix-halo-toolboxes/) and its [toolbox comparison](https://kyuz0.github.io/amd-strix-halo-toolboxes/toolbox-performance.html).

Historical benchmark logs are retained in the repository.

## Memory Planning and VRAM Estimator

Strix Halo uses unified memory. To estimate VRAM requirements for models (including context overhead), use the included tool:

```bash
gguf-vram-estimator.py models/my-model.gguf --contexts 32768
```
See [docs/vram-estimator.md](docs/vram-estimator.md) for details.

## Building Locally

You can build the containers yourself to customize packages or llama.cpp versions.
Instructions: [docs/building.md](docs/building.md).



## Distributed Inference

Run models across a cluster of Strix Halo machines using `run_distributed_llama.py`.
1.  Setup SSH keys between nodes.
2.  Run `python3 run_distributed_llama.py` on the main node.
3.  Follow the TUI to launch the cluster.

## More Documentation

*   [Legacy benchmark archive](https://kyuz0.github.io/amd-strix-halo-toolboxes/)
*   [docs/vram-estimator.md](docs/vram-estimator.md)
*   [docs/building.md](docs/building.md)
*   [docs/troubleshooting-firmware.md](docs/troubleshooting-firmware.md)

## References

*   [Strix Halo Home Lab (deseven)](https://strixhalo-homelab.d7.wtf/)
*   [Strix Halo Testing Builds (lhl)](https://github.com/lhl/strix-halo-testing/tree/main)
*   [AMD ROCm 7.14 installation guide](https://rocm.docs.amd.com/en/docs-7.14.0/install/rocm.html)

## License

The project’s original code, documentation and benchmark data are available under the [Apache License 2.0](LICENSE) to the extent the project has the rights to license them. Third-party material, including upstream software, model weights and bundled dependencies, remains subject to its own terms.

When reusing benchmark results, please cite this repository and identify the source files or commit so readers can trace the measurements.
