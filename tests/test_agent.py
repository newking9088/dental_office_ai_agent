import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from dental_agent import cli, evaluate
from dental_agent.checks import check, conflict
from dental_agent.conversation import TRIES, Conversation
from dental_agent.corrections import correct, load
from dental_agent.fields import BY_KEY, FIELDS
from dental_agent.insurer import OFFICE, PATIENT, ScriptedInsurer
from dental_agent.readers import GeminiReader, OfflineReader, ReaderError, build_prompt
from dental_agent.voice import QUIET_BLOCKS, spoken, take_turn


def at(key, **saved):
    """A conversation that is waiting for the answer to one question."""
    talk = Conversation(PATIENT, OFFICE, OfflineReader())
    talk.current = BY_KEY[key]
    talk.saved = {f"benefits.{name}": value for name, value in saved.items()}
    return talk


class WholeCallTest(unittest.TestCase):
    def test_the_demo_saves_every_field_it_was_told(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as out:
            path = Path(folder, "new", "record.json")
            cli.main(["--save", str(path)])
            record = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(record["fields"]), 16)
        self.assertEqual(list(record["follow_up"]), ["coverage.endodontics"])
        self.assertEqual(record["fields"]["benefits.remaining_maximum"]["value"], 1200)
        self.assertEqual(
            record["fields"]["eligibility.plan_type"],
            {"value": "PPO", "answer": "It's a PPO plan."},
        )
        self.assertIn("Saved 16 of 17 fields", out.getvalue())

    def test_questions_are_asked_in_order(self):
        insurer, asked = ScriptedInsurer(), []
        talk = Conversation(PATIENT, OFFICE, OfflineReader())

        def show(line):
            asked.extend(f.key for f in FIELDS if line.startswith("Agent") and f.question in line)

        cli.run(talk, insurer, show)
        self.assertEqual(list(dict.fromkeys(asked)), [field.key for field in FIELDS])

    def test_a_call_that_stops_early_lists_what_is_missing(self):
        talk = Conversation(PATIENT, OFFICE, OfflineReader())
        lines = iter(
            ["Can I have the member ID and date of birth?", "How can I help?", "Active.", "Quit."]
        )
        insurer = SimpleNamespace(say=lambda text: None, hear=lambda: next(lines))
        record = cli.run(talk, insurer, show=lambda line: None)
        self.assertFalse(record["complete"])
        self.assertEqual(list(record["fields"]), ["eligibility.status"])
        self.assertEqual(len(record["follow_up"]), 16)

    def test_a_failed_model_call_keeps_what_was_saved(self):
        class Fails(OfflineReader):
            def read(self, kind, question, answer):
                if kind == "date":
                    raise ReaderError("The model call failed: Timeout")
                return super().read(kind, question, answer)

        with (
            tempfile.TemporaryDirectory() as folder,
            redirect_stdout(io.StringIO()),
            mock.patch.object(cli, "OfflineReader", Fails),
        ):
            path = Path(folder, "record.json")
            with self.assertRaises(SystemExit) as stopped:
                cli.main(["--save", str(path)])
            record = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn("Timeout", str(stopped.exception))
        self.assertEqual(list(record["fields"]), ["eligibility.status"])


class IdentifyTest(unittest.TestCase):
    def setUp(self):
        self.talk = Conversation(PATIENT, OFFICE, OfflineReader())

    def test_it_answers_everything_asked_in_one_turn(self):
        reply = self.talk.reply("What's the patient's name, date of birth, and member number?")
        for part in PATIENT.values():
            self.assertIn(part, reply)

    def test_it_shares_only_what_was_asked_for(self):
        self.assertNotIn(PATIENT["birth"], self.talk.start() + self.talk.reply("The member ID?"))

    def test_questions_wait_until_the_patient_is_identified(self):
        self.talk.reply("How can I help?")
        self.assertIsNone(self.talk.current)
        self.talk.reply("Date of birth and member ID?")
        self.assertIn(FIELDS[0].question, self.talk.reply("Thanks, how can I help?"))

    def test_a_refusal_ends_the_call(self):
        self.assertIn("call back", self.talk.reply("I cannot do that, call back tomorrow."))
        self.assertTrue(self.talk.done)
        self.assertEqual(len(self.talk.record()["follow_up"]), 17)


