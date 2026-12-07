#!/usr/bin/env bash
# Execute inside the pinned ROCm10.1 SDK container on an assigned host.
set -euo pipefail
cd /work
# Original serving controls are not set here; native launch resolves model defaults.
# Source archives are staged from the pinned engine/Trellis checkouts; the reviewed patch is applied before this build.
mkdir -p receipts
rpm -qa --qf '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}\n' | sort > receipts/sdk-packages.txt
hipconfig --version
cmake --version
c++ --version
hip_compiler=/opt/rocm/core-10.1/lib/llvm/bin/clang++
cmake -S trellis -B trellis/build-qualification-v03 -G Ninja \
 -DCMAKE_BUILD_TYPE=Release -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
 -DSTRIX_TRELLIS_ENABLE_HIP=ON -DSTRIX_TRELLIS_ENABLE_EXPERIMENTAL_TP=ON \
 -DSTRIX_TRELLIS_BUILD_TESTING=OFF -DCMAKE_HIP_COMPILER="$hip_compiler" \
 -DCMAKE_HIP_COMPILER_ROCM_ROOT=/opt/rocm/core-10.1 \
 -DCMAKE_PREFIX_PATH=/opt/rocm/core-10.1 -DCMAKE_HIP_ARCHITECTURES=gfx1151
cmake --build trellis/build-qualification-v03 --parallel "${BUILD_JOBS:-12}" --target strix_trellis
cmake -S source -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DCMAKE_CXX_FLAGS='-include format' -DCMAKE_HIP_COMPILER="$hip_compiler" \
 -DCMAKE_HIP_COMPILER_ROCM_ROOT=/opt/rocm/core-10.1 \
 -DCMAKE_PREFIX_PATH=/opt/rocm/core-10.1 -DCMAKE_HIP_ARCHITECTURES=gfx1151 \
 -DCMAKE_HIP_FLAGS= -DSTRIX_HIP_ARCHS=gfx1151 -DSTRIX_ENABLE_HIP_RUNTIME=ON \
 -DSTRIX_USE_OPENSSL_SHA256=ON -DSTRIX_FAMILY_DEEPSEEK41=ON \
 -DSTRIX_ENABLE_EXPERIMENTAL_Q4K_A8_RUNTIME=ON \
 -DSTRIX_FAMILY_QWEN35=OFF -DSTRIX_FAMILY_QWEN35_HIP=OFF \
 -DSTRIX_FAMILY_MINIMAX=OFF -DSTRIX_FAMILY_H3=OFF -DSTRIX_FAMILY_GEMMA4=OFF \
 -DSTRIX_LEGACY_MAINS=OFF -DSTRIX_FAMILY_GLM5=ON \
 -DSTRIX_DS41_TRELLIS=ON -DSTRIX_DS41_TRELLIS_API=dense_r1 \
 -DSTRIX_DS41_TRELLIS_LIBRARY=/work/trellis/build-qualification-v03/libstrix_trellis.a \
 -DSTRIX_DS41_TRELLIS_INCLUDE_DIR=/work/trellis/include \
 -DSTRIX_GLM5_TRELLIS_DIR=/work/trellis -DBUILD_TESTING=OFF \
 -DSTRIX_SOURCE_GIT_SHA=87699d4c080f4fd14135fc288a9c8705bf990c28
cmake --build build --parallel "${BUILD_JOBS:-12}" --target \
 strix strix-serve strix-hip-decode-token strix-deepseek41-serve strix-deepseek41-rank \
 strix-deepseek41-prefill strix-deepseek41-batch strix-deepseek41-dspark-rank \
 strix-glm5-rank strix-glm5-serve strix-tokenize strix-inspect-gguf \
 strix-model-manifest strix-deepseek41-inspect strix-deepseek41-model-describe \
 strix-ds41-prepare-load strix-dist-host-exchange-bench
printf 'Named-family binaries compiled; GPU inference and toolbox qualification remain.\n'
