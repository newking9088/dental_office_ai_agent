# How I run this repository

Each change should be traceable from the reason for it to the release that shipped it: issue, milestone, pull request, CI, release.

## Conventions

| Item | Convention | Example |
|---|---|---|
| Issue title | The outcome, starting with a verb | `Ask for the plan's network` |
| Issue body | The problem, then `Done when:` with a check | |
| Milestone | The release it ships in | `v0.1.0` |
| Branch | The issue number and a short name | `8-run-without-a-microphone` |
| Pull request | One change, linked with `Closes #<number>` | `Closes #1` |
| Tag and release | `vX.Y.Z`, matching `pyproject.toml` | `v0.1.0` |

## From issue to release

1. I write the issue, with a label and a way to tell it is done.
2. I add it to the project board. If it is planned for a release, I add it to a milestone.
3. I create the branch.
4. I open a draft pull request with `Closes #<number>`, or `Refs #<number>` if it does only part of the issue.
5. CI must pass, and the change is [reviewed and approved](#review-and-approval).
6. I merge it. `Closes` closes the issue.
7. When the milestone is done, I [release](releasing.md) it and close the milestone.

## Review and approval

One person maintains this repository, so no second person reviews my changes. Instead:

- I read the whole diff before I mark a pull request ready.
- A change written by a coding agent is merged only after I approve it. This is my own review, not an independent one.
- A pull request from anyone else needs my approval.

When a second maintainer joins, every pull request will need one approval from someone other than its author.

## Rules on `main`

A GitHub ruleset named "Require PR and CI on main" enforces these:

| Rule | Effect |
|---|---|
| Pull request | Every change to `main` needs one |
| Required checks | `test` and `secrets` must pass. `test` covers lint, the tests, the demo, and the workflow files. `secrets` looks for committed secrets |
| History | `main` cannot be deleted or force-pushed |

As the administrator, I can bypass the rules only on a pull request. I do that only in an emergency, and give the reason there.

The dependency scan and CodeQL also run, but they are not required checks. [SECURITY.md](../SECURITY.md#dependency-findings) says how dependency findings are handled.

## Merge a pull request

Merge from your machine, so that the commits keep the author and committer you set. The merge button on GitHub can record a different identity.

```bash
git switch <branch>
git fetch origin
git rebase origin/main
git push --force-with-lease
```

After CI passes, mark the pull request ready and push the same commit to `main`:

```bash
git push origin HEAD:main
```

GitHub accepts this push because the commit is the head of an open pull request whose required checks passed. It marks the pull request as merged and closes the linked issue. If `main` has moved, the push is refused: rebase, wait for CI, and push again.

Commits by bots and other contributors keep their authors. The rebase records only you as the committer.
