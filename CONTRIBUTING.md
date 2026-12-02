# Contributing to utm-kit

Thanks for helping out.

## Development setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
```

All four must pass; CI runs them on Python 3.11, 3.12 and 3.13. Tests never touch the network.

## Pull requests

- One change per PR, with a test.
- Update `CHANGELOG.md` under *Unreleased*.
- Keep the library dependency-free.

## Good first issues

- Read URLs from a CSV column (`--column`)
- Add a `--rules` file for allowed sources and mediums per team
- Support Matomo `mtm_` and `pk_` parameters
- Add a `rename` command to bulk-fix values
- Detect URL shorteners and warn
- Add a GitHub Action example
- Add a pre-commit hook for links in Markdown
- Translate messages (Bangla first)
