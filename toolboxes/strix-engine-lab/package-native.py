#!/usr/bin/env python3
"""Stage only the named-model binaries inside the pinned SDK container."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess

work = Path('/work')
prefix = work / 'runtime-stage/usr/local'
assert not prefix.exists(), 'Refuse to replace an existing staged artifact'
names = '''strix strix-serve strix-hip-decode-token strix-deepseek41-serve strix-deepseek41-rank strix-deepseek41-prefill strix-deepseek41-batch strix-deepseek41-dspark-rank strix-glm5-rank strix-glm5-serve strix-tokenize strix-inspect-gguf strix-model-manifest strix-deepseek41-inspect strix-deepseek41-model-describe strix-ds41-prepare-load strix-dist-host-exchange-bench'''.split()
bindir = prefix / 'bin'
support = prefix / 'share/strix/support'
licenses = prefix / 'share/licenses/strix-engine-lab'
for directory in (bindir, support, licenses):
    directory.mkdir(parents=True)
manifest = []
for name in names:
    src = work / 'build' / name
    with src.open('rb') as stream:
        assert stream.read(4) == b'\x7fELF', name
    dst = bindir / name
    shutil.copy2(src, dst)
    manifest.append({'name': name, 'bytes': dst.stat().st_size, 'sha256': hashlib.file_digest(dst.open('rb'), 'sha256').hexdigest()})
(support / 'executables-qualified.txt').write_text('\n'.join(names) + '\n')
without_help = set()
for path in (work / 'build/packaging').glob('without-help-*.txt'):
    without_help.update(path.read_text().splitlines())
(support / 'without-help-qualified.txt').write_text('\n'.join(sorted(without_help.intersection(names))) + '\n')
shutil.copy2(work / 'source/packaging/smoke.sh', support / 'smoke.sh')
for relative in ('LICENSE', 'LICENSES', 'packaging/THIRD-PARTY.md'):
    src = work / 'source' / relative
    assert src.exists(), relative
    if src.is_dir():
        shutil.copytree(src, licenses / src.name)
    else:
        shutil.copy2(src, licenses / src.name)
shutil.copy2(work / 'trellis/LICENSE', licenses / 'trellis-LICENSE')
receipt = {'engine_commit': '83c6d0859b4bc5e167cf6e2d54d7952684c192dd', 'trellis_commit': 'a34516bf91b9c66166bf6d3678d10fc68d6c122c', 'build_base': os.environ.get('STRIX_BUILD_BASE', 'sdk-image:4621798ccd12f67dba9192fec5033b3a2fe9fb60f777da21445de7f6674253bc'), 'binaries': manifest, 'compiler_flags': '-include format; Release gfx1151; serving defaults resolved at launch', 'qualification': 'Native build only; runtime/GPU/model qualification separate'}
receipt['source_patch_sha256'] = hashlib.sha256((work/'ignore-eos.patch').read_bytes()).hexdigest()
receipt['gcc_manifest_value_init_patch_sha256'] = hashlib.sha256((work/'gcc-manifest-value-init.patch').read_bytes()).hexdigest()
receipt['qfn_sibling_scratch_patch_sha256'] = hashlib.sha256((work/'qfn-sibling-scratch.patch').read_bytes()).hexdigest()
(support / 'build-provenance.json').write_text(json.dumps(receipt, indent=2) + '\n')
shutil.copy2(work / 'build/share/strix/build-info.json', support / 'build-info.json')
receipt['qwen_a8_runtime'] = next(line.split('=',1)[1] for line in (work/'build/CMakeCache.txt').read_text().splitlines() if line.startswith('STRIX_ENABLE_EXPERIMENTAL_Q4K_A8_RUNTIME:BOOL='))
(support / 'build-provenance.json').write_text(json.dumps(receipt, indent=2) + '\n')
shutil.copy2(work / 'receipts/sdk-packages.txt', support / 'sdk-packages.txt')
# The native CLI and bundle resolver require these published runtime data.
share = prefix/'share/strix'
shutil.copytree(work/'source/models', share/'models')
shutil.copytree(work/'source/recipes', share/'recipes')
shutil.copytree(work/'source/data/draft-vocab', share/'draft-vocab')
(share/'qwen').mkdir()
(share/'qwen/draft-vocab').symlink_to('../draft-vocab', target_is_directory=True)
shutil.copy2(work/'source/support/matrix.toml', support/'matrix.toml')
print(json.dumps(receipt, indent=2))
