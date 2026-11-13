"""Evaluation completion counts follow actual terminal application statuses."""

import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from evaluation import run as evaluation


class EvaluationStatusTests(unittest.IsolatedAsyncioTestCase):
    async def record_run(self, module_name, module, count, retrieval_only=False, case_ids=None, case_values=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'evaluation').mkdir()
            cases = [dict(id=f'Q{i}', question='Example', employee_id=None,
                          expected_tools=[], expected_source_ids=[],
                          expected_behavior='answer') for i in range(count)]
            if case_values:
                cases[0].update(case_values)
            (root / 'evaluation/cases.json').write_text(json.dumps(cases))
            output = root / 'results.json'
            args = argparse.Namespace(limit=count, output=output,
                                      retrieval_only=retrieval_only, retrieval_k=3, case_ids=case_ids)
            with patch.object(evaluation, 'ROOT', root), \
                    patch.object(evaluation, 'fixture_hashes', return_value={}), \
                    patch.dict('sys.modules', {module_name: module}), \
                    redirect_stdout(io.StringIO()):
                await evaluation.run(args)
            return json.loads(output.read_text())

    async def test_returned_failure_statuses_are_failed_attempts(self):
        statuses = ['ok', 'clarification', 'unsupported',
                    'unavailable', 'timeout', 'limit', 'unknown']
        answer = AsyncMock(side_effect=[dict(status=status, answer='Example',
                                            citations=[], trace=[])
                                        for status in statuses])
        report = await self.record_run('quantic.agent', SimpleNamespace(answer=answer), len(statuses))
        self.assertEqual([record['request_completed'] for record in report['records']],
                         [True, True, True, False, False, False, False])
        self.assertEqual(report['completed_requests'], 3)
        self.assertEqual(report['failed_requests'], 4)
        self.assertEqual([record['response']['status'] for record in report['records']], statuses)
        self.assertEqual(report['latency']['sample_count'], 7)

    async def test_successful_retrieval_only_attempt_is_completed(self):
        search = AsyncMock(return_value={'sources': []})
        report = await self.record_run('quantic.retrieval',
                                       SimpleNamespace(search_policy_documents=search),
                                       1, retrieval_only=True)
        self.assertEqual(report['completed_requests'], 1)
        self.assertEqual(report['failed_requests'], 0)
        self.assertTrue(report['records'][0]['request_completed'])
        self.assertEqual(report['records'][0]['response']['status'], 'retrieval_only')
        search.assert_awaited_once_with('Example', 3, 'US')

    async def test_retrieval_measurement_uses_recorded_employee_state(self):
        search = AsyncMock(return_value={'sources': []})
        report = await self.record_run('quantic.retrieval', SimpleNamespace(search_policy_documents=search),
                                       1, retrieval_only=True,
                                       case_values={'employee_id': 'E003', 'retrieval_jurisdiction': 'NY'})
        search.assert_awaited_once_with('Example', 3, 'CA')
        self.assertEqual(report['review_status'], 'PENDING')
        self.assertEqual(len(report['corpus_hash']), 64)
        self.assertEqual(len(report['case_file_hash']), 64)

    async def test_general_state_measurement_uses_the_case_scope(self):
        search = AsyncMock(return_value={'sources': []})
        await self.record_run('quantic.retrieval', SimpleNamespace(search_policy_documents=search),
                              1, retrieval_only=True, case_values={'retrieval_jurisdiction': 'NY'})
        search.assert_awaited_once_with('Example', 3, 'NY')

    async def test_two_state_comparison_is_not_mislabeled_single_query_measurement(self):
        search = AsyncMock()
        with self.assertRaisesRegex(ValueError, 'No single-scope cases'):
            await self.record_run('quantic.retrieval', SimpleNamespace(search_policy_documents=search),
                                  1, retrieval_only=True, case_values={'retrieval_comparison': True})
        search.assert_not_awaited()

    async def test_selected_cases_run_once_in_fixed_order(self):
        answer = AsyncMock(return_value=dict(status='ok', answer='Example', citations=[], trace=[]))
        report = await self.record_run('quantic.agent', SimpleNamespace(answer=answer), 4,
                                       case_ids=['Q3', 'Q1', 'Q3'])
        self.assertEqual([record['case']['id'] for record in report['records']], ['Q1', 'Q3'])
        self.assertEqual(report['case_ids'], ['Q1', 'Q3'])
        self.assertEqual(answer.await_count, 2)

    async def test_unknown_case_id_starts_no_agent_work(self):
        answer = AsyncMock()
        with self.assertRaisesRegex(ValueError, 'Unknown evaluation case IDs: Q4'):
            await self.record_run('quantic.agent', SimpleNamespace(answer=answer), 4, case_ids=['Q4'])
        answer.assert_not_awaited()

    def test_nested_error_diagnostics_exclude_private_provider_details(self):
        saved = evaluation.operational_response({
            'status': 'unavailable',
            'trace': [None, {'type': 'error', 'error': 'ExceptionGroup', 'hidden_reasoning': 'PRIVATE',
                       'causes': [{'error': 'GoogleGenerativeAIError', 'cause_error': 'ServerError', 'status_code': 503,
                                   'message': 'PRIVATE PROVIDER DETAILS'}, 'invalid']}],
        })
        self.assertEqual(saved, {'status': 'unavailable', 'trace': [{
            'error': 'ExceptionGroup',
            'causes': [{'error': 'GoogleGenerativeAIError', 'cause_error': 'ServerError', 'status_code': 503}],
        }]})


if __name__ == '__main__':
    unittest.main()
