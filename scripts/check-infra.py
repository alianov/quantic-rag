#!/usr/bin/env python3
"""Check rendered service/secret boundaries without starting containers."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
expected = {
    'postgres': {'postgres_bootstrap_password'},
    'database_bootstrap': {'postgres_bootstrap_password', 'database_migrator_password', 'database_runtime_password'},
    'migrate': {'database_migrator_password'},
    'ingest': {'database_runtime_password', 'gemini_api_key'},
    'app': {'database_runtime_password', 'gemini_api_key'},
    'edge': set(),
}
with tempfile.TemporaryDirectory(prefix='quantic-infra-check-') as directory:
    all_secrets = set().union(*expected.values())
    for name in all_secrets:
        (Path(directory) / name).write_text('test-only-password\n')
    config = json.loads(subprocess.check_output(
        ['docker', 'compose', '--profile', '*', '-f', str(root / 'compose.yaml'), 'config', '--format', 'json'],
        env={**os.environ, 'QUANTIC_SECRET_DIR': directory}, text=True,
    ))
    assert set(config['services']) == set(expected), 'Unexpected service'
    for name, allowed in expected.items():
        service = config['services'][name]
        assert {secret['source'] for secret in service.get('secrets', [])} == allowed, name
        assert service['read_only'] and service['cap_drop'] == ['ALL'], name
        networks = {'app_egress'} if name == 'edge' else {'vector_db', 'app_egress'} if name in {'app', 'ingest'} else {'vector_db'}
        assert set(service['networks']) == networks, name
        ports = service.get('ports', [])
        if name == 'app':
            assert len(ports) == 1 and ports[0]['host_ip'] == '127.0.0.1' and ports[0]['target'] == 8041
        elif name == 'edge':
            assert {port['target'] for port in ports} == {80, 443}
        else:
            assert not ports, f'Published private service port: {name}'
        for mount in service.get('volumes', []):
            if mount['type'] == 'bind':
                assert mount['read_only'], name
                assert mount['source'] in {str(root / 'docker/postgres/provision.sh'), str(root / 'infra/Caddyfile')}, name
    assert config['networks']['vector_db']['internal']
    assert set(config['secrets']) == all_secrets
    for name, secret in config['secrets'].items():
        assert secret['file'] == str(Path(directory) / name)
subprocess.run(['bash', '-n', str(root / 'docker/postgres/provision.sh')], check=True)
print('Container secret scopes, network boundaries, port bindings, and shell syntax passed.')
