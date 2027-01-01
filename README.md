# Dental insurance verification agent

Before a visit, a dental office calls the insurer to ask what the patient's plan covers. This prototype holds that conversation. It identifies the patient, asks 17 questions, and writes down the answers as checked data, with a list of anything still missing.

It uses made-up patients. It has never called an insurer.

![The insurer's words are corrected, read, and checked before code saves a value and picks the next question](docs/diagrams/architecture.svg)

## Run it

You need [uv](https://docs.astral.sh/uv/). You do not need a microphone, a model, or a key.

```bash
git clone https://github.com/newking9088/dental_office_ai_agent.git
cd dental_office_ai_agent
uv run dental-agent
```

A scripted insurer answers the questions. Part of the call:

```text
Agent:   What type of plan does the patient have?
Insurer: It's a pee pee oh plan.
         [corrected 'pee pee oh' to 'PPO']
         [saved eligibility.plan_type = PPO]
...
Agent:   How much of the annual maximum is left?
Insurer: They have $2,000 left.
Agent:   I have $1,500 for the annual maximum, so $2,000 looks too high. How much of the annual maximum is left?
Insurer: Sorry, $1,200 is left.
         [saved benefits.remaining_maximum = $1,200]
```

The script leaves one question unanswered, so the record ends with 16 of 17 fields and one follow-up. It is saved to `results/record.json`.

### Play the insurer yourself

| To | Run |
|---|---|
| Type the answers | `uv run dental-agent --type` |
| Speak the answers | `uv run --extra voice dental-agent --voice` |
| Read answers with Gemini | `uv run --extra gemini --env-file .env dental-agent --gemini --type` |

Ask for the member number and the date of birth, then offer to help.

- **Voice** downloads about 300 MB of packages and a 150 MB speech model on first use. On Linux, first run `sudo apt-get install libportaudio2 espeak-ng`.
- **Gemini** needs a [Google API key](https://aistudio.google.com/apikey). Copy `.env.example` to `.env` and put the key there. Google charges for use above its free limits. To use another model, set `GEMINI_MODEL`.

## What it collects

| Category | Fields |
|---|---|
| Eligibility | status, effective date, plan type |
| Benefits | annual maximum, remaining maximum, deductible, deductible met, benefit period |
| Coverage | preventive, basic, major, periodontics, endodontics |
| Limitations | waiting periods, frequency, missing tooth clause, pre-authorization |

## How well it reads answers

`uv run dental-agent-evaluate` reads 74 made-up answers and compares each with the value a person would write down.

| Reader | Correct | Wrong value saved | Asked again, though the answer was there |
|---|---|---|---|
| Offline stand-in | 61 of 74 | 2 | 11 |
| Gemini | Not measured yet ([#5](../../issues/5)) | | |

The stand-in misses answers such as "We pay half." Its patterns were written with most of these answers in view, so treat its score as an upper bound. To measure Gemini, add `--extra gemini --env-file .env` before the command and `--gemini` after it.

## Limits

- **Gemini has not been run with this version.** The request is tested with a stand-in for Google's client, not against the service.
- **Voice was tested without a microphone.** A synthetic voice spoke the scripted answers, and the record matched the text demo. Real voices, accents, and noise are not tested.
- **No phone line, and you can't interrupt it.** See issues [#11](../../issues/11) and [#12](../../issues/12).
- **Not ready for real patients.** There is no access control, audit log, or agreement that covers patient data.

## Learn more

- [Architecture](docs/architecture.md): the parts, the checks, and where data goes
- [Decision records](docs/decisions/README.md): why code holds the conversation, and other choices
- [How I run this repository](docs/how-i-work.md), [Releasing](docs/releasing.md), and the [project board](https://github.com/users/newking9088/projects/4)
- [Contributing](CONTRIBUTING.md) and the [security policy](SECURITY.md)

`notebooks/early_experiments.ipynb` holds the first experiments with speech, search, and extraction. It uses older libraries and is kept as a record.

## Acknowledgment

Built in collaboration with [GoDental.ai](https://www.godental.ai/) and shared with their permission. Thanks to Cole Ingraham and Vivian Zhang for their guidance.
