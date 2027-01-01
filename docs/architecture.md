# Architecture

The agent asks a fixed list of questions and turns free speech into checked values. A model reads the answers. Code makes every decision.

![The insurer's words are corrected, read, and checked before code saves a value and picks the next question](diagrams/architecture.svg)

## Parts

| File in `src/dental_agent` | Job |
|---|---|
| `fields.py` | The 17 questions, in order, and the kind of value each one needs |
| `conversation.py` | What to say next, what to save, and when to move on |
| `corrections.py`, `corrections.csv` | Phrases that speech recognition gets wrong |
| `readers.py` | Gemini, and the offline stand-in. Both return a raw value |
| `checks.py` | The form and range of each value, and amounts that contradict each other |
| `insurer.py` | A made-up patient and a scripted insurer |
| `voice.py` | Microphone, speech recognition, and a voice |
| `evaluate.py`, `answers.json` | 74 labeled answers, and a count of how many are read correctly |

## A call

![A call identifies the patient, asks 17 questions, and ends with a record](diagrams/call.svg)

The scripted, typed, and spoken modes share one loop, `run` in `cli.py`. The tests run that loop too, so a mode can't drift away from what is tested.

## What is checked

| Kind | Saved only if |
|---|---|
| Date | It is a real calendar date |
| Money | It is a number of zero or more |
| Percentage | It is a whole number from 0 to 100 |
| Status, yes or no, benefit period | It is one of the listed choices |
| Waiting periods and frequency | Every service has a limit |
| Remaining benefit | It is not more than the annual maximum |
| Deductible met | It is not more than the deductible |

A check can't tell that a well-formed value is wrong. If the insurer says $1,500 and the reader returns 1,000, the agent saves 1,000. Each value is therefore stored with the words it came from, so a person can compare them.

## Where data goes

| Mode | What leaves your computer |
|---|---|
| Default | Nothing |
| `--voice` | Nothing. The speech model is downloaded once |
| `--gemini` | Each question and answer, sent to Google with storage turned off. The patient's details are not sent, unless the insurer says them in an answer |

## From a prototype to real calls

| Need | Issue |
|---|---|
| Measured accuracy with the model | [#5](https://github.com/newking9088/dental_office_ai_agent/issues/5) |
| Natural turn-taking | [#11](https://github.com/newking9088/dental_office_ai_agent/issues/11) |
| A phone line, a disclosure that the caller is automated, and a handover to a person | [#12](https://github.com/newking9088/dental_office_ai_agent/issues/12) |
| Access control, an audit log, and agreements that cover patient data | Not planned in this prototype |
