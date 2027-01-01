# Changelog

## Unreleased

### Security

- The model's answer about frequency limits is read as data. Before, it was run as code

### Fixed

- The agent starts without `correction_lookup.csv`
- The missing tooth and pre-authorization answers reach the model in the right place
- An example in the status prompt no longer labels an active patient as inactive
- The README matches the code: no database, no phone line, and no unmeasured time savings

### Added

- Tests, CI, issue forms, a contributing guide, and a security policy
