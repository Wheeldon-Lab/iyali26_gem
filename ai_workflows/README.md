# ai_workflows — LLM-assisted review tooling

This folder holds the parts of the project that call a language model or orchestrate agent
workflows. They are kept separate from the core GEM build so that `platform/` stays a
deterministic, dependency-light curation pipeline and so this code can later move to its own
repository without touching the builder.

Nothing here writes model XML. Any change it suggests still goes through the normal curation
flow (`AGENTS.md` §3).

## Layout

| Path | What it is |
| --- | --- |
| `gem_review/` | Literature review for gene–reaction pairs: Europe PMC retrieval, LLM extraction of validated quotes, logic chains, and `review.xlsx` reports. |
| `evidence/` | Deterministic core of the evidence pipeline (L0 source → L6 decision records). No LLM calls; it reads curation files and the research workspace. |
| `tests/` | Tests for both packages. |

`evidence` and `gem_review` read model paths, curation files and locus crosswalks through
`platform/scripts/gem_annotate/`; that package is not installed separately, so run
commands with `platform/` on `PYTHONPATH` (the test `conftest.py` adds it automatically).

## Setup

```bash
cd ai_workflows
uv sync
```

`pydantic-ai-slim` and the provider SDKs are declared here, not in `platform/pyproject.toml`.
The research workspace is still resolved from `--research-root` or `IYALI26_RESEARCH_ROOT`.

## Running

All commands run from `ai_workflows/`:

```bash
cd ai_workflows
PYTHONPATH=../platform uv run python -m gem_review.lit <command> [options]
PYTHONPATH=../platform uv run python -m evidence <command> [options]
```

See `gem_review/README.md` for the literature-review commands and
`evidence/__main__.py` for the evidence-pipeline CLI.

Provider keys are kept in `platform/.env` (git-ignored); `gem_review.lit setup` writes them
there. Moving that file into `ai_workflows/` is a follow-up cleanup.

## Tests

```bash
cd ai_workflows
uv run pytest
```

The `evidence` tests are deterministic and need only `pydantic`, `pyyaml` and `pytest`. The
`gem_review` tests need the provider SDKs installed by `uv sync`; their network calls are
mocked.
