# Ask three times, then move on

Status: accepted, December 31, 2026

## Context

The first version repeated a question until it could read the answer. One unclear answer could trap the call.

## Options

| Option | Result |
|---|---|
| Repeat until it works | No field is skipped, but the call may never end |
| Move on after one try | Fast, but it gives up on answers that only needed repeating |
| **Three tries, then list the field for follow-up** | Chosen |

## Decision

After three unclear or contradicting answers, the agent records the reason and asks the next question. If the insurer says they don't have the answer, it moves on at once. A request to hold is not a try.

## Consequences

- Every call ends, and the record says what is missing and why.
- An office must act on the follow-up list. A record is complete only when that list is empty.
- Three is a judgment, not a measurement.
