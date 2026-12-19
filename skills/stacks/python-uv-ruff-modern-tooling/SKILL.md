---
name: python-uv-ruff-modern-tooling
description: "Use to modernize Python tooling with uv workspaces, lockfiles and PEP 723 inline scripts. Replace flake8, isort and Black with Ruff linting and formatting, and configure strict Pyright or mypy checks in pyproject.toml."
---

# Python Modern Tooling: `uv`, `ruff`, & Strict Type Gates

## When to Use
- Bootstrapping or modernizing Python services, libraries, or monorepo workspaces.
- Replacing fragmented `pip` + `virtualenv` + `poetry` + `black` + `isort` + `flake8` setups with a single deterministic toolchain (`uv` + `ruff` + `pyright`/`mypy`).
- Authoring self-contained zero-setup utility scripts using PEP 723 inline metadata.
- Hardening CI pipelines and multi-stage Docker builds against dependency drift.

## Architecture & Core Patterns
1. **Single Source of Truth (`pyproject.toml` + `uv.lock`)**: Declare runtime dependencies under `[project].dependencies`, dev/test tools under PEP 735 `[dependency-groups]`, and commit `uv.lock` to Git. Never run unlocked `pip install` inside projects or production Dockerfiles.
2. **Workspace Isolation for Monorepos**: Configure `[tool.uv.workspace]` at the root so shared internal packages link editably under a single shared lockfile while keeping independent package boundaries.
3. **Unified Lint & Format via `ruff`**: Replace `black`, `isort`, `flake8`, `pyupgrade`, and `bandit` with Ruff's Rust-native linter and formatter (`ruff check` + `ruff format --check`).
4. **Zero-Any Strict Type Boundary**: Enforce `pyright` (`typeCheckingMode = "strict"`) or `mypy --strict` across application packages so `None`-dereference and untyped `dict[str, Any]` drift fail CI immediately.

## Implementation Blueprints

### 1. Production `pyproject.toml` (`uv` Workspace + `ruff` + `pyright` + `pytest`)
```toml
[project]
name = "orders-service"
version = "0.1.0"
description = "Async orders domain API"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115,<1.0",
  "pydantic>=2.10,<3.0",
  "httpx>=0.28,<1.0",
]

[dependency-groups]
dev = [
  "pytest>=8.3",
  "pytest-asyncio>=0.25",
  "ruff>=0.9",
  "pyright>=1.1.392",
]

[tool.uv]
managed = true
default-groups = ["dev"]

# Optional monorepo root workspace members:
# [tool.uv.workspace]
# members = ["packages/*", "services/*"]

[tool.ruff]
target-version = "py312"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = [
  "E",     # pycodestyle errors
  "F",     # pyflakes
  "I",     # isort import sorting
  "B",     # flake8-bugbear
  "UP",    # pyupgrade modern Python idioms
  "S",     # flake8-bandit security checks
  "ASYNC", # flake8-async blocking-call pitfalls
  "SIM",   # flake8-simplify
  "RUF",   # Ruff-specific rules
]
ignore = ["E501"]

[tool.ruff.lint.per-file-ignores]
"tests/**/*.py" = ["S101"] # Allow `assert` statements in pytest suites

[tool.ruff.format]
quote-style = "double"
indent-style = "space"

[tool.pyright]
pythonVersion = "3.12"
include = ["src", "tests"]
typeCheckingMode = "strict"
reportMissingTypeStubs = false

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-ra --strict-markers --strict-config"
```

### 2. PEP 723 Standalone Script (`uv run` Zero-Venv Utility)
```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "httpx>=0.28",
#   "pydantic>=2.10",
# ]
# ///
from __future__ import annotations

import sys
import httpx
from pydantic import BaseModel


class HealthPayload(BaseModel):
    status: str
    version: str


def verify_health(endpoint: str) -> int:
    with httpx.Client(timeout=5.0) as client:
        resp = client.get(endpoint)
        resp.raise_for_status()
        payload = HealthPayload.model_validate(resp.json())
    print(f"OK: status={payload.status} version={payload.version}")
    return 0


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/healthz"
    raise SystemExit(verify_health(target))
```

### 3. Deterministic Multi-Stage Container Sync (`COPY --from=ghcr.io/astral-sh/uv`)
```dockerfile
FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.6 /uv /uvx /bin/
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project --no-dev

COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

FROM python:3.12-slim
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src
ENV PATH="/app/.venv/bin:$PATH"
CMD ["python", "-m", "orders_service"]
```

## Anti-Patterns to Avoid
- **Running `uv sync` without `--locked` in CI or Docker**: Silently mutates `uv.lock` when `pyproject.toml` drifts instead of failing the build deterministically.
- **Mixing `black`, `isort`, and `ruff format` together**: Wastes CI runtime and causes conflicting formatting diffs. Let `ruff check` (`I` rule) + `ruff format` own imports and style exclusively.
- **Using `uv pip install` ad-hoc inside managed projects**: Bypasses `pyproject.toml` and `uv.lock`, creating non-reproducible local virtualenvs. Always use `uv add <pkg>` or `uv add --group dev <pkg>`.
- **Leaving `[tool.uv.dev-dependencies]` legacy table**: Deprecated in favor of standard PEP 735 `[dependency-groups]`.

## Verification Commands
```bash
uv lock --check
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest -q
```
