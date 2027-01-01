# Correct misheard phrases with a list

Status: accepted, December 31, 2026. Replaces the search for similar phrases in the first version.

## Context

Speech recognition turns "PPO" into "pee pee oh" and "deductible" into "duct able". The first version compared whole sentences with known mistakes, using embeddings and FAISS. It replaced the sentence with the closest match, so an amount in the sentence could be lost.

## Options

| Option | Result |
|---|---|
| Embeddings and FAISS | Finds phrases that are only similar. Needs PyTorch and a large download, and can swap a sentence for a different one |
| Ask a model to repair the sentence | Flexible, but it can change what was said |
| **Replace exact phrases from a file** | Chosen |

## Decision

`corrections.csv` lists phrases and their replacements. Only the phrase changes, and the screen shows each change. Speech recognition is also given the common dental terms as a hint.

## Consequences

- Anyone can add a phrase without training or indexing.
- A mistake that is not on the list is not fixed. The agent asks again.
