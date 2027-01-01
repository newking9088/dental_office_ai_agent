# Security policy

## Report a vulnerability

Do not open a public issue. Contact the repository owner privately. If the **Security** tab offers **Report a vulnerability**, use that.

Include the commit, the steps to reproduce the problem, and what an attacker could do with it.

This project is maintained on a best-effort basis, with no promised response time.

## Dependency findings

A [weekly and per-change scan](.github/workflows/scan.yml) reports high and critical vulnerabilities in the locked dependencies. It does not block a merge. Each finding is handled in one of two ways:

- Fix it by updating the dependency.
- If it cannot be fixed or does not apply, record it in `.trivyignore.yaml` with a `statement` giving the reason and an `expired_at` review date.

## Supported versions

Only the current `main` receives fixes.