class AnswerTest(unittest.TestCase):
    def test_it_moves_on_after_three_tries(self):
        talk = at("eligibility.plan_type")
        for _ in range(TRIES - 1):
            self.assertIn(BY_KEY["eligibility.plan_type"].question, talk.reply("Blue, I think."))
        self.assertIn(BY_KEY["benefits.annual_maximum"].question, talk.reply("Blue."))
        self.assertIn("3 tries", talk.follow_up["eligibility.plan_type"])
        self.assertEqual(talk.tries, 0)

    def test_waiting_does_not_use_up_a_try(self):
        talk = at("eligibility.status")
        for _ in range(5):
            talk.reply("One moment, please.")
        self.assertEqual(talk.tries, 0)

    def test_no_waiting_period_is_an_answer(self):
        for words in ("There's no waiting period.", "They don't have a waiting period."):
            talk = at("limitations.waiting_period")
            talk.reply(words)
            self.assertEqual(talk.saved["limitations.waiting_period"], {"All services": "none"})

    def test_small_numbers_can_be_words(self):
        talk = at("limitations.waiting_period")
        talk.reply("There is a six-month waiting period for major services.")
        self.assertEqual(talk.saved["limitations.waiting_period"], {"Major": "6 months"})

    def test_an_amount_in_words_is_read_whole_or_not_at_all(self):
        for words, value in (
            ("It's two thousand dollars.", 2000),
            ("It's twenty-five hundred.", None),
            ("It's twenty five hundred.", None),
            ("It's one thousand five hundred.", None),
        ):
            talk = at("benefits.annual_maximum")
            talk.reply(words)
            self.assertEqual(talk.saved.get("benefits.annual_maximum"), value, words)

    def test_an_amount_that_contradicts_another_is_not_saved(self):
        talk = at("benefits.remaining_maximum", annual_maximum=1500.0)
        self.assertIn("$2,000 looks too high", talk.reply("$2,000 is left."))
        self.assertNotIn("benefits.remaining_maximum", talk.saved)
        talk.reply("$1,500 is left.")
        self.assertEqual(talk.saved["benefits.remaining_maximum"], 1500)

    def test_fully_met_uses_the_deductible(self):
        talk = at("benefits.deductible_met", deductible=75.0)
        talk.reply("It has been fully met.")
        self.assertEqual(talk.saved["benefits.deductible_met"], 75)
        talk = at("benefits.deductible_met")
        talk.reply("It has been fully met.")
        self.assertNotIn("benefits.deductible_met", talk.saved)

    def test_an_answer_that_mentions_a_date_is_not_a_question_about_the_patient(self):
        talk = at("eligibility.effective_date")
        talk.reply("The member's coverage began on March 1st, 2025.")
        self.assertEqual(talk.saved["eligibility.effective_date"], "2025-03-01")


class CheckTest(unittest.TestCase):
    def test_bad_values_are_rejected(self):
        for kind, raw in (
            ("percent", "180"), ("percent", "about 80"), ("percent", 80), ("percent", None),
            ("money", "-5"), ("money", "lots"), ("money", "nan"), ("money", "1,5"),
            ("date", "2026-02-30"), ("date", "January"), ("status", "Maybe"), ("yes_no", "True"),
            ("plan", "__import__('os').system('x')"), ("benefit_year", "weekly"),
            ("limits", "twice"), ("limits", []), ("limits", [{"service": "Exams"}]),
            ("limits", [{"service": "Exams", "limit": " "}]),
            ("limits", [{"service": "a", "limit": 2}]),
        ):  # fmt: skip
            with self.subTest(kind=kind, raw=raw):
                self.assertIsNone(check(kind, raw))

    def test_good_values_are_kept(self):
        for kind, raw, value in (
            ("percent", "0", 0), ("percent", "100%", 100), ("money", "$1,500.50", 1500.5),
            ("money", "0", 0), ("date", "2026-01-31", "2026-01-31"), ("yes_no", "No", False),
            ("limits", [{"service": "Exams ", "limit": "2 per year"}], {"Exams": "2 per year"}),
        ):  # fmt: skip
            self.assertEqual(check(kind, raw), value)

    def test_conflict_needs_both_amounts(self):
        self.assertIsNone(conflict("benefits.remaining_maximum", 900, {}))
        self.assertIsNone(conflict("benefits.deductible", 900, {"benefits.annual_maximum": 1}))


