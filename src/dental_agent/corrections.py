"""Replace phrases that speech recognition often gets wrong. The list is a file you can edit."""

import csv
import re
from pathlib import Path

DEFAULT = Path(__file__).with_name("corrections.csv")


def load(path=DEFAULT):
    with open(path, encoding="utf-8", newline="") as file:
        return [(row["misheard"], row["correction"]) for row in csv.DictReader(file)]


def correct(text, phrases):
    """Return the corrected text and the phrases that were replaced."""
    changed = []
    for misheard, correction in phrases:
        pattern = rf"\b{re.escape(misheard)}\b"
        text, count = re.subn(pattern, lambda _, word=correction: word, text, flags=re.IGNORECASE)
        if count:
            changed.append((misheard, correction))
    return text, changed
