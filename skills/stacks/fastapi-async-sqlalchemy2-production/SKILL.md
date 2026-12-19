---
name: fastapi-async-sqlalchemy2-production
description: "Use to build production FastAPI services with async SQLAlchemy 2.0 and asyncpg. Manage pools with lifespan, configure expire_on_commit=False, inject a Unit of Work, validate Pydantic v2 DTOs and plan zero-downtime Alembic migrations."
---

# FastAPI + Async SQLAlchemy 2.0 Production Architecture

## When to Use
- Building high-concurrency Python HTTP APIs on FastAPI, SQLAlchemy 2.0 (`Mapped[T]`), and `asyncpg`.
- Eliminating `MissingGreenlet` lazy-load crashes, leaked DB pools, and implicit autocommit bugs.
- Separating strict Pydantic v2 API DTOs from internal ORM models via Unit-of-Work dependency injection.
- Deploying zero-downtime PostgreSQL schema migrations with Alembic (`expand-contract`, concurrent indexes).

## Architecture & Core Patterns
1. **`lifespan` Engine Lifecycle**: Manage `AsyncEngine` startup and `await engine.dispose()` inside FastAPI's `asynccontextmanager` `lifespan`—never use deprecated `@app.on_event("startup")` or import-time connection side effects.
2. **`expire_on_commit=False` Mandatory**: Async SQLAlchemy cannot perform implicit synchronous I/O when Pydantic accesses model attributes after `await session.commit()`. Always configure `async_sessionmaker(engine, expire_on_commit=False, autoflush=False)` and eager-load relationships explicitly (`selectinload` / `joinedload`).
3. **Unit-of-Work Transaction Boundary**: Repositories execute `session.add()` / `await session.flush()` / `select()`, while only the application use case or Unit-of-Work dependency calls `await uow.commit()`.
4. **Strict Pydantic v2 DTO Isolation**: Validate inbound requests with `ConfigDict(extra="forbid", strict=True)` and serialize responses via dedicated `ResponseDTO` classes (`from_attributes=True`)—never return raw SQLAlchemy ORM instances directly from route handlers.

## Implementation Blueprints

### 1. Lifespan Pool, SQLAlchemy 2.0 `Mapped` Entity, Strict DTOs & Unit-of-Work DI
```python
from __future__ import annotations
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID, uuid4
from fastapi import Depends, FastAPI, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import String, select
from sqlalchemy.ext.asyncio import (AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
class Base(DeclarativeBase):
    pass
class CustomerModel(Base):
    __tablename__ = "customers"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    tier: Mapped[str] = mapped_column(String(32), default="starter")

class CreateCustomerReq(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    email: EmailStr
    tier: Annotated[str, Field(pattern=r"^(starter|pro|enterprise)$")] = "starter"


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: EmailStr
    tier: str


class UnitOfWork:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = session_factory
        self.session: AsyncSession | None = None

    async def __aenter__(self) -> UnitOfWork:
        self.session = self._factory()
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        assert self.session is not None
        if exc_type is not None:
            await self.session.rollback()
        await self.session.close()

    async def commit(self) -> None:
        assert self.session is not None
        await self.session.commit()


def build_engine(database_url: str) -> AsyncEngine:
    return create_async_engine(
        database_url,  # e.g. "postgresql+asyncpg://app:secret@db:5432/prod"
        pool_size=20,
        max_overflow=10,
        pool_timeout=10,
        pool_recycle=1800,
        pool_pre_ping=True,
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = build_engine("postgresql+asyncpg://app:secret@localhost:5432/prod")
    app.state.engine = engine
    app.state.session_factory = async_sessionmaker(
        engine, expire_on_commit=False, autoflush=False
    )
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="Customers API", lifespan=lifespan)


async def get_uow(request: Request) -> AsyncIterator[UnitOfWork]:
    async with UnitOfWork(request.app.state.session_factory) as uow:
        yield uow


UoWDep = Annotated[UnitOfWork, Depends(get_uow)]


@app.post("/v1/customers", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
async def register_customer(payload: CreateCustomerReq, uow: UoWDep) -> CustomerOut:
    assert uow.session is not None
    existing = await uow.session.scalar(
        select(CustomerModel).where(CustomerModel.email == str(payload.email))
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    entity = CustomerModel(email=str(payload.email), tier=payload.tier)
    uow.session.add(entity)
    await uow.commit()
    return CustomerOut.model_validate(entity)
```

### 2. Zero-Downtime Alembic Migration (`CREATE INDEX CONCURRENTLY` + Lock Timeout)
```python
from alembic import op
import sqlalchemy as sa

revision = "20261218_add_customer_org_idx"
down_revision = "20261201_init"


def upgrade() -> None:
    op.execute("SET lock_timeout = '3s'")
    op.execute("SET statement_timeout = '30s'")
    # Phase 1 (Expand): nullable column without table rewrite
    op.add_column("customers", sa.Column("org_id", sa.UUID(), nullable=True))

    # Concurrent index MUST execute outside a transaction block
    with op.get_context().autocommit_block():
        op.create_index(
            "ix_customers_org_id",
            "customers",
            ["org_id"],
            postgresql_concurrently=True,
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.drop_index("ix_customers_org_id", table_name="customers", postgresql_concurrently=True)
    op.drop_column("customers", "org_id")
```

## Anti-Patterns to Avoid
- **Leaving default `expire_on_commit=True` on `AsyncSession`**: Triggers `sqlalchemy.exc.MissingGreenlet` as soon as response serialization reads any field after `commit()`.
- **Calling `def` synchronous DB or `requests.get()` inside `async def` endpoints**: Freezes the entire Uvicorn `asyncio` event loop. Use `asyncpg`/`httpx.AsyncClient`.
- **Sharing a single `AsyncSession` across `asyncio.gather()` tasks**: `AsyncSession` is NOT concurrency-safe; open a separate session per concurrent task.
- **Adding `NOT NULL` columns with non-constant defaults or non-concurrent indexes on live tables**: Acquires `ACCESS EXCLUSIVE` / write-blocking locks in Postgres; use expand-backfill-contract (`NOT VALID` -> `VALIDATE CONSTRAINT`).

## Verification Commands
```bash
uv run ruff check .
uv run pyright
uv run alembic check
uv run pytest -q
```
