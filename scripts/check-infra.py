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
    'ingest': {'database_runtime_password'},
    'app': {'database_runtime_password'},
    'edge': set(),
}
with tempfile.TemporaryDirectory(prefix='quantic-infra-check-') as directory:
    all_secrets = set().union(*expected.values())
    for name in all_secrets:
        (Path(directory) / name).write_text('test-only-password\n')
    settings = {'QUANTIC_SECRET_DIR': directory, 'GOOGLE_CLOUD_PROJECT': 'test-gcp-project',
                'PUBLIC_ORIGIN': 'https://test.example.com', 'QUANTIC_POSTGRES_VOLUME': 'quantic-check-postgres'}
    env_file = Path(directory) / '.env'
    env_file.write_text(''.join(f'{key}={value}\n' for key, value in settings.items()))
    config = json.loads(subprocess.check_output(
        ['docker', 'compose', '--env-file', str(env_file), '--profile', '*', '-f', str(root / 'compose.yaml'),
         'config', '--format', 'json'],
        env={key: value for key, value in os.environ.items() if key not in settings}, text=True,
    ))
    assert set(config['services']) == set(expected), 'Unexpected service'
    for name, allowed in expected.items():
        service = config['services'][name]
        assert {secret['source'] for secret in service.get('secrets', [])} == allowed, name
        assert service['read_only'] and service['cap_drop'] == ['ALL'], name
        networks = ({'proxy', 'edge_egress'} if name == 'edge' else
                    {'vector_db', 'proxy', 'model_egress'} if name == 'app' else
                    {'vector_db', 'model_egress'} if name == 'ingest' else {'vector_db'})
        assert set(service['networks']) == networks, name
        egress = {network for network in networks if not config['networks'][network].get('internal', False)}
        assert egress == ({'edge_egress'} if name == 'edge' else
                          {'model_egress'} if name in {'app', 'ingest'} else set()), name
        if name in {'app', 'ingest'}:
            assert service['environment']['GOOGLE_CLOUD_PROJECT'] == 'test-gcp-project', name
        assert not any('KEY' in key or 'CREDENTIALS' in key for key in service.get('environment', {})), name
        ports = service.get('ports', [])
        if name == 'app':
            assert service['environment']['PUBLIC_ORIGIN'] == 'https://test.example.com'
            assert len(ports) == 1 and ports[0]['host_ip'] == '127.0.0.1' and ports[0]['target'] == 8041
        elif name == 'edge':
            assert service['environment']['PUBLIC_ORIGIN'] == 'https://test.example.com'
            assert {port['target'] for port in ports} == {80, 443}
        else:
            assert not ports, f'Published private service port: {name}'
        for mount in service.get('volumes', []):
            if mount['type'] == 'bind':
                assert mount['read_only'], name
                assert mount['source'] in {str(root / 'docker/postgres/provision.sh'), str(root / 'infra/Caddyfile')}, name
    assert config['volumes']['postgres_data']['name'] == 'quantic-check-postgres'
    assert config['services']['postgres']['build'] == config['services']['database_bootstrap']['build']
    assert config['services']['postgres']['image'] == config['services']['database_bootstrap']['image']
    assert config['networks']['vector_db']['internal']
    assert config['networks']['proxy']['internal']
    assert set(config['networks']) == {'vector_db', 'model_egress', 'proxy', 'edge_egress'}
    assert config['networks']['model_egress']['driver_opts']['com.docker.network.bridge.name'] == 'br-quantic-ai'
    assert set(config['secrets']) == all_secrets
    for name, secret in config['secrets'].items():
        assert secret['file'] == str(Path(directory) / name)
subprocess.run(['bash', '-n', str(root / 'docker/postgres/provision.sh')], check=True)
subprocess.run(['bash', '-n', str(root / 'infra/metadata-firewall.sh')], check=True)
subprocess.run(['bash', '-n', str(root / 'infra/startup.sh')], check=True)
print('Container secret scopes, metadata network route, port bindings, and shell syntax passed.')
