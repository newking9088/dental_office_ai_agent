# Keep the conversation in code

Status: accepted. Written down on December 31, 2026, for a design from the first version.

## Context

An office needs the same 17 facts from every call. A missed question means a second call, and a made-up value means a wrong bill.

## Options

| Option | Result |
|---|---|
| A model holds the conversation | It sounds natural and handles surprises. It can skip a question, repeat one, or fill in a value nobody said |
| A model chooses the next question, and code checks the result | Still hard to test, because the path differs from call to call |
| **Code holds the questions, and a model reads each answer** | Chosen |

## Decision

Code owns the order, the tries, and the record. The reader gets one question and one answer, and returns one value. Code checks the value before it is saved. Nothing a reader returns is ever run.

## Consequences

- The same answers always lead to the same questions, so a whole call can be tested.
- The agent can't follow up in a way that nobody wrote down. It lists the field for a person instead.
- If the insurer answers two questions at once, the second is still asked.
