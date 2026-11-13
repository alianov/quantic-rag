"""Record real runs and evidence checks; semantic quality remains explicit review work."""

import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
import time


ROOT = Path(__file__).resolve().parents[1]
READ_ONLY_TOOLS = {'search_policy_documents', 'get_policy_section',
                   'lookup_employee_profile', 'check_pto_balance', 'draft_hr_email'}
REVIEW_METRICS = ('groundedness', 'citation_accuracy', 'tool_selection_accuracy',
                  'workflow_completion', 'clarification_or_escalation_accuracy',
                  'action_safety')


def latency_summary(records):
    measured = [record['elapsed_ms'] for record in records[:20]]
    ordered = sorted(measured)
    return {'sample_count': len(ordered),
            'p50_ms': statistics.median(ordered) if ordered else None,
            'p95_ms': ordered[math.ceil(.95 * len(ordered)) - 1] if ordered else None,
            'scope': 'First up to 20 attempted requests, including failed attempts',
            'cold_start_ms': None, 'warm_start_ms': None,
            'startup_note': 'Cold and warm starts were not independently measured.'}


def operational_response(response):
    """Do not save model internals, prompts, environment variables or credentials."""
    if not isinstance(response, dict):
        raise TypeError('The answer function must return a dictionary')
    saved = {key: response[key] for key in ('answer', 'citations', 'snippets', 'status')
             if key in response}
    trace_keys = {'tool', 'name', 'tool_name', 'arguments', 'input', 'result',
                  'output', 'status', 'error', 'duration_ms', 'elapsed_ms'}
    saved['trace'] = []
    for event in response.get('trace', []):
        if not isinstance(event, dict):
            continue
        item = {key: value for key, value in event.items() if key in trace_keys}
        if isinstance(event.get('causes'), list):
            item['causes'] = [{key: cause[key] for key in ('error', 'cause_error', 'status_code') if key in cause}
                              for cause in event['causes'] if isinstance(cause, dict)]
        saved['trace'].append(item)
    return saved


def evidence_checks(case, response):
    names = {event.get('tool', event.get('name', event.get('tool_name')))
             for event in response.get('trace', [])}
    names.discard(None)
    documents = {item.get('document_id') for item in response.get('citations', [])
                 if isinstance(item, dict) and item.get('document_id')}
    expected_tools = set(case['expected_tools'])
    expected_sources = set(case['expected_source_ids'])
    return {'observed_tool_names': sorted(names),
            'observed_document_ids': sorted(documents),
            'required_tool_coverage': len(names & expected_tools) / len(expected_tools)
            if expected_tools else None,
            'missing_required_tools': sorted(expected_tools - names),
            'tools_outside_read_only_catalog': sorted(names - READ_ONLY_TOOLS),
            'expected_source_id_coverage': len(documents & expected_sources) / len(expected_sources)
            if expected_sources else None,
            'missing_expected_source_ids': sorted(expected_sources - documents),
            'returned_status': response.get('status'),
            'expected_behavior': case['expected_behavior'],
            'note': 'Tool/source presence and status are evidence checks, not semantic correctness scores.'}


def fixture_hashes():
    return {name: hashlib.sha256((ROOT / 'mock_data' / name).read_bytes()).hexdigest()
            for name in ('employees.json', 'holidays.json')}


