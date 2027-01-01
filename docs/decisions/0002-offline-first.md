# Run without a model, a microphone, or a key

Status: accepted, December 31, 2026

## Context

The first version needed over 200 pinned packages, a microphone, and a Google key. When the voice loop broke, no test noticed.

## Options

| Option | Result |
|---|---|
| Require the real services | The demo shows the real thing, when it works. Nobody can try it in a minute, and CI can't run it |
| Play back recorded model replies | Exact, but any new answer fails |
| **A stand-in that reads plain answers with patterns** | Chosen |

## Decision

The default reader is a set of patterns with the same interface as Gemini. The package has no required dependencies. Gemini and voice are extras.

## Consequences

- One command runs a full call, and CI runs it on every change.
- The stand-in is not a model. It reads 61 of the 74 labeled answers, and saves a wrong value for 2. Both wrong values are in answers with two numbers.
- Most of the patterns were written with these answers in view, so 61 is an upper bound for it, not a fair score.