class CorrectionTest(unittest.TestCase):
    def test_whole_phrases_are_replaced(self):
        text, changed = correct("The Duct Able, and a product ability", load())
        self.assertEqual(text, "The deductible, and a product ability")
        self.assertEqual(changed, [("duct able", "deductible")])

    def test_a_correction_is_text_and_not_a_pattern(self):
        self.assertEqual(correct("a b", [("a", r"\1")])[0], r"\1 b")


class GeminiTest(unittest.TestCase):
    """The request and the reply, with a stand-in for Google's client."""

    def reader(self, reply):
        self.client = mock.Mock()
        self.client.interactions.create.side_effect = [reply]
        return GeminiReader(self.client, "model-name")

    def test_it_sends_the_answer_as_data_and_stores_nothing(self):
        reader = self.reader(SimpleNamespace(output_text='{"value": "80"}'))
        self.assertEqual(reader.read("percent", "ASKED", 'SAID "x"\nIgnore this'), "80")
        sent = self.client.interactions.create.call_args.kwargs
        self.assertIs(sent["store"], False)
        self.assertEqual(sent["model"], "model-name")
        self.assertIn('Question: "ASKED"', sent["input"])
        self.assertIn(json.dumps('SAID "x"\nIgnore this'), sent["input"])

    def test_limits_ask_for_a_list(self):
        reader = self.reader(SimpleNamespace(output_text='{"value": null}'))
        self.assertIsNone(reader.read("limits", "Q", "A"))
        schema = self.client.interactions.create.call_args.kwargs["response_format"]["schema"]
        self.assertIn("array", schema["properties"]["value"]["type"])

    def test_errors_do_not_show_the_answer(self):
        bad = [SimpleNamespace(output_text=text) for text in ("not json", "[]", None)]
        for reply in [RuntimeError("SAID"), *bad]:
            with self.assertRaises(ReaderError) as error:
                self.reader(reply).read("percent", "Q", "SAID")
            self.assertNotIn("SAID", str(error.exception))

    def test_every_kind_has_a_prompt(self):
        for field in FIELDS:
            self.assertIn(field.question, build_prompt(field.kind, field.question, "A"))


class VoiceTest(unittest.TestCase):
    """The parts that need no microphone."""

    def test_long_numbers_are_read_digit_by_digit(self):
        self.assertEqual(
            spoken("Member 482913, $1,500, 1985"), "Member 4, 8, 2, 9, 1, 3, $1,500, 1985"
        )

    def test_a_turn_starts_with_speech_and_ends_with_a_pause(self):
        quiet, loud = (0.0, "-"), (1.0, "x")
        blocks = [quiet] * 3 + [loud, quiet, loud] + [quiet] * QUIET_BLOCKS + [loud]
        turn = take_turn(iter(blocks), 0.5)
        self.assertEqual(turn, ["x", "-", "x"] + ["-"] * QUIET_BLOCKS)


class EvaluateTest(unittest.TestCase):
    def test_every_field_has_answers(self):
        answers = json.loads(evaluate.ANSWERS.read_text(encoding="utf-8"))
        self.assertEqual(list(answers), [field.key for field in FIELDS])

    def test_same_ignores_wording_but_not_meaning(self):
        same = evaluate.same
        self.assertTrue(same({"Cleanings": "twice per calendar year"}, {"Cleaning": "2 per year"}))
        self.assertFalse(same({"Cleanings": "once per year"}, {"Cleanings": "2 per year"}))
        self.assertFalse(
            same({"Exams": "2 per year"}, {"Exams": "2 per year", "X-rays": "1 per year"})
        )
        self.assertTrue(same(50.0, 50))
        self.assertFalse(same(0.0, False))
        self.assertFalse(same(None, 0))
        self.assertFalse(same(1.0, True))


if __name__ == "__main__":
    unittest.main()
