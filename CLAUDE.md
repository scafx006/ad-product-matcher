# CLAUDE.md

Rules for Claude Code in this repo.

## Workflow
1. Read the task card. If the "done when" is unclear, ask before writing code.
2. Plan first: list the files you will touch and the tests you will add.
3. Write the test for the new behaviour, see it fail, then implement.
4. Run `pytest` before saying a task is done. All tests green, no skips added.
5. One task per branch: `feat/<short-name>` or `fix/<short-name>`. Open a PR, never push to main.

## Code standards
- Python 3.11+, type hints on every function.
- Business logic lives in plain modules (`app/matcher.py`, `app/scraper.py`) with no FastAPI or DB imports, so it can be tested in isolation.
- Route handlers stay thin: validate, call logic, persist, return.
- External calls (HTTP, LLM APIs) go through one function each, so tests can replace them.
- Return clear HTTP errors: 404 not found, 409 conflict, 422 bad input, 502 upstream failure.

## Review checklist (run on every diff before opening a PR)
- Do the tests check the behaviour, or just that the code runs?
- Are test fixtures realistic? A fixture that does not resemble real input proves nothing.
- Any new dependency, network call, or schema change? Call it out in the PR description.
