# Dental insurance verification agent

Before a visit, a dental office calls the insurer to ask what the patient's plan covers. This prototype holds that conversation by voice: it answers questions about the patient, asks for 17 coverage details, and writes down the answers as structured data.

It runs on one computer with a microphone and speakers, and uses made-up patients. It has never called an insurer.

## How it works

![Speech recognition, conversation, and verification parts of the agent](ai_agent_architecture.png)

The diagram shows the original design. This is what the code does:

1. **Listen.** Whisper turns speech into text on the local computer.
2. **Correct.** If you supply a list of often misheard phrases, the agent looks for a close match with FAISS.
3. **Decide what comes next.** Code, not the model, holds the order of questions: eligibility, benefits, coverage, then limitations. It moves on only when the current field has a value.
4. **Extract.** Gemini reads each answer and returns one value. Code rejects a percentage outside 0 to 100, an amount that is not a number, and a date that is not in date form.
5. **Speak.** Coqui TTS reads the next question aloud. Member numbers are read digit by digit.

| Category | Fields |
|---|---|
| Eligibility | status, effective date, plan type |
| Benefits | annual maximum, remaining maximum, deductible, deductible met, benefit period |
| Coverage | preventive, basic, major, periodontics, endodontics |
| Limitations | waiting period, frequency, missing tooth clause, pre-authorization |

## Limits

- **The model needs replacing.** The code calls `gemini-1.5-flash-8b` through a library that Google no longer maintains. Until both are updated, a full conversation may not run.
- **No phone line.** The agent uses the local microphone. It does not place or receive calls.
- **No accuracy figures.** How often each field is read correctly has not been measured.
- **No database.** If you say "quit", results are saved to `verification_results.json`. A completed conversation is only printed.
- **You can't interrupt it.** The check for someone speaking over the agent does not work.
- **Not ready for real patients.** The agent prints every answer to the screen, sends answers to Google, and has no access control or audit log.

The [open issues](../../issues) track the first and third.

## Run it

You need Python 3.10, a microphone, speakers, and a [Google API key](https://aistudio.google.com/apikey). The speech models are downloaded on first use.

On Ubuntu or Debian, install the audio libraries first with `sudo apt-get install python3-pyaudio portaudio19-dev`. On macOS, use `brew install portaudio`.

```bash
git clone https://github.com/newking9088/dental_office_ai_agent.git
cd dental_office_ai_agent
python3.10 -m venv .venv
source .venv/bin/activate    # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Copy `api_key_example.env` to `.env`, put your key in it, and start the agent:

```bash
python main.py
```

You play the insurer. Ask for the patient's name, date of birth, and member number, then offer to help.

To correct misheard phrases, add a `correction_lookup.csv` with the columns `misheard`, `correction`, and `context`. The context is `patient information` or `insurance verification`. Without the file, the agent runs without corrections.

## Test it

The tests use a stand-in for the model, so they need no microphone, model, or key:

```bash
uv run --no-project --python 3.10 python -m unittest discover -s tests
```

## Files

| Path | What it is |
|---|---|
| `main.py` | The conversation loop |
| `flow.py` | The order of questions |
| `verification.py` | One extraction function for each kind of answer |
| `stt.py`, `tts.py`, `llm.py` | Speech in, speech out, and the model |
| `utils.py` | Made-up patients, corrections, and the summary |
| `insurance_qa_sample.json` | Sample questions and answers |
| `dental_ai_notebook.ipynb` | Early experiments |

## Acknowledgment

Built in collaboration with [GoDental.ai](https://www.godental.ai/) and shared with their permission. Thanks to Cole Ingraham and Vivian Zhang for their guidance.

To propose a change, see [CONTRIBUTING.md](CONTRIBUTING.md).
