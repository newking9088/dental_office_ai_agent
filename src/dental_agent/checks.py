"""Checks on what the reader returns. A value is saved only if it passes.

A reader returns text, or a list of {"service", "limit"} for the "limits" kind. Nothing it
returns is ever run.
"""

import re
from datetime import date

CHOICES = {
    "status": {"active": "Active", "inactive": "Inactive"},
    "yes_no": {"yes": True, "no": False},
    "benefit_year": {
        "calendar year": "Calendar year",
        "fiscal year": "Fiscal year",
        "contract year": "Contract year",
    },
}


def _money(text):
    if not re.fullmatch(r"\$?\d{1,3}(,?\d{3})*(\.\d{1,2})?", text):
        return None
    return float(text.strip("$").replace(",", ""))


def _percent(text):
    match = re.fullmatch(r"(\d{1,3})\s*%?", text)
    return int(match[1]) if match and int(match[1]) <= 100 else None


def _date(text):
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return None


def _plan(text):
    return text if re.fullmatch(r"[A-Za-z][A-Za-z0-9 +&/-]{1,39}", text) else None


def _limits(items):
    """Return {service: limit}, or None if any part is missing."""
    if not isinstance(items, list) or not items:
        return None
    result = {}
    for item in items:
        if not isinstance(item, dict):
            return None
        service, limit = item.get("service"), item.get("limit")
        if not all(isinstance(part, str) and part.strip() for part in (service, limit)):
            return None
        result[service.strip()] = limit.strip()
    return result


def check(kind, raw):
    """Return the value to save, or None if the answer did not hold a usable one."""
    if kind == "limits":
        return _limits(raw)
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if kind in CHOICES:
        return CHOICES[kind].get(text.lower())
    return {"money": _money, "percent": _percent, "date": _date, "plan": _plan}[kind](text)


def conflict(key, value, saved):
    """Say how a value contradicts one that is already saved, or return None."""
    for part, whole, words in (
        ("benefits.remaining_maximum", "benefits.annual_maximum", "annual maximum"),
        ("benefits.deductible_met", "benefits.deductible", "deductible"),
    ):
        if key == part and saved.get(whole) is not None and value > saved[whole]:
            return f"I have ${saved[whole]:,.0f} for the {words}, so ${value:,.0f} looks too high."
    return None
