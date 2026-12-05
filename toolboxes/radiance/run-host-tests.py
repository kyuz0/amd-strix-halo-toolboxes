"""Run the complete host suite; bound retries to two exact CPU timing guards."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

GUARDS = {
    'hostbench_test_perf': (
        'perf_media_ingress_base64_and_resize',
        'hostbench_test.cpp',
        'CHECK(t_rsz * 1e3 < (std::thread::hardware_concurrency() >= 4 ? 25.0 : 200.0))',
    ),
    'trigger_test': (
        'lazy_grammar_waiting_work_does_not_grow_with_the_reply',
        'trigger_test.cpp',
        'CHECK((double)last < (double)first * 1.25)',
    ),
}


def timing_only(failed, output):
    if not failed or not set(failed) <= GUARDS.keys():
        return False
    if re.search(r'Timeout|TIMEOUT|Exception|SegFault|SEGFAULT|Subprocess|AddressSanitizer|runtime error:', output):
        return False
    cases = re.findall(r'^\s*FAIL\s+(\S+)', output, re.M)
    expected_cases = {GUARDS[name][0] for name in failed}
    if set(cases) != expected_cases or len(cases) != len(failed):
        return False
    checks = re.findall(r'^\s*(/src/tests/[^\n]+:\d+: (?:CHECK|REQUIRE)[^\n]+)', output, re.M)
    if len(checks) != len(failed):
        return False
    expected = {(GUARDS[name][1], re.sub(r'\s+', '', GUARDS[name][2])) for name in failed}
    actual = set()
    for check in checks:
        match = re.fullmatch(r'/src/tests/([^:]+):\d+: (.+)', check)
        if not match:
            return False
        actual.add((match[1], re.sub(r'\s+', '', match[2])))
    return actual == expected


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--build', default='/build')
    p.add_argument('--jobs', type=int, required=True)
    p.add_argument('--timing-retries', type=int, default=0)
    p.add_argument('--receipt', required=True)
    a = p.parse_args()
    assert a.jobs > 0 and 0 <= a.timing_retries <= 2
    base = ['ctest', '--test-dir', a.build, '--output-on-failure', '-j', str(a.jobs)]
    command = base + ['-LE', 'gpu|oot|parity']
    receipt = {'cpu_budget_scale': os.environ.get('RAD_TEST_CPU_BUDGET_SCALE', '1'),
               'jobs': a.jobs, 'maximum_timing_retries': a.timing_retries, 'attempts': []}
    for attempt in range(a.timing_retries + 1):
        print('Host checks: ' + ' '.join(command), flush=True)
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = []
        for line in process.stdout:
            print(line, end='', flush=True)
            lines.append(line)
        code = process.wait()
        failed = []
        failed_path = Path(a.build) / 'Testing/Temporary/LastTestsFailed.log'
        if code and failed_path.exists():
            failed = [line.split(':', 1)[1] for line in failed_path.read_text().splitlines() if ':' in line]
        eligible = bool(code) and timing_only(failed, ''.join(lines))
        receipt['attempts'].append({'returncode': code, 'failed_tests': failed,
                                    'exact_known_timing_guards_only': eligible})
        Path(a.receipt).write_text(json.dumps(receipt, indent=2) + '\n')
        if code == 0:
            return 0
        if not eligible or attempt == a.timing_retries:
            return code
        print('Retrying only the failed tests after exact known CPU timing assertions; prior failure retained.', flush=True)
        command = base + ['--rerun-failed']
    raise AssertionError('unreachable')


if __name__ == '__main__':
    sys.exit(main())
