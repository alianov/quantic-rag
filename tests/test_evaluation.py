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
    async def record_run(self, module_name, module, count, retrieval_only=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'evaluation').mkdir()
            cases = [dict(id=f'Q{i}', question='Example', employee_id=None,
                          expected_tools=[], expected_source_ids=[],
                          expected_behavior='answer') for i in range(count)]
            (root / 'evaluation/cases.json').write_text(json.dumps(cases))
            output = root / 'results.json'
            args = argparse.Namespace(limit=count, output=output,
                                      retrieval_only=retrieval_only, retrieval_k=3)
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
        search.assert_awaited_once_with('Example', 3)


if __name__ == '__main__':
    unittest.main()
