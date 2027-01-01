"""Measure how often each kind of answer is read correctly.

answers.json holds made-up answers with the value a person would write down. A null means
that the answer does not say, so the agent should ask again.
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .checks import check
from .fields import BY_KEY
from .readers import GeminiReader, OfflineReader, ReaderError

ANSWERS = Path(__file__).with_name("answers.json")
NUMBERS = {
    "once": "1", "one": "1", "twice": "2", "two": "2", "three": "3", "six": "6", "twelve": "12",
}  # fmt: skip


def _plain(words):
    """Reduce a service or limit to the parts that matter, such as 2 per year."""
    words = re.findall(r"[a-z]+|\d+", words.lower())
    words = [NUMBERS.get(word, word.rstrip("s")) for word in words]
    skip = {"calendar", "time", "service", "a", "waiting", "period"}
    text = " ".join("per" if word == "every" else word for word in words if word not in skip)
    return text.replace("annually", "per year").replace("12 month", "1 year")


def same(found, expected):
    if isinstance(found, dict) and isinstance(expected, dict):
        pairs = [{_plain(k): _plain(v) for k, v in side.items()} for side in (found, expected)]
        return pairs[0] == pairs[1]
    return (
        type(found) is type(expected)
        and found == expected
        or (
            isinstance(found, float) and not isinstance(expected, (bool, str)) and found == expected
        )
    )


def read(reader, key, answer):
    field = BY_KEY[key]
    raw = reader.read(field.kind, field.question, answer)
    return raw if key == "benefits.deductible_met" and raw == "all" else check(field.kind, raw)


def evaluate(reader, answers, workers=1):
    """Return one row for each answer: key, answer, expected, found, correct."""
    cases = [(key, *case) for key, group in answers.items() for case in group]
    with ThreadPoolExecutor(workers) as pool:
        found = list(pool.map(lambda case: read(reader, case[0], case[1]), cases))
    return [(*case, value, same(value, case[2])) for case, value in zip(cases, found)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gemini", action="store_true", help="read answers with Gemini")
    parser.add_argument("--save", type=Path, help="write the rows to this file")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        reader = GeminiReader() if args.gemini else OfflineReader()
        answers = json.loads(ANSWERS.read_text(encoding="utf-8"))
        rows = evaluate(reader, answers, workers=4 if args.gemini else 1)
    except ReaderError as error:
        sys.exit(str(error))

    kinds = defaultdict(list)
    for key, _, _, _, correct in rows:
        kinds[key].append(correct)
    for key, results in kinds.items():
        print(f"{key:<30}{sum(results)} of {len(results)}")
    wrong = [row for row in rows if not row[4]]
    # Saving a wrong value is worse than asking again, so the two are counted apart.
    saved = sum(row[3] is not None for row in wrong)
    print(f"\nReader: {reader.name}")
    print(f"Correct: {len(rows) - len(wrong)} of {len(rows)}")
    print(
        f"Wrong value saved: {saved}. Asked again when the answer was there: {len(wrong) - saved}"
    )
    for key, answer, expected, value, _ in wrong:
        print(f"  {key}: {answer!r} gave {value!r}, expected {expected!r}")
    if args.save:
        names = ("field", "answer", "expected", "found", "correct")
        args.save.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps([dict(zip(names, row)) for row in rows], indent=2)
        args.save.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
