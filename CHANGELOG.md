# Changelog

## Unreleased

## [0.1.0] - 2026-12-31

### Added

- `uv run dental-agent` holds a full conversation with a scripted insurer. It needs no microphone, model, or key
- You can play the insurer by typing or by speaking
- After three unclear answers, or if the insurer does not have one, the field is listed for follow-up with the reason
- An amount that contradicts a saved one is questioned, not saved
- The agent answers questions about the patient during the call, and waits when asked to hold
- Each saved value comes with the words it was read from
- 74 labeled answers, and a command that counts how many are read correctly
- Architecture, decision records, and the release process
- Tests, CI, issue forms, a contributing guide, and a security policy

### Changed

- Gemini is called through Google's supported library, with a fixed reply format and storage turned off
- Misheard phrases are replaced from a list. Before, a whole sentence could be replaced with a similar one
- Speech uses faster-whisper and the computer's own voice. PyTorch, Coqui TTS, LangChain, and FAISS are gone

### Fixed

- The voice loop failed on every spoken turn
- "No waiting period" is an answer. Before, the question was repeated without end

### Security

- The model's answer about frequency limits is read as data. Before, it was run as code
