import os
import unittest
from unittest.mock import patch

from quantic.tools import check_pto_balance, draft_hr_email, lookup_employee_profile


class HRToolsTests(unittest.TestCase):
    def setUp(self):
        snapshot = patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"})
        snapshot.start()
        self.addCleanup(snapshot.stop)

    def test_chargeable_days_exclude_holiday_and_unscheduled_days(self):
        full = check_pto_balance("E003", "2026-11-06", "2026-11-16")
        part = check_pto_balance("E005", "2026-11-06", "2026-11-16")
        self.assertEqual(full["chargeable_dates"], ["2026-11-06", "2026-11-09", "2026-11-10",
                                                  "2026-11-12", "2026-11-13", "2026-11-16"])
        self.assertEqual((full["chargeable_days"], full["remaining_days"]), ("6", "6"))
        self.assertEqual(part["chargeable_dates"], ["2026-11-06", "2026-11-09", "2026-11-13", "2026-11-16"])
        self.assertEqual((part["chargeable_days"], part["remaining_days"]), ("4", "2"))
        for result in (full, part):
            self.assertTrue(result["eligible_employment_type"])
            self.assertFalse(result["future_accrual_included"])
            self.assertTrue(result["synthetic"])
            self.assertEqual(result["as_of"], "2026-11-01")
            self.assertEqual((result["start_date"], result["end_date"]), ("2026-11-06", "2026-11-16"))
            self.assertEqual(result["policy_reference"], "POL-HR-001 version 2.4 sections 2,3,9")
            self.assertTrue(result["note"])
            self.assertNotRegex(result["note"].casefold(), r"\b(?:must|required|requires)\b",
                                "The calculator note must not supply notice or approval rules")
        self.assertEqual(full["employee_id"], "E003")
        self.assertEqual(part["employee_id"], "E005")
        for removed in ("approval_granted", "manager_approval_required", "standard_notice_met", "required_business_days_notice"):
            self.assertNotIn(removed, full)
            self.assertNotIn(removed, part)

    def test_insufficient_balance_is_guidance_not_missing_data(self):
        result = check_pto_balance("E004", "2026-11-09", "2026-11-13")
        self.assertFalse(result["balance_sufficient"])
        self.assertEqual(result["remaining_days"], "-3")
        self.assertNotIn("error", result)

    def test_exact_balance_is_sufficient_without_future_accrual(self):
        exact = check_pto_balance("E004", "2026-12-07", "2026-12-07")
        over = check_pto_balance("E004", "2026-12-07", "2026-12-08")
        self.assertEqual((exact["available_days"], exact["remaining_days"]), ("1", "0"))
        self.assertTrue(exact["balance_sufficient"])
        self.assertFalse(over["balance_sufficient"])
        self.assertEqual(over["remaining_days"], "-1")
        self.assertFalse(exact["future_accrual_included"])
        self.assertEqual(lookup_employee_profile("E004")["employee"]["pto_balance_days"], 1)

    def test_waiting_period_opens_on_exactly_day_ninety(self):
        employee = {**lookup_employee_profile("E007")["employee"], "hire_date": "2026-08-12"}
        with patch("quantic.tools.employees", return_value={"E007": employee}):
            for day, service, complete in (("2026-11-09", 89, False), ("2026-11-10", 90, True)):
                with self.subTest(day=day):
                    result = check_pto_balance("E007", day, day)
                    self.assertEqual(result["service_days_at_start"], service)
                    self.assertEqual(result["ninety_day_wait_complete"], complete)

    def test_actual_notice_counts_business_days_and_holidays_without_policy_thresholds(self):
        # Nov 11 is a holiday: only nine business days precede Nov 16, ten precede Nov 17.
        for start, end, notice in (
            ("2026-11-04", "2026-11-05", 2),
            ("2026-11-05", "2026-11-06", 3),
            ("2026-11-16", "2026-11-18", 9),
            ("2026-11-17", "2026-11-19", 10),
            ("2026-11-23", "2026-11-27", 14),
        ):
            with self.subTest(start=start, end=end):
                result = check_pto_balance("E003", start, end)
                self.assertEqual(result["business_days_notice"], notice)
                self.assertFalse({"required_business_days_notice", "standard_notice_met",
                                  "manager_approval_required", "approval_granted"} & result.keys())

    def test_eligibility_waiting_period_and_blackout(self):
        self.assertFalse(check_pto_balance("E006", "2026-11-09", "2026-11-09")["eligible_employment_type"])
        new = check_pto_balance("E007", "2026-11-09", "2026-11-09")
        self.assertFalse(new["ninety_day_wait_complete"])
        self.assertEqual(new["remaining_days"], "-0.25")
        blackout = check_pto_balance("E004", "2026-12-18", "2026-12-23")
        self.assertEqual(blackout["blackout_dates"], ["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"])

    def test_department_blackout_boundaries(self):
        base = lookup_employee_profile("E003")["employee"]
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-01-01"}):
            for department, start, end, expected in (
                ("Engineering", "2026-09-16", "2026-09-18", ["2026-09-17", "2026-09-18"]),
                ("Engineering", "2026-12-17", "2026-12-23", ["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"]),
                ("Finance", "2026-01-30", "2026-02-02", ["2026-01-30"]),
                ("Finance", "2026-04-13", "2026-04-15", ["2026-04-13", "2026-04-14"]),
                ("Finance", "2026-10-15", "2026-10-15", ["2026-10-15"]),
                ("Sales", "2026-09-23", "2026-09-25", ["2026-09-24", "2026-09-25"]),
                ("Sales", "2026-12-16", "2026-12-23", ["2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"]),
            ):
                with self.subTest(department=department, start=start):
                    with patch("quantic.tools.employees", return_value={"E003": {**base, "department": department}}):
                        self.assertEqual(check_pto_balance("E003", start, end)["blackout_dates"], expected)

    def test_unknown_and_uncovered_dates(self):
        self.assertEqual(lookup_employee_profile("E999")["error"], "unknown_employee")
        self.assertEqual(check_pto_balance("E999", "2026-11-09", "2026-11-09")["error"], "unknown_employee")
        self.assertEqual(check_pto_balance("E003", "2027-01-04", "2027-01-05")["error"], "calendar_unavailable")
        with self.assertRaises(ValueError):
            check_pto_balance("E003", "2026-11-10", "2026-11-09")

    def test_snapshot_and_one_year_date_boundaries(self):
        self.assertEqual(check_pto_balance("E003", "2026-11-01", "2026-11-01")["chargeable_days"], "0")
        one_year = check_pto_balance("E003", "2026-11-01", "2027-11-01")
        self.assertEqual(one_year["error"], "calendar_unavailable")
        self.assertTrue(one_year["message"])
        for start, end in (("2026-10-31", "2026-11-01"), ("2026-11-01", "2027-11-02"),
                           ("tomorrow", "2026-11-09"), (None, "2026-11-09")):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                check_pto_balance("E003", start, end)

    def test_schedule_accepts_all_weekdays_and_rejects_invalid_days(self):
        base = lookup_employee_profile("E003")["employee"]
        for days, expected in ((list(range(7)), ["2026-11-07", "2026-11-08"]),
                               ([], None), ([7], None), ([-1], None)):
            with self.subTest(days=days), patch("quantic.tools.employees", return_value={"E003": {**base, "work_days": days}}):
                if expected is None:
                    with self.assertRaises(ValueError):
                        check_pto_balance("E003", "2026-11-07", "2026-11-08")
                else:
                    self.assertEqual(check_pto_balance("E003", "2026-11-07", "2026-11-08")["chargeable_dates"], expected)
        for balance in (-1, "NaN", "Infinity"):
            with self.subTest(balance=balance), patch("quantic.tools.employees", return_value={"E003": {**base, "pto_balance_days": balance}}):
                with self.assertRaises(ValueError):
                    check_pto_balance("E003", "2026-11-07", "2026-11-08")

    def test_draft_has_no_send_or_mutation(self):
        result = draft_hr_email("E003", "PTO request", "Please review this request.")
        self.assertTrue(result["draft_only"])
        self.assertFalse(result["sent"])
        self.assertEqual(result["body"], "Please review this request.")
        self.assertEqual(lookup_employee_profile("E003")["employee"]["pto_balance_days"], 12)
        with self.assertRaises(ValueError):
            draft_hr_email("E003", "Injected\nHeader", "body")


if __name__ == "__main__":
    unittest.main()
