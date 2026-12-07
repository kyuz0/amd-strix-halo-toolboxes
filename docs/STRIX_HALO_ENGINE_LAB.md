# Strix Halo Engine Lab on gfx1151

This toolbox packages [Strix Halo Engine Lab at 87699d4](https://github.com/hyukudan/strix-halo-engine-lab/tree/87699d4c080f4fd14135fc288a9c8705bf990c28), Trellis a34516bf and ROCm Core 10.1. It provides native DeepSeek V4.1 Flash 1017 USB4 serving and Qwen3.8 Flash Next HTTP serving with distillG MTP. These profiles use the native engine's GGUF assets.

## Pull the toolbox

In [AI Toolbox Cockpit](https://github.com/kyuz0/ai-toolbox-cockpit), select **AMD Strix Halo**, then **Toolboxes → Strix Halo Engine Lab · ROCm 10.1**, select its row and use **Create / Update**. The catalogue pulls the published image.

The tested immutable image can also be pulled directly:

```bash
podman pull docker.io/kyuz0/amd-strix-halo-toolboxes@sha256:c1940034b13982827e4b19dfe5baf9b4478155d3270bcf2e8fc64852ea45ae9d
```

The image contains the native server entry points, model registry, drafter vocabulary and GGUF merge utility. Source, patch and binary identities are installed at `/usr/local/share/strix/support/build-provenance.json`.

## Tested profiles

| Model | Hardware | Context default and exercised requests |
| --- | --- | --- |
| DeepSeek V4.1 Flash 1017, FAST / adaptive DSpark | Two Gorgon systems, 192 GB each | 1048576 default; 1048320 input + 256 output. C1 curves with one and two USB4 cables; four concurrent 2048-input/256-output requests. |
| Qwen3.8 Flash Next, FAST / distillG MTP | One Gorgon system, 192 GB | 262144 default; full-window input tested with one generated token. The same server subsequently served four concurrent 2048-input/256-output requests with MTP. |

Context and request limits remain editable. Qwen's source serving default is 8192 and its upstream HTTP fidelity qualification covers that window. Leave headroom below 262144 when requesting longer Qwen replies.

## Host prerequisites for DeepSeek

DeepSeek uses two gfx1151 systems and the author's [USB4 stream driver](https://github.com/hyukudan/strix-halo-usb4-driver/tree/d5de947cb405d30db65f810c9248d825c1bcedc6). The host setup must provide `/dev/tbstream*` and a readable stream layout. Cockpit automatically reads `/run/usb4stream-layout.json`; enter another **USB4 stream layout** path if required. The container does not install host kernel modules.

Two physical USB4 cables provide two links with two stream devices per link. The engine discovers reciprocal peer streams and uses the active layout. Qwen HTTP serving uses one system and does not require USB4.

## DeepSeek model files

In **Models → Strix Halo Engine Lab**, choose **DeepSeek V4.1 Flash 1017**, set **Models directory**, then use **Download / Repair** on both nodes. Existing complete files can be selected through the per-model path controls. The curated bundle pins:

| Asset | Repository revision | Bytes per node |
| --- | --- | ---: |
| Q2 main | `hyukudan/deepseek-v4.1-flash-gguf-mirror@311b7b64963b8eaa38ef18800c62e8046fd44faf` |365713686528 |
| MXFP4 DSpark drafter | Same revision |7966294016 |
| Dense U6 and vocabulary | `hyukudan/DeepSeek-V4.1-Flash-1017-strix-dense-U6@289359b3992d3f7838c5c7cbde9390efa09fd870` |7607878302 |
| Trellis mixB | `hyukudan/DeepSeek-V4.1-Flash-1017-strix-trellis-EXL3@1cb035dd585e0b6d8b9838f6ebeee1d90c611745` |3995408544 |

The main has IQ2_XXS expert gate/up and Q2_K expert down tensors. The dense overlay and Trellis paths are separate assets. Keep their directory layouts and vocabulary files intact.

In **Server Mode → Strix Halo Engine Lab**, choose the model and toolbox on each node. Set **Pair role → Peer node** on one, then **API node** on the other. Use matching context and decoding choices. Leave **Concurrent requests** and **Draft tokens** blank for the engine's automatic settings; select **Speculative decoding → DSpark**. Start the peer first, then the API node. Stopping the API node drains both ranks.

Serving uses the published `strix-serve --model deepseek-v4.1-flash --profile fast` recipe, with cohort scheduling and automatic DSpark/vocabulary discovery. Cache, timeout and draft-window controls retain their native defaults.

## Qwen3.8 Flash Next files and MTP

Select **Qwen3.8 Flash Next** in Models, then **Download / Repair**. The target shards pin `hyukudan/Qwen3.8-Flash-Next-GGUF-mirror@b056e49fcdf2f3251f956c8a89512397e2d2470d` (111334654784B). The separate distillG Q8_0 bundle pins `hyukudan/Qwen3.8-Flash-Next-MTP-distillG-Q8_0@1233b2ca95ed5d6f927a3573c3ce5838e52a33c7` (2786577770B).

Use **Prepare GGUF / MTP** with the installed toolbox and a persistent **State directory**. Preparation merges the four source shards into the 111334654400 B canonical file and creates the startup seed/bundle. Existing canonical files are reused. Source shards are retained, so a fresh merge needs room for the canonical output as well as the downloads.

Select that model in Server Mode and use the same **State directory**. HTTP serving uses `strix serve --model qwen3.8-flash-next --profile fast` and calibrated distillG MTP. This documented launcher executes the native Qwen server. Seven is the candidate draft depth; accepted tokens vary by request. Leave **Concurrent requests** and **UMA budget** blank for native admission. Startup creates or reuses its context-specific calibration cache before opening the API.

Qwen's published native context is 262144; the upstream HTTP fidelity qualification is 8192. The 1M YaRN extension is CLI-only. At the default 262144-token context, automatic prefix caching is off: follow-up requests reprocess their earlier history. The native capabilities endpoint reports the effective cache policy. Image input is unavailable on this HTTP path.

## Fixed-output HTTP compatibility

The image includes the narrow DeepSeek raw-completions `ignore_eos` patch. An explicit boolean `ignore_eos:true` continues generation through EOS to `max_tokens`, an explicit text stop or cancellation. The default remains natural EOS. EOS IDs count toward usage while their markers stay out of visible text. This option belongs to DeepSeek raw `/v1/completions`; it does not change the recommended ordinary chat behavior or Qwen HTTP support.
