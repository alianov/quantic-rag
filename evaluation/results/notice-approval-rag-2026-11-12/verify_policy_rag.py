"""Live pre-commit RAG comparison in a one-shot container, without public quota changes."""
import asyncio
import hashlib
import json
from pathlib import Path
import time
from uuid import uuid4

import httpx
import psycopg

from quantic import tools, web
from quantic.config import database_parameters


def usage():
    with psycopg.connect(**database_parameters()) as connection:
        return connection.execute("SELECT COALESCE((SELECT messages FROM app.daily_ai_usage WHERE usage_date = (statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date), 0)").fetchone()[0]


async def main():
    baseline = json.loads(Path('/app/calculator-before.json').read_text())
    removed = {'required_business_days_notice', 'standard_notice_met', 'manager_approval_required', 'approval_granted'}
    for row in baseline['records']:
        actual = tools.check_pto_balance(*row['arguments'])
        assert {name: actual[name] for name in row['calculation']} == row['calculation']
        assert not (removed & actual.keys())
    report = {'scope': 'Pre-commit frozen-source one-shot container; real Vertex, MCP and pgvector; separate operator allowance',
              'baseline_commit': baseline['commit'], 'calculator_cases_unchanged': len(baseline['records']),
              'usage_before': usage(), 'runs': []}
    reservations = []

    async def evaluation_allowance():
        reservations.append('owner-authorized process-only override')
        return True

    web.agent.reserve_message = evaluation_allowance
    identity = lambda: {'sub': 'owner-policy-rag-verification', 'email': 'smoke@example.invalid'}
    web.app.dependency_overrides[web.current_user] = identity
    web.app.dependency_overrides[web.write_user] = identity
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=web.app), base_url='https://rag-quantic.druim.io', timeout=90) as client:
        sid = str(uuid4())
        assert (await client.post('/api/chat/session/' + sid, json={'employee_id': 'E003'})).status_code == 200
        for k in (3, 6):
            started = time.monotonic()
            response = await client.post('/api/chat/embed/quantic-chat/stream-chat',
                                        json={'sessionId': sid, 'message': web.comparison_prompt(k)})
            assert response.status_code == 200
            frames = [json.loads(frame.removeprefix('data: ')) for frame in response.text.strip().split('\n\n')]
            result = (await client.get('/api/chat/state/' + sid)).json()['result']
            record = {'k': k, 'elapsed_seconds': round(time.monotonic() - started, 3), 'result': result,
                      'sources_in_chat': '### Sources' in frames[-1]['textResponse']}
            report['runs'].append(record)
            print(json.dumps({'completed_variant': k, 'status': result['status'], 'seconds': record['elapsed_seconds']}), flush=True)
            print(json.dumps({'variant_result': record}), flush=True)
            calls = [event for event in result['trace'] if event.get('type') == 'tool_call']
            searches = [event for event in calls if event.get('name') == 'search_policy_documents']
            assert len(searches) == 1 and searches[0]['arguments'] == {'query': web.PTO_COMPARISON_QUERY, 'k': k}
            assert len(searches[0]['result']['sources']) == k
            assert not any(event.get('name') == 'get_policy_section' for event in calls)
            calculation = next(event['result'] for event in calls if event.get('name') == 'check_pto_balance')
            assert not (removed & calculation.keys())
            assert (calculation['chargeable_days'], calculation['available_days'], calculation['remaining_days'],
                    calculation['business_days_notice']) == ('3', '12', '9', 14)
            assert '**Calculator result**' in result['answer'] and '**Company requirements**' in result['answer']
        history = (await client.get('/api/chat/embed/quantic-chat/' + sid)).json()['history']
        assert len(history) == 4
        report['both_replies_retained'] = True
    report['usage_after'] = usage()
    report['override_attempts'] = len(reservations)
    report['source_hashes'] = {name: hashlib.sha256((web.ROOT / name).read_bytes()).hexdigest()
                               for name in ('quantic/tools.py', 'quantic/agent.py', 'quantic/mcp_server.py', 'quantic/web.py')}
    print(json.dumps(report), flush=True)
    first, second = report['runs']
    assert 'Notice: UNKNOWN' in first['result']['answer']
    assert 'UNKNOWN' in first['result']['answer'].split('**Company requirements**', 1)[1]
    assert 'Notice: MET' in second['result']['answer']
    assert 'Required notice: 10 business days' in second['result']['answer']
    assert 'REQUIRED' in second['result']['answer'] and 'UNCONFIRMED' in second['result']['answer']
    assert first['result']['status'] in {'ok', 'unsupported'}
    assert second['result']['status'] == 'ok'


try:
    asyncio.run(main())
except Exception as error:
    print(json.dumps({'operator_error_type': type(error).__name__}), flush=True)
    raise SystemExit(1)
