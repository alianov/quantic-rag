from pathlib import Path
import difflib
import hashlib
import json
import shutil
import subprocess

snapshot = Path('/private/tmp/quantic-single-section-snapshot-v2')
root = Path('/private/tmp/quantic-single-section-parent-proofs-v2')
root.mkdir(exist_ok=True)
workspace = root / 'workspace'
shutil.copytree(snapshot, workspace, dirs_exist_ok=True)
original = (snapshot / 'quantic/agent.py').read_text()
guard = 'not isinstance(ids, list) or len(ids) != 1'
insertion = '            if (' + guard
cases = [('clean', original)]
cases += [
    ('accept-multiple', original.replace(guard, 'not isinstance(ids, list) or not ids')),
    ('truncate-before-guard', original.replace(insertion, '            if isinstance(ids, list): ids = ids[:1]\n' + insertion)),
    ('dedupe-before-guard', original.replace(insertion, '            if isinstance(ids, list): ids = list(dict.fromkeys(ids))\n' + insertion)),
    ('wrong-single-count', original.replace('len(ids) != 1', 'len(ids) != 2')),
    ('schema-empty-allowed', original.replace('"minItems": 1', '"minItems": 0')),
    ('schema-multiple-allowed', original.replace('"maxItems": 1', '"maxItems": 2')),
]
tests = [
    'test_agent.AgentTests.test_checked_claim_renderer_keeps_citations_on_policy_and_attributes_every_record',
    'test_agent.AgentTests.test_checked_claim_requires_one_source_before_deduplication_or_truncation',
    'test_vertex.VertexSettingsTests.test_native_checker_schema_keeps_tools_off_and_original_generation_unchanged',
]
runner = '''import hashlib,pathlib,sys,unittest
assert hashlib.sha256(pathlib.Path('quantic/agent.py').read_bytes()).hexdigest()==sys.argv[1]
result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(sys.argv[2:]))
sys.exit(not result.wasSuccessful())
'''
records = []
for name, source in cases:
    compile(source, 'quantic/agent.py', 'exec')
    if name != 'clean': assert source != original
    (workspace / 'quantic/agent.py').write_text(source)
    digest = hashlib.sha256(source.encode()).hexdigest()
    command = ['docker', 'run', '--rm', '--read-only', '--network', 'none', '--cap-drop', 'ALL',
               '--security-opt', 'no-new-privileges:true', '--tmpfs', '/tmp:mode=1777,size=128m,exec',
               '-e', 'PYTHONPATH=/workspace:/workspace/tests', '-v', str(workspace)+':/workspace:ro',
               '-w', '/workspace', 'quantic-rag-app:review', 'python', '-c', runner, digest, *tests]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    log = result.stdout + result.stderr
    (root / (name+'.log')).write_text(log)
    assert result.returncode == (0 if name == 'clean' else 1), (name, log)
    if name != 'clean':
        assert 'FAIL:' in log and 'FAILED (' in log, (name, log)
        (root / (name+'.diff')).write_text(''.join(difflib.unified_diff(original.splitlines(True),
            source.splitlines(True), fromfile='quantic/agent.py', tofile='quantic/agent.py')))
    records.append({'case': name, 'source_sha256': digest, 'returncode': result.returncode,
                    'outcome': 'clean_pass' if name == 'clean' else 'project_assertion_detected'})
    print(name, result.returncode, flush=True)
(workspace / 'quantic/agent.py').write_text(original)
assert (snapshot / 'quantic/agent.py').read_text() == original
(root / 'proof.json').write_text(json.dumps({'provider_calls': 0, 'database_calls': 0,
    'source_edits': 0, 'tests': tests, 'cases': records}, indent=2)+'\n')