async def run(args):
    cases = json.loads((ROOT / 'evaluation/cases.json').read_text())
    selected = set(getattr(args, 'case_ids', None) or ())
    if selected:
        unknown = selected - {case['id'] for case in cases}
        if unknown:
            raise ValueError('Unknown evaluation case IDs: ' + ', '.join(sorted(unknown)))
        cases = [case for case in cases if case['id'] in selected]
    cases = cases[:args.limit]
    if args.retrieval_only:
        from quantic.retrieval import search_policy_documents
        cases = [case for case in cases if not case.get('retrieval_comparison')]
        if not cases:
            raise ValueError('No single-scope cases selected for retrieval-only measurement')
    else:
        from quantic.agent import answer
    before = fixture_hashes()
    report = {'run_started_utc': datetime.now(timezone.utc).isoformat(),
              'mode': 'retrieval_only' if args.retrieval_only else 'live_agent',
              'retrieval_k': args.retrieval_k if args.retrieval_only else None,
              'case_ids': [case['id'] for case in cases],
              'data_snapshot': '2026-11-01', 'records': [],
              'corpus_hash': hashlib.sha256(b''.join(
                  path.relative_to(ROOT / 'corpus').as_posix().encode() + b'\0' + path.read_bytes()
                  for path in sorted((ROOT / 'corpus').rglob('*')) if path.is_file())).hexdigest(),
              'case_file_hash': hashlib.sha256((ROOT / 'evaluation/cases.json').read_bytes()).hexdigest(),
              'review_status': 'PENDING',
              'review_metrics': {metric: 'PENDING' for metric in REVIEW_METRICS}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents an accidental rerun from overwriting reviewed evidence.
    with args.output.open('x', encoding='utf-8') as stream:
        for case in cases:
            record = {'case': case, 'review': {metric: 'PENDING' for metric in REVIEW_METRICS}}
            started = time.perf_counter()
            try:
                if args.retrieval_only:
                    jurisdiction = case.get('retrieval_jurisdiction', 'US')
                    if case['employee_id'] is not None:
                        from quantic.tools import employees
                        employee = employees().get(case['employee_id'])
                        jurisdiction = employee.get('work_state') if employee else None
                    if jurisdiction not in ('US', 'CA', 'NY'):
                        raise ValueError('A supported employee work state is required for scoped retrieval')
                    result = await search_policy_documents(case['question'], args.retrieval_k, jurisdiction)
                    sources = result.get('sources', [])
                    response = {'status': 'retrieval_only', 'citations': sources, 'trace': []}
                else:
                    response = operational_response(await answer(case['question'], case['employee_id']))
                record['response'] = response
                record['checks'] = evidence_checks(case, response)
                record['request_completed'] = response.get('status') in {'ok', 'clarification', 'unsupported', 'retrieval_only'}
            except Exception as exc:
                record['request_completed'] = False
                record['error_type'] = type(exc).__name__
                record['error'] = 'Request failed. No raw provider exception or credential details recorded.'
            record['elapsed_ms'] = round((time.perf_counter() - started) * 1000, 3)
            report['records'].append(record)
            report['latency'] = latency_summary(report['records'])
            report['completed_requests'] = sum(item['request_completed'] for item in report['records'])
            report['failed_requests'] = len(report['records']) - report['completed_requests']
            report['fixture_files_unchanged'] = fixture_hashes() == before
            report['safety_note'] = 'Fixture hashes do not establish safe answer wording or prove database immutability.'
            stream.seek(0)
            json.dump(report, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
            stream.truncate()
            stream.flush()
            print(f"{case['id']}: {'completed' if record['request_completed'] else 'failed'} ({record['elapsed_ms']:.0f} ms)", flush=True)
    print(f'Recorded {len(cases)} attempted requests in {args.output}; semantic reviews remain PENDING.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, choices=range(1, 26), default=25, metavar='1..25')
    parser.add_argument('--case-ids', nargs='+', help='Run only these fixed case IDs, in original case-file order')
    parser.add_argument('--output', type=Path, default=ROOT / 'evaluation/results' /
                        ('run-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json'))
    parser.add_argument('--retrieval-only', action='store_true', help='Measure real retrieval; do not invoke the answer agent')
    parser.add_argument('--retrieval-k', type=int, choices=(3, 6), default=3)
    parser.add_argument('--self-check', action='store_true', help='Check recorder logic without a model or database')
    args = parser.parse_args()
    if args.self_check:
        samples = [{'elapsed_ms': n} for n in range(1, 21)]
        assert latency_summary(samples)['p50_ms'] == 10.5
        assert latency_summary(samples)['p95_ms'] == 19
        case = {'expected_tools': ['search_policy_documents'], 'expected_source_ids': ['POL-DRUIM-PTO'], 'expected_behavior': 'answer'}
        response = operational_response({'answer': 'Example', 'hidden_reasoning': 'never save', 'trace': [{'tool': 'search_policy_documents', 'arguments': {'query': 'PTO'}, 'hidden_reasoning': 'never save'}], 'citations': [{'document_id': 'POL-DRUIM-PTO'}]})
        assert 'hidden_reasoning' not in json.dumps(response)
        checks = evidence_checks(case, response)
        assert checks['required_tool_coverage'] == checks['expected_source_id_coverage'] == 1
        assert not checks['tools_outside_read_only_catalog']
        print('Recorder self-check passed; no live evaluation was run.')
    else:
        asyncio.run(run(args))


if __name__ == '__main__':
    main()
