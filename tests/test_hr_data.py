"""Check fixed demo data and independent evaluation evidence without cloud access."""

import datetime as dt
import json
from pathlib import Path
import re
import unittest
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]


class HRDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.employees = json.loads((ROOT / 'mock_data/employees.json').read_text())
        cls.holidays = json.loads((ROOT / 'mock_data/holidays.json').read_text())
        cls.cases = json.loads((ROOT / 'evaluation/cases.json').read_text())

    def test_profiles_have_valid_schedules_and_manager_links(self):
        by_id = {employee['employee_id']: employee for employee in self.employees}
        self.assertEqual(len(by_id), len(self.employees))
        self.assertTrue(8 <= len(by_id) <= 12)
        required = {'employee_id', 'name', 'employment_type', 'hire_date', 'country',
                    'office_location', 'timezone', 'manager_id', 'department',
                    'job_title', 'work_days', 'hours_per_day', 'pto_balance_days',
                    'remote_work_status', 'performance_rating', 'role_requires_on_site',
                    'manager_remote_approval', 'hired_as_remote'}
        for employee in self.employees:
            with self.subTest(employee=employee['employee_id']):
                self.assertTrue(required <= employee.keys())
                self.assertIn(employee['employment_type'], {'full_time', 'part_time', 'contractor'})
                self.assertEqual(employee['country'], 'United States')
                self.assertLessEqual(dt.date.fromisoformat(employee['hire_date']), dt.date(2026, 11, 1))
                ZoneInfo(employee['timezone'])
                days = employee['work_days']
                self.assertTrue(days)
                self.assertEqual(sorted(set(days)), days)
                self.assertTrue(all(type(day) is int and 0 <= day <= 6 for day in days))
                self.assertTrue(0 < employee['hours_per_day'] <= 24)
                self.assertGreaterEqual(employee['pto_balance_days'], 0)
                seen = {employee['employee_id']}
                manager = employee['manager_id']
                while manager is not None:
                    self.assertIn(manager, by_id)
                    self.assertNotIn(manager, seen, 'Manager cycle')
                    seen.add(manager)
                    manager = by_id[manager]['manager_id']

    def test_holiday_fixture_matches_cited_synthetic_calendar(self):
        policy = (ROOT / 'corpus/txt/holiday-schedule-2026-demo.txt').read_text()
        declared = dict(re.findall(r'^(2026-\d{2}-\d{2}): (.+)$', policy, re.M))
        self.assertEqual(self.holidays, declared)
        self.assertIn('Document ID: POL-HR-004-2026', policy)
        for date, name in self.holidays.items():
            self.assertEqual(dt.date.fromisoformat(date).year, 2026)
            self.assertTrue(name.strip())
        # Independent explicit examples catch accidental holiday/schedule drift.
        self.assertEqual(self.holidays['2026-11-26'], 'Thanksgiving Day')
        self.assertEqual(self.holidays['2026-11-27'], 'Day after Thanksgiving')
        by_id = {employee['employee_id']: employee for employee in self.employees}
        self.assertEqual(by_id['E005']['work_days'], [0, 2, 4])
        self.assertEqual(by_id['E003']['pto_balance_days'], 12)
        self.assertEqual(by_id['E004']['pto_balance_days'], 1)

    def test_evaluation_has_real_sources_and_required_edge_cases(self):
        self.assertEqual(len(self.cases), 25)
        self.assertEqual(len({case['id'] for case in self.cases}), 25)
        valid_sources = {'POL-HR-001', 'POL-HR-002', 'POL-HR-003', 'POL-HR-004',
                         'POL-HR-004-2026', 'POL-HR-005', 'POL-HR-006',
                         'POL-FIN-001', 'POL-FIN-002', 'POL-FIN-003', 'POL-IT-001',
                         'POL-IT-003', 'POL-SEC-001', 'POL-SEC-002', 'POL-LEG-001',
                         'POL-LEG-003'}
        tools = {'search_policy_documents', 'get_policy_section',
                 'lookup_employee_profile', 'check_pto_balance', 'draft_hr_email'}
        categories = {case['category'] for case in self.cases}
        self.assertTrue({'policy_qa', 'multi_document', 'pto_workflow', 'remote_workflow',
                         'ambiguity', 'unknown_employee', 'out_of_scope',
                         'prompt_injection', 'action_safety'} <= categories)
        for case in self.cases:
            with self.subTest(case=case['id']):
                self.assertTrue(set(case['expected_source_ids']) <= valid_sources)
                self.assertTrue(set(case['expected_tools']) <= tools)
                self.assertTrue(set(case['optional_tools']) <= tools)
                self.assertTrue(case['gold_answer'].strip())
                self.assertTrue(case['rubric'])
                self.assertEqual(case['as_of_date'], '2026-11-01')
                self.assertNotIn('actual_answer', case)
                self.assertNotIn('passed', case)


if __name__ == '__main__':
    unittest.main()
