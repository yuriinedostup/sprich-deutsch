# ADR-0002: Use Python 3.14 and uv to manage the project

| | |
|---|---|
| **Status** | Accepted |
| **Type** | Architecture |
| **Date** | 2026-11-22 |
| **Answers** | — |
| **Related** | D-2, D-5, FND-1, FND-2, FND-9, #3 (walking skeleton), #4 (CI), #5 (docker compose) |
| **Supersedes** | — |

## Context

D-2 fixes Python as the language but not the version or how dependencies and environments are managed. The walking skeleton (#3) is the first code in the repo, so it has to settle this. Whatever we pick shows up everywhere after it: `pyproject.toml`, the local run command, the Dockerfile (#5, D-5), the CI workflow (#4, FND-9) and every command in the README and CLAUDE.md.

Constraints:

- **Reproducible installs.** The laptop, Docker and CI must install exactly the same versions, so we need a lockfile.
- **Compiled dependencies.** Planned libraries ship native wheels: pydantic-core, asyncpg and, later, others. The Python version must have ready-built wheels for all of them, or installs fail or need a compiler.
- **One developer, learning.** Fewer tools and fewer moving parts are better. The author asked for `uv`.

## Options considered

### Package and project manager

#### uv

One tool for the Python interpreter (`uv python install`, `.python-version`), virtualenvs, dependencies (`uv add`) and the lockfile (`uv.lock`). Commands run with `uv run`.

- **+** Replaces pip, venv, pip-tools and pyenv. Simple commands, one lockfile, standard `pyproject.toml` (PEP 621).
- **+** Very fast installs. CI and Docker builds stay quick without caching tricks. Official Docker image and GitHub Action available.
- **−** Younger than the alternatives, and it moves fast, so its CLI and behaviour sometimes change between versions.

#### Poetry

A mature dependency manager with its own lockfile and (from 2.0) PEP 621 metadata.

- **+** Long track record, widely known.
- **−** Doesn't manage the Python interpreter (needs pyenv or similar alongside). Slower. Docker setups are more awkward.

#### pip + venv (+ pip-tools for locking)

The standard-library baseline.

- **+** No extra tool to learn; everything is in the Python docs.
- **−** Three tools wired together by hand (venv, pip, pip-compile), plus pyenv for the interpreter. Easy to get the laptop and CI out of step.

### Python version

#### 3.14

Released October 2025, so it has a year of patch releases behind it.

- **+** Every library planned in the spec publishes wheels for it. Official Docker images and `setup-python`/`setup-uv` support it.
- **−** Not the newest release.

#### 3.15

Released October 2026.

- **+** Newest language features and performance work.
- **−** About a month old. Compiled dependencies (pydantic-core, asyncpg) often take weeks to months to publish wheels for a new Python, which risks failed installs early on for no feature we need.

#### 3.13

- **+** Very conservative.
- **−** Gives up a year of improvements for no compatibility gain over 3.14.

## Decision

We will use **uv** to manage the interpreter, environment, dependencies and lockfile, and target **Python 3.14** (`.python-version` = `3.14`, `requires-python = ">=3.14"`). The reasons:
- uv does the job of four tools with one lockfile, which keeps the laptop, Docker and CI in step.
- 3.14 is the newest version that every planned dependency fully supports.

## Consequences

- **Easier:**
  - One-command setup (`uv sync`) and run (`uv run …`).
  - The same locked versions everywhere.
  - Fast CI.
- **Harder:**
  - Contributors need uv installed.
  - `uv.lock` must be committed and kept in sync (`uv lock`) whenever dependencies change.
  - uv releases sometimes change CLI or behaviour, so pin its version in CI and Docker.
- **Follow-ups:**
  - #3 creates `pyproject.toml`, `.python-version` and `uv.lock`, and documents `uv run` in the README and CLAUDE.md → Commands.
  - #4 uses the official uv GitHub Action.
  - #5 uses uv in the Dockerfile.
- **Revisit when:**
  - A required library doesn't support 3.14.
  - Python 3.15 is well supported by our dependencies; bumping the version then is a small change but needs a new ADR.
  - uv stops being maintained or makes a breaking change we can't absorb.
