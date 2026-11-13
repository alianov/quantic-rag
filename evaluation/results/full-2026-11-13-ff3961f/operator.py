import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

REPO = Path('/private/tmp/quantic-evaluation-20261113/repo')
PUBLISHED = None
CASES = [f'Q{number:02}' for number in range(1, 26)]
GCP = ['gcloud', 'compute', 'ssh', 'quantic-rag', '--project=sturdy-yen-505700-j0',
       '--zone=us-central1-a', '--account=support@funnelops.cv', '--tunnel-through-iap', '--quiet']


def remote(code, capture=True):
    command = 'sudo docker exec -i quantic-rag-app-1 python - <<\'PYREMOTE\'\n' + code + '\nPYREMOTE'
    if capture:
        return subprocess.check_output(GCP+['--command='+command], text=True)
    return subprocess.run(GCP+['--command='+command], check=False).returncode


def main():
    global PUBLISHED
    parser = argparse.ArgumentParser()
    parser.add_argument('--stamp', required=True)
    parser.add_argument('--revision', required=True)
    args = parser.parse_args()
    assert len(args.revision)==40 and all(c in '0123456789abcdef' for c in args.revision)
    PUBLISHED=args.revision
    assert all(character.isalnum() for character in args.stamp)
    root = Path('/private/tmp/quantic-evaluation-20261113/runs') / args.stamp
    root.mkdir(mode=0o700)

    def save(name, value):
        with (root/name).open('x') as stream:
            json.dump(value, stream, indent=2)
            stream.write('\n')

    assert subprocess.check_output(['git','status','--porcelain'], cwd=REPO) == b''
    assert subprocess.check_output(['git','rev-parse','HEAD'], cwd=REPO, text=True).strip() == PUBLISHED
    original_cases = json.loads((REPO/'evaluation/cases.json').read_text())
    assert [case['id'] for case in original_cases] == CASES
    paths = subprocess.check_output(['git','ls-tree','-r','--name-only',PUBLISHED,'--',
        'quantic','static','corpus','mock_data','migrations','evaluation','requirements.txt'], cwd=REPO, text=True).splitlines()
    paths = [name for name in paths if not name.startswith('evaluation/results')]
    preflight_code = '''import asyncio,hashlib,json,os
from pathlib import Path
import psycopg
from quantic.agent import health
from quantic.config import database_parameters,limits
async def main():
    global PUBLISHED
    async with await psycopg.AsyncConnection.connect(**database_parameters()) as connection:
        cursor=await connection.execute("SELECT (statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date,COALESCE((SELECT messages FROM app.daily_ai_usage WHERE usage_date=(statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date),0)")
        day,used=await cursor.fetchone()
    print(json.dumps({'health':await health(),'usage':{'date':str(day),'used':used,'limit':50},'generation_model':os.getenv('GENERATION_MODEL'),'embedding_model':os.getenv('EMBEDDING_MODEL'),'vertex_project':os.getenv('GOOGLE_CLOUD_PROJECT'),'agent_limits':limits(),'hashes':{name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in PATHS}}))
asyncio.run(main())
'''.replace('PATHS', repr(paths))
    compile(preflight_code, 'preflight', 'exec')
    before = json.loads(remote(preflight_code))
    save('runtime-before.json', before)
    assert before['health']['status'] == 'ok' and before['health']['indexed_documents'] == 16
    assert len(before['health']['tools']) == 5 and before['agent_limits'] == [8, 60.0]
    release = subprocess.check_output(GCP+['--command=readlink -f /opt/quantic-rag/current'], text=True).strip()
    runtime_revision = release.rsplit('/',1)[-1]
    assert len(runtime_revision)==40 and all(c in '0123456789abcdef' for c in runtime_revision)
    for name, digest in before['hashes'].items():
        assert hashlib.sha256((REPO/name).read_bytes()).hexdigest() == digest, name
    print(json.dumps({'preflight':'healthy','runtime_revision':runtime_revision,'published_revision':PUBLISHED,
                      'identical_application_files':len(paths),'normal_usage':before['usage']}),flush=True)

    prefix = '/tmp/quantic-fixed25-'+args.stamp
    output, audit, provider = prefix+'.json', prefix+'-usage.json', prefix+'-provider.json'
    observer = (REPO/'evaluation/results/q11-confirmation-2026-11-11-f223b1c/observer.py').read_text()
    observer = observer.replace("'usage': {key: usage[key]", "'model_metadata': {key: str(message.response_metadata[key])[:200] for key in ('model_name','model_version','finish_reason') if key in message.response_metadata},\n                  'usage': {key: usage[key]")
    wrapper = (REPO/'evaluation/results/targeted-eight-2026-11-11-e8bb9ec/operator-wrapper.txt').read_text()
    wrapper = wrapper.replace("CASES=['Q01', 'Q06', 'Q11', 'Q15', 'Q18', 'Q20', 'Q24', 'Q25']", 'CASES='+repr(CASES))
    wrapper = wrapper.replace('/tmp/quantic-eight-e8bb9ecf1678-i9g0d5sq.json', output)
    wrapper = wrapper.replace('/tmp/quantic-eight-e8bb9ecf1678-i9g0d5sq-usage.json', audit).replace('limit=8,','limit=25,')
    code = observer+'\ninstall_observer('+repr(provider)+')\n'+"\nfrom evaluation import run as evaluation_recorder\noriginal_record_response = evaluation_recorder.operational_response\ndef record_operational_assessment(response):\n    saved = original_record_response(response)\n    for actual, event in zip(response.get('trace', []), saved['trace']):\n        if not isinstance(actual, dict):\n            continue\n        for key in ('type', 'number'):\n            if key in actual:\n                event[key] = actual[key]\n        if actual.get('type') == 'pto_assessment':\n            for name in ('notice', 'approval'):\n                value = actual.get(name)\n                if isinstance(value, dict):\n                    event[name] = {key: value[key] for key in ('status','actual_business_days','required_business_days','source_id','quote') if key in value}\n    return saved\nevaluation_recorder.operational_response = record_operational_assessment\n"+wrapper
    compile(code, 'full25-wrapper', 'exec')
    assert 'limit=25,' in wrapper and 'if len(audit)>=len(CASES):' in wrapper
    (root/'operator-wrapper.txt').write_text(code)
    save('preflight-proof.json', {'runtime_revision':runtime_revision,'published_revision':PUBLISHED,
        'identical_application_files':len(paths),'case_ids':CASES,'operator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    result = remote(code, capture=False)
    for source,name in [(output,'raw.json'),(audit,'usage-audit.json'),(provider,'provider-diagnostics.json')]:
        data = subprocess.check_output(GCP+['--command=sudo docker exec quantic-rag-app-1 cat '+shlex.quote(source)],text=True)
        with (root/name).open('x') as stream:
            stream.write(data)
    after = json.loads(remote(preflight_code))
    save('runtime-after.json', after)
    assert before['hashes']==after['hashes'] and after['health']['status']=='ok'
    raw = json.loads((root/'raw.json').read_text())
    usage = json.loads((root/'usage-audit.json').read_text())
    assert raw['case_ids']==CASES and [record['case']['id'] for record in raw['records']]==CASES
    assert [entry['case_id'] for entry in usage]==CASES
    normal = sum(entry['mode']=='normal_daily_allowance' for entry in usage)
    overrides = sum(entry['mode']=='owner_authorized_temporary_evaluation_override' for entry in usage)
    assert normal+overrides==25
    assert before['usage']['date']==after['usage']['date']
    assert before['usage']['used']+normal <= after['usage']['used'] <= 50
    save('run-metadata.json', {'tested_runtime_commit':runtime_revision,'published_commit':PUBLISHED,
        'application_files_identical':len(paths),'case_ids':CASES,'attempts':25,'returncode':result,
        'before_usage':before['usage'],'after_usage':after['usage'],'normal_requests':normal,
        'temporary_override_requests':overrides,'public_daily_cap':50,
        'override_scope':'One full25 operator process only; original reserve tried first, at most25 reservations, no counter reset/refund or public configuration change; process exited.',
        'scope':'Real deployed Vertex/MCP/pgvector, independent per-case histories. HTTP/widget/Cloudflare excluded; CF gate accepted by user as an assumption.',
        'case_fixture_corpus_and_code_hashes_unchanged':True,
        'raw_sha256':hashlib.sha256((root/'raw.json').read_bytes()).hexdigest(),
        'operator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'observability':'Process-only callbacks collect usage/model metadata and sanitized errors without prompts/credentials, no added model invocation or changed model/tool/timeout settings.'})
    print(json.dumps({'attempts':25,'normal_requests':normal,'evaluation_exceptions':overrides,'usage':after['usage'],'root':str(root)}),flush=True)


if __name__ == '__main__':
    main()
