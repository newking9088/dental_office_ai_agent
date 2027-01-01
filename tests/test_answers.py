import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class FakeChat:
    """Returns a fixed answer and keeps the prompts, in place of the real model."""

    def __init__(self, answer):
        self.answer, self.prompts = answer, []

    def send_message(self, message):
        self.prompts.append(message["text"])
        return SimpleNamespace(text=self.answer)


chat = FakeChat("None")
sys.modules["llm"] = SimpleNamespace(initialize_llm=lambda: chat)

from flow import ConversationFlowManager, verify_patient  # noqa: E402
from verification import InsuranceVerification, parse_frequencies  # noqa: E402

PATIENT = {
    "first_name": "Maria",
    "last_name": "Jones",
    "date_of_birth": "1..2..1990",
    "member_number": "123456789",
}


class AnswersTest(unittest.TestCase):
    def setUp(self):
        chat.prompts.clear()
        self.verification = InsuranceVerification("Example Dental", PATIENT)
        self.flow = ConversationFlowManager(self.verification, PATIENT)

    def answer(self, text):
        chat.answer = text

    def test_code_in_an_answer_does_not_run(self):
        with mock.patch("os.system") as system:
            self.answer("__import__('os').system('echo unsafe')")
            result = self.verification.extract_frequency("twice a year", "How often?")
        system.assert_not_called()
        self.assertEqual(result, {"Original Response": "twice a year"})

    def test_frequencies_are_read_from_json_or_a_python_dictionary(self):
        expected = {"Cleanings": "twice per year"}
        for text in (
            '{"Cleanings": "twice per year"}',
            "{'Cleanings': 'twice per year'}",
            '```json\n{"Cleanings": "twice per year"}\n```',
        ):
            self.assertEqual(parse_frequencies(text), expected)
        for text in ("None", "[1, 2]", '{"Cleanings": 2}', "not data"):
            self.assertIsNone(parse_frequencies(text))

    def test_every_field_sends_the_question_and_the_answer_in_the_right_places(self):
        self.answer("None")
        for category, fields in self.verification.extraction_functions.items():
            for field, extract in fields.items():
                with self.subTest(field=f"{category}.{field}"):
                    chat.prompts.clear()
                    extract("SPOKEN", "ASKED")
                    prompt = chat.prompts[0]
                    self.assertIn('Question: "ASKED"', prompt)
                    self.assertIn('Response: "SPOKEN"', prompt)

    def test_consent_sends_the_question_and_the_answer_in_the_right_places(self):
        verify_patient.verification_asked = True
        self.answer("True")
        question, started = self.flow.process_response("Sure, go ahead", self.verification)
        self.assertTrue(started)
        self.assertEqual(question, "What is the patient's current eligibility status?")
        self.assertIn('Response: "Sure, go ahead"', chat.prompts[0])

    def test_active_patients_are_labeled_active_in_the_examples(self):
        self.answer("Active")
        self.verification.extract_status("Yes", "Status?")
        for line in chat.prompts[0].splitlines():
            if line.strip().endswith('-> "Inactive"'):
                self.assertNotIn("active coverage", line)

    def test_numbers_out_of_range_or_unclear_are_not_saved(self):
        for text, expected in (("80", 80), ("180", None), ("None", None), ("about 80", None)):
            self.answer(text)
            self.assertEqual(self.verification.extract_percentage("x", "y"), expected)

    def test_the_flow_asks_for_all_17_fields(self):
        answers = {
            "extract_status": "Active", "extract_date": "01/01/2026", "extract_amount": "50",
            "extract_percentage": "80", "extract_plan_type": "PPO", "extract_period": "6 months",
            "extract_frequency": '{"Cleanings": "yearly"}', "extract_boolean": "True",
        }
        self.flow.is_patient_info_phase = False
        self.flow.get_next_question()
        replies = []
        for fields in list(self.verification.extraction_functions.values()):
            for extract in fields.values():
                self.answer(answers[extract.__name__])
                replies.append(self.flow.process_response("An answer", self.verification)[0])
        self.assertEqual(len(replies), 17)
        self.assertEqual(replies[-1], "Verification complete!")
        data = self.verification.verification_data
        self.assertFalse([f for c in data.values() for f, value in c.items() if value is None])


if __name__ == "__main__":
    unittest.main()
