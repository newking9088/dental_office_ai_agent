"""Run a verification call: scripted, typed, or spoken."""

import argparse
import json
import sys
from pathlib import Path

from .conversation import Conversation, summary
from .insurer import OFFICE, PATIENT, ScriptedInsurer
from .readers import GeminiReader, OfflineReader, ReaderError

QUIT = {"quit", "goodbye", "bye"}


class Keyboard:
    """You play the insurer by typing."""

    echo = False

    def say(self, text):
        pass

    def hear(self):
        try:
            return input("You:     ")
        except EOFError:
            return None


def run(conversation, insurer, show=print):
    """Hold one call. `insurer` says what it hears and hears what it says: see voice.py."""
    words = conversation.start()
    while True:
        show(f"Agent:   {words}")
        insurer.say(words)
        if conversation.done:
            break
        heard = insurer.hear()
        if heard is None or heard.strip().lower().strip(".!") in QUIT:
            break
        if getattr(insurer, "echo", True):
            show(f"Insurer: {heard}")
        words = conversation.reply(heard)
        for note in conversation.notes:
            show(f"         [{note}]")
    return conversation.record()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="dental-agent", description=__doc__)
    how = parser.add_mutually_exclusive_group()
    how.add_argument("--type", action="store_true", help="play the insurer by typing")
    how.add_argument("--voice", action="store_true", help="play the insurer by speaking")
    parser.add_argument("--gemini", action="store_true", help="read answers with Gemini")
    parser.add_argument("--save", type=Path, default=Path("results/record.json"), metavar="FILE")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        reader = GeminiReader() if args.gemini else OfflineReader()
    except ReaderError as error:
        sys.exit(str(error))
    conversation = Conversation(PATIENT, OFFICE, reader)
    if args.type:
        insurer = Keyboard()
    elif args.voice:
        from .voice import Voice

        insurer = Voice()
    else:
        insurer = ScriptedInsurer()
    if args.type or args.voice:
        print("You are the insurer. Ask for the member number and the date of birth, then offer")
        print("to help. Say or type quit to stop.\n")

    failed = None
    try:
        record = run(conversation, insurer)
    except (ReaderError, KeyboardInterrupt) as error:
        failed, record = str(error) or "Stopped", conversation.record()
    args.save.parent.mkdir(parents=True, exist_ok=True)
    args.save.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"\n{summary(record)}\n\nRecord: {args.save}")
    if failed:
        sys.exit(f"The call ended early. {failed}")
