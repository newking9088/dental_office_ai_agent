"""The conversation. Code decides what to ask next and what to save. The reader only reads."""

import re
from datetime import datetime, timezone

from .checks import check, conflict
from .corrections import correct, load
from .fields import BY_KEY, FIELDS

TRIES = 3
INTRO = {
    "benefits": "Now for benefits. ",
    "coverage": "Let's go over coverage. ",
    "limitations": "Last, the limitations. ",
}
WAIT = r"\b(please hold|hold on|(one|just a) (moment|second|minute)|bear with me)\b"
UNKNOWN = (
    r"\b(don't|do not|can't|cannot) (know|see|find|tell)\b|\bnot (listed|sure)\b"
    r"|\b(don't|do not) have (that|this|it|access)\b"
)
ASKS = r"\?|^(what|who|can|could|may|would|i need|i'll need|and the)\b"


class Conversation:
    def __init__(self, patient, office, reader, corrections=None):
        self.patient, self.office, self.reader = patient, office, reader
        self.corrections = load() if corrections is None else corrections
        self.saved, self.answers, self.follow_up = {}, {}, {}
        self.given, self.tries = set(), 0
        self.current = None  # the field being asked about
        self.done = False
        self.notes = []  # what changed in the last turn, for the screen

    def start(self):
        return (
            f"Hello, this is an automated assistant calling from {self.office} about our patient "
            f"{self.patient['name']}. Can you help me verify dental coverage?"
        )

    def reply(self, heard):
        """Take what the insurer said, and return what the agent says next."""
        self.notes = []
        text, changed = correct(heard.strip(), self.corrections)
        self.notes += [f"corrected '{old}' to '{new}'" for old, new in changed]
        return self._ask(text) if self.current else self._identify(text)

    # Before the questions: say who the patient is

    def _details(self, text):
        """Answer a question about the patient, or return None if there is none."""
        text = text.lower()
        if not re.search(ASKS, text):
            return None
        parts = []
        for name, pattern, words in (
            ("name", r"\b(patient|patient's|full|last|first) name\b|^what name", "The name is"),
            ("birth", r"\b(birth|dob|birthday)\b", "The date of birth is"),
            ("member", r"\b(member|subscriber)\b|\bid\b", "The member number is"),
        ):
            if re.search(pattern, text):
                self.given.add(name)
                parts.append(f"{words} {self.patient[name]}.")
        return " ".join(parts) or None

    def _identify(self, text):
        details = self._details(text)
        if details:
            return details
        if re.search(WAIT, text.lower()):
            return "Of course, I'll wait."
        ready = check("yes_no", self.reader.read("ready", "Can you help?", text))
        if ready is False:
            self.done = True
            self.follow_up = dict.fromkeys(BY_KEY, "The insurer could not help on this call")
            return "I understand. We will call back another time. Goodbye."
        if ready and {"birth", "member"} <= self.given:
            self.current = FIELDS[0]
            return f"Thank you. {self.current.question}"
        return "What do you need from me to find the patient?"

    # The 17 questions

    def _ask(self, text):
        field = self.current
        details = self._details(text)
        if details:
            return f"{details} {field.question}"
        if re.search(UNKNOWN, text.lower()):
            return self._skip("The insurer did not have the answer")

        raw = self.reader.read(field.kind, field.question, text)
        if field.key == "benefits.deductible_met" and raw == "all":
            whole = self.saved.get("benefits.deductible")
            raw = None if whole is None else f"{whole:.2f}"
        value = check(field.kind, raw)
        problem = None if value is None else conflict(field.key, value, self.saved)
        if value is not None and not problem:
            self.saved[field.key], self.answers[field.key] = value, text
            self.notes.append(f"saved {field.key} = {show(field.kind, value)}")
            return self._next()

        if not problem and re.search(WAIT, text.lower()):
            return "Of course, I'll wait."
        self.tries += 1
        if self.tries == TRIES:
            return self._skip(problem or f"No clear answer after {TRIES} tries")
        return f"{problem or 'Sorry, I did not get that.'} {field.question}"

    def _skip(self, reason):
        self.follow_up[self.current.key] = reason
        self.notes.append(f"left {self.current.key} for follow-up")
        return "No problem, I'll note that. " + self._next()

    def _next(self):
        self.tries, last = 0, self.current
        place = FIELDS.index(last) + 1
        if place == len(FIELDS):
            self.done = True
            return "That's everything. Thank you for your help. Goodbye."
        self.current = FIELDS[place]
        intro = INTRO[self.current.category] if self.current.category != last.category else ""
        return intro + self.current.question

    def record(self):
        """The result. Each value comes with the words it was read from."""
        reached = self.saved.keys() | self.follow_up.keys()
        missing = {f.key: "The call ended first" for f in FIELDS if f.key not in reached}
        return {
            "patient": self.patient,
            "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "reader": self.reader.name,
            "complete": len(self.saved) == len(FIELDS),
            "fields": {
                key: {"value": value, "answer": self.answers[key]}
                for key, value in self.saved.items()
            },
            "follow_up": self.follow_up | missing,
        }


def show(kind, value):
    """Write a value the way a person would read it."""
    if kind == "money":
        return f"${value:,.0f}" if value == int(value) else f"${value:,.2f}"
    if kind == "percent":
        return f"{value}%"
    if kind == "yes_no":
        return "Yes" if value else "No"
    if kind == "limits":
        return "; ".join(f"{service}: {limit}" for service, limit in value.items())
    return value


def summary(record):
    """The saved record as lines of text."""
    lines = [f"Saved {len(record['fields'])} of {len(FIELDS)} fields"]
    for key, item in record["fields"].items():
        lines.append(f"  {key:<30}{show(BY_KEY[key].kind, item['value'])}")
    if record["follow_up"]:
        lines.append("Needs follow-up")
        lines += [f"  {key:<30}{reason}" for key, reason in record["follow_up"].items()]
    return "\n".join(lines)
