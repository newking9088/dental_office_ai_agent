"""The 17 fields the agent asks about, in order."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    category: str
    name: str
    kind: str  # how the answer is read and checked, see checks.py
    question: str

    @property
    def key(self):
        return f"{self.category}.{self.name}"


def _coverage(name, service):
    question = f"What is the coverage percentage for {service} services?"
    return Field("coverage", name, "percent", question)


FIELDS = [
    Field("eligibility", "status", "status", "What is the patient's current eligibility status?"),
    Field("eligibility", "effective_date", "date", "What is the effective date of coverage?"),
    Field("eligibility", "plan_type", "plan", "What type of plan does the patient have?"),
    Field("benefits", "annual_maximum", "money", "What is the annual maximum benefit?"),
    Field("benefits", "remaining_maximum", "money", "How much of the annual maximum is left?"),
    Field("benefits", "deductible", "money", "What is the deductible?"),
    Field("benefits", "deductible_met", "money", "How much of the deductible has been met?"),
    Field("benefits", "benefit_period", "benefit_year", "What is the benefit period?"),
    _coverage("preventive", "preventive"),
    _coverage("basic", "basic"),
    _coverage("major", "major"),
    _coverage("periodontics", "periodontal"),
    _coverage("endodontics", "endodontic"),
    Field("limitations", "waiting_period", "limits", "Are there any waiting periods?"),
    Field("limitations", "frequency", "limits", "How often is each service covered?"),
    Field("limitations", "missing_tooth", "yes_no", "Is there a missing tooth clause?"),
    Field("limitations", "pre_authorization", "yes_no", "Is pre-authorization required?"),
]
BY_KEY = {field.key: field for field in FIELDS}
