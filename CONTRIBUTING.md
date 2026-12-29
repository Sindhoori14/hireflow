# Contributing to HireFlow

Thank you for contributing to HireFlow.

## Workflow
1. Sync `main` from `origin`.
2. Create a feature branch matching the roadmap naming convention (`feat/...`, `fix/...`, `test/...`, `docs/...`, `chore/...`, `perf/...`, `ci/...`).
3. Make focused, meaningful commits using Conventional Commits (`feat(scope): description`, `fix(scope): description`, etc.).
4. Add or update automated tests for every behavioral change.
5. Run backend (`pytest`) and frontend (`npm test`, `npm run build`) checks before opening a PR.
6. Open a pull request against `main` describing what changed, why, implementation details, tests performed, acceptance criteria, and any limitations.
7. Review the diff and ensure CI checks pass before squash-merging.

## Security Guidelines
- Never commit `.env` files, secrets, tokens, or real candidate personal data.
- Enforce authorization and organization tenant isolation on the backend for every endpoint.
- Validate all uploaded files and sanitize CSV exports.
- Do not include protected characteristics in AI matching features.
