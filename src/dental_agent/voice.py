"""Microphone and speakers. Speech is recognized and spoken on this computer.

The agent listens only after it has finished speaking, so you can't interrupt it.
"""

import queue
import re

RATE = 16_000
BLOCK = RATE // 10  # a tenth of a second
QUIET_BLOCKS = 12  # this much silence ends a turn
LONGEST = 600  # blocks in one turn


def spoken(text):
    """Rewrite numbers so that a voice reads them one digit at a time."""
    return re.sub(r"\b\d{5,}\b", lambda match: ", ".join(match[0]), text)


def take_turn(blocks, threshold):
    """Collect blocks from the first loud one until a pause. `blocks` yields (loudness, sound)."""
    turn, quiet = [], 0
    for loudness, sound in blocks:
        if not turn and loudness < threshold:
            continue
        turn.append(sound)
        quiet = quiet + 1 if loudness < threshold else 0
        if quiet == QUIET_BLOCKS or len(turn) == LONGEST:
            break
    return turn


class Voice:
    def __init__(self, model="base.en"):
        try:
            import numpy
            import pyttsx3
            import sounddevice
            from faster_whisper import WhisperModel
        except ImportError as error:
            raise SystemExit("Voice is not installed. Add --extra voice.") from error
        self.numpy, self.speech, self.sound = numpy, pyttsx3, sounddevice
        print("Loading speech recognition. The first run downloads about 150 MB.")
        self.whisper = WhisperModel(model, device="cpu", compute_type="int8")
        print("Stay quiet for a second, to measure the background noise.")
        noise = sounddevice.rec(RATE, samplerate=RATE, channels=1, dtype="float32", blocking=True)
        self.threshold = max(4 * self._loudness(noise), 0.01)

    def _loudness(self, sound):
        return float(self.numpy.sqrt(self.numpy.mean(sound**2)))

    def transcribe(self, sound):
        """Return the words in a recording, an array of samples at 16 kHz."""
        hint = "A call about dental insurance: PPO, DHMO, deductible, endodontic, periodontal."
        parts, _ = self.whisper.transcribe(sound, language="en", initial_prompt=hint)
        return " ".join(part.text.strip() for part in parts)

    def say(self, text):
        # A new engine for each sentence: reusing one can stop after the first.
        engine = self.speech.init()
        engine.say(spoken(text))
        engine.runAndWait()

    def hear(self):
        waiting = queue.Queue()

        def blocks():
            while True:
                sound = waiting.get()
                yield self._loudness(sound), sound

        with self.sound.InputStream(
            samplerate=RATE, channels=1, dtype="float32", blocksize=BLOCK,
            callback=lambda data, *_: waiting.put(data[:, 0].copy()),
        ):  # fmt: skip
            turn = take_turn(blocks(), self.threshold)
        return self.transcribe(self.numpy.concatenate(turn))
