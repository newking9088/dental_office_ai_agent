# Releasing

The project uses [Semantic Versioning](https://semver.org/). The version lives in `pyproject.toml`.

| Change | Version before 1.0.0 |
|---|---|
| A new feature, or a change in behavior | Minor: `0.1.0` to `0.2.0` |
| A bug fix or documentation, with the same behavior | Patch: `0.1.0` to `0.1.1` |

## Steps

1. Create a branch.
2. Set `version` in `pyproject.toml`, then run `uv lock`.
3. In `CHANGELOG.md`, move the entries under `Unreleased` into a new section, `## [X.Y.Z] - YYYY-MM-DD`.
4. Open a pull request, and merge it when CI passes.
5. Tag the merged commit and push the tag:

   ```bash
   git switch main
   git pull --ff-only
   git tag -a vX.Y.Z -m "vX.Y.Z"
   git push origin vX.Y.Z
   ```

The [release workflow](../.github/workflows/release.yml) then runs CI, checks that the tag is on `main` and matches the version, and publishes a GitHub release with the changelog section as its notes.

If the workflow fails, no release is published. Fix the cause, delete the tag, and tag again. After a release is published, do not move or reuse its tag.
