"""Narrow, read-only synthetic HR operations. No sending or approval actions."""
from datetime import date, timedelta
from decimal import Decimal
import calendar
import json
import os
import re

from quantic.config import mock_directory


def employees():
    records = json.loads((mock_directory() / "employees.json").read_text())
    return {record["employee_id"]: record for record in records}


def lookup_employee_profile(employee_id: str):
    if not isinstance(employee_id, str) or not re.fullmatch(r"[A-Z0-9-]{1,32}", employee_id):
        raise ValueError("Select a valid synthetic employee ID")
    employee = employees().get(employee_id)
    if employee is None:
        return {"error": "unknown_employee", "message": "Select an employee from the synthetic roster."}
    return {"employee": employee, "synthetic": True, "as_of": os.environ.get("DEMO_AS_OF", "2026-11-01")}


def check_pto_balance(employee_id: str, start_date: str, end_date: str):
    profile = lookup_employee_profile(employee_id)
    if "error" in profile:
        return profile
    employee = profile["employee"]
    try:
        start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
        as_of = date.fromisoformat(profile["as_of"])
    except (TypeError, ValueError):
        raise ValueError("Use exact ISO dates such as 2026-11-09") from None
    if start < as_of or end < start or (end - start).days > 365:
        raise ValueError("Dates must be ordered, on/after the snapshot, and at most one year apart")
    holidays = json.loads((mock_directory() / "holidays.json").read_text())
    years = {date.fromisoformat(day).year for day in holidays}
    if set(range(start.year, end.year + 1)) - years:
        return {"error": "calendar_unavailable", "message": "The synthetic holiday calendar does not cover these dates."}
    work_days = set(employee["work_days"])
    if not work_days or not work_days <= set(range(7)):
        raise ValueError("Invalid synthetic work schedule")
    calendar_days = [start + timedelta(days=offset) for offset in range((end - start).days + 1)]
    charged = [day for day in calendar_days if day.weekday() in work_days and day.isoformat() not in holidays]
    requested = Decimal(len(charged))
    balance = Decimal(str(employee["pto_balance_days"]))
    if not balance.is_finite() or balance < 0:
        raise ValueError("Invalid synthetic PTO balance")
    business_day = lambda day: day.weekday() < 5 and day.isoformat() not in holidays
    notice = sum(business_day(as_of + timedelta(days=offset)) for offset in range(1, (start - as_of).days))
    required_notice = 10 if len(charged) >= 3 else 3
    blackout = []
    for day in charged:
        quarter_month = ((day.month - 1) // 3 + 1) * 3
        quarter_end = date(day.year, quarter_month, calendar.monthrange(day.year, quarter_month)[1])
        quarter_start = date(day.year, quarter_month - 2, 1)
        department = employee["department"].casefold()
        first_days = [quarter_start + timedelta(days=offset) for offset in range((day - quarter_start).days + 1)]
        last_days = [day + timedelta(days=offset) for offset in range((quarter_end - day).days + 1)]
        if ((department == "engineering" and day >= quarter_end - timedelta(days=13))
                or (department == "finance" and (day.month == 1 or sum(map(business_day, first_days)) <= 10))
                or (department == "sales" and sum(map(business_day, last_days)) <= 5)):
            blackout.append(day.isoformat())
    eligible = employee["employment_type"] in {"full_time", "part_time"}
    service_days = (start - date.fromisoformat(employee["hire_date"])).days
    return dict(
        employee_id=employee_id, synthetic=True, as_of=profile["as_of"],
        start_date=start.isoformat(), end_date=end.isoformat(),
        chargeable_dates=[day.isoformat() for day in charged],
        chargeable_days=str(requested), available_days=str(balance),
        remaining_days=str(balance - requested), balance_sufficient=requested <= balance,
        eligible_employment_type=eligible, service_days_at_start=service_days,
        ninety_day_wait_complete=service_days >= 90,
        business_days_notice=notice, required_business_days_notice=required_notice,
        standard_notice_met=notice >= required_notice, blackout_dates=blackout,
        manager_approval_required=True, approval_granted=False,
        future_accrual_included=False, policy_reference="POL-HR-001 version 2.4 sections 2,3,5,9",
        note="Guidance only. Retrieve the governing policies; illness/emergency exceptions require manager review.",
    )


def draft_hr_email(employee_id: str, subject: str, body: str):
    profile = lookup_employee_profile(employee_id)
    if "error" in profile:
        return profile
    if not isinstance(subject, str) or not 1 <= len(subject) <= 200 or "\n" in subject or "\r" in subject:
        raise ValueError("Subject must be one line, at most 200 characters")
    if not isinstance(body, str) or not 1 <= len(body) <= 6000:
        raise ValueError("Draft body must contain 1–6000 characters")
    employee = profile["employee"]
    manager = employees().get(employee["manager_id"])
    return dict(
        draft_only=True, sent=False, synthetic=True,
        recipient=manager["name"] if manager else "People Operations",
        subject=subject, body=body,
        note="Review this draft yourself. This tool cannot send messages or approve requests.",
    )
