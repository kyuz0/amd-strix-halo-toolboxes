"""Give device-kernel replays their GPU label on every explicit HIP target."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def missing_gpu_labels(tests):
    result = []
    for test in tests:
        command = test.get('command') or []
        if not command or Path(command[0]).name != 'rad-kbench' or '--no-ref' not in command:
            continue
        labels = next((p['value'] for p in test.get('properties', []) if p['name'] == 'LABELS'), [])
        assert isinstance(labels, list), test['name']
        if 'gpu' not in labels:
            assert re.fullmatch(r'kbench(?:_moe|_model_[A-Za-z0-9_.-]+)?', test['name']), test['name']
            result.append((test['name'], list(labels) + ['gpu']))
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--build', default='/build')
    p.add_argument('--receipt', required=True)
    a = p.parse_args()
    root = Path(a.build)
    cache = (root / 'CMakeCache.txt').read_text()
    assert re.search(r'^RAD_WITH_HIP:[^=]+=ON$', cache, re.M), 'Explicit HIP build required'
    assert re.search(r'^RAD_GPU_TARGETS:[^=]+=.*gfx', cache, re.M), 'Named GPU target required'
    tests = json.loads(subprocess.check_output(['ctest', '--test-dir', str(root), '--show-only=json-v1'], text=True))['tests']
    changes = missing_gpu_labels(tests)
    if changes:
        generated = root / 'tests/CTestTestfile.cmake'
        assert generated.is_file(), generated
        with generated.open('a') as stream:
            stream.write('\n# Device-kernel replay labels for HIP architectures.\n')
            for name, labels in changes:
                assert all(re.fullmatch(r'[A-Za-z0-9_.-]+', label) for label in labels)
                stream.write(f'set_tests_properties({name} PROPERTIES LABELS "{";".join(labels)}")\n')
        verified = json.loads(subprocess.check_output(['ctest', '--test-dir', str(root), '--show-only=json-v1'], text=True))['tests']
        assert not missing_gpu_labels(verified), 'CTest did not apply the device labels'
    Path(a.receipt).write_text(json.dumps({'gpu_replays_reclassified': [name for name, _ in changes],
        'test_assertions_or_engine_source_changed': False,
        'reason': 'Non-reference kernel replays load device libraries; GPU access is required.'}, indent=2) + '\n')
    print(f'Classified {len(changes)} device-kernel replays as GPU tests; reference/host tests retained.', flush=True)


if __name__ == '__main__':
    main()
