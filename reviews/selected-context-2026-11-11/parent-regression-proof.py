from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess

snapshot = Path('/private/tmp/quantic-selected-context-snapshot-v1')
qa = Path('/private/tmp/quantic-selected-context-qa')
root = Path('/private/tmp/quantic-selected-context-parent-proofs')
root.mkdir(exist_ok=True)
workspace = root / 'workspace'
shutil.copytree(snapshot, workspace, dirs_exist_ok=True)
original = (snapshot / 'quantic/agent.py').read_bytes()
cases = [(name, name, None) for name in ['advertisement', 'identity', 'budget']]
cases += [(name, mode, name + '.py') for name, mode in [
    ('advertisement-seed-shallow-copy', 'advertisement'),
    ('advertisement-native-17', 'advertisement'),
    ('identity-seed-always-overwrite', 'identity'),
    ('identity-seed-mutate-model-call', 'identity'),
    ('budget-seed-reset-on-omission', 'budget'),
    ('budget-seed-quota-gate', 'budget'),
    ('budget-seed-longer-deadline', 'budget'),
]]
records = []
for name, mode, mutation in cases:
    data = (qa / mutation).read_bytes() if mutation else original
    compile(data, 'quantic/agent.py', 'exec')
    (workspace / 'quantic/agent.py').write_bytes(data)
    env = dict(os.environ, QUANTIC_QA_LOG_DIR=str(root / 'logs' / name))
    result = subprocess.run(['python3', str(qa / 'docker_runner.py'), mode], cwd=workspace,
                            env=env, capture_output=True, text=True, timeout=25)
    output = result.stdout + result.stderr
    (root / (name + '.log')).write_text(output)
    expected = 1 if mutation else 0
    assert result.returncode == expected, (name, result.returncode, output)
    if mutation:
        assert 'FAILED (' in output and ('FAIL:' in output or 'ERROR:' in output), name
        shutil.copy2(qa / (name + '.diff'), root / (name + '.diff'))
    records.append({'case': name, 'mode': mode, 'returncode': result.returncode,
                    'source_sha256': hashlib.sha256(data).hexdigest(),
                    'outcome': 'project_tests_detect_mutation' if mutation else 'clean_tests_pass'})
    print(name, result.returncode, flush=True)
(workspace / 'quantic/agent.py').write_bytes(original)
assert (snapshot / 'quantic/agent.py').read_bytes() == original
(root / 'proof.json').write_text(json.dumps({'provider_calls': 0, 'database_calls': 0,
    'production_edits': 0, 'source_sha256': hashlib.sha256(original).hexdigest(),
    'records': records}, indent=2) + '\n')
