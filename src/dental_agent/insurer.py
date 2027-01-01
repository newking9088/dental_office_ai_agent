"""A made-up patient and a scripted insurer for the demo."""

from .fields import FIELDS

OFFICE = "Example Dental"
PATIENT = {"name": "Maria Jones", "birth": "March 4, 1985", "member": "482913077"}

OPENING = [
    "Yes. Can I have the member ID and the date of birth?",
    "Thank you, I found her. How can I help?",
]
# More than one answer means that the agent has to ask again.
ANSWERS = {
    "eligibility.status": ["The patient is active and eligible for benefits."],
    "eligibility.effective_date": ["Coverage began on January 1st, 2026."],
    "eligibility.plan_type": ["It's a pee pee oh plan."],
    "benefits.annual_maximum": ["Please hold.", "The annual maximum is $1,500."],
    "benefits.remaining_maximum": ["They have $2,000 left.", "Sorry, $1,200 is left."],
    "benefits.deductible": ["The deductible is $50 per person."],
    "benefits.deductible_met": ["It has been fully met for this year."],
    "benefits.benefit_period": ["It follows the calendar year."],
    "coverage.preventive": ["Preventive is covered at 100%."],
    "coverage.basic": ["What was the member number again?", "Basic services are at 80%."],
    "coverage.major": ["Major services are covered at 50%."],
    "coverage.periodontics": ["Periodontal services are covered at 80%."],
    "coverage.endodontics": ["I don't have that in front of me."],
    "limitations.waiting_period": ["There is a 6-month waiting period for major services."],
    "limitations.frequency": ["Exams and cleanings twice per year, x-rays once every 3 years."],
    "limitations.missing_tooth": ["Yes, there is a missing tooth exclusion."],
    "limitations.pre_authorization": ["Pre-authorization is required over $300."],
}


class ScriptedInsurer:
    def __init__(self):
        self.opening = list(OPENING)
        self.answers = {key: list(lines) for key, lines in ANSWERS.items()}
        self.current = None

    def say(self, text):
        """Hear the agent, and work out which question it asked."""
        for field in FIELDS:
            if field.question in text:
                self.current = field.key

    def hear(self):
        """Return the next scripted line, or None to hang up."""
        lines = self.answers[self.current] if self.current else self.opening
        return lines.pop(0) if lines else None
