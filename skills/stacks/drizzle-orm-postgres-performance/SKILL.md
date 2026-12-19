---
name: drizzle-orm-postgres-performance
description: "Use to optimize Drizzle ORM on Postgres. Define indexed schemas with $inferSelect, avoid N+1 queries with lateral or explicit SQL joins, and configure pooling, prepared statements and interactive transactions for Neon or Supabase."
---

# Drizzle ORM & High-Performance Postgres Architecture

## When to Use
- Designing zero-overhead, SQL-transparent TypeScript persistence layers with Drizzle ORM on PostgreSQL.
- Eliminating N+1 queries using Drizzle Relational Queries (`db.query`) vs core SQL joins/CTEs (`db.select`).
- Shaving serialization overhead on hot endpoints via named Prepared Statements (`.prepare()`).
- Configuring connection pooling cleanly across Neon Serverless, Supabase PgBouncer, and Cloudflare Hyperdrive.

## Architecture & Core Patterns
1. **Schema-First Type Inference**: Derive entity types from `typeof table.$inferSelect` and `typeof table.$inferInsert`, paired with `drizzle-zod` (`createInsertSchema`) at API boundaries—never maintain duplicate manual interfaces.
2. **Relational `db.query` vs SQL-Like `db.select`**:
   - Use **`db.query.<tableName>.findMany({ columns, with })`** for nested object graphs: Drizzle compiles nested `with` clauses into a *single* SQL query using Postgres lateral joins and JSON aggregation (zero N+1 roundtrips).
   - Use **`db.select(...).from(...)`** for `GROUP BY` aggregations, window functions, `WITH` CTEs, `EXISTS` subqueries, and bulk `INSERT ... ON CONFLICT` upserts.
3. **Serverless & PgBouncer Driver Discipline**:
   - **Supabase Transaction Pooler (Port `6543`)**: PgBouncer in transaction mode multiplexes connections across backends, so `postgres-js` MUST set `{ prepare: false }` (or session prepared statements collide with `prepared statement already exists`).
   - **Neon Serverless**: Use `@neondatabase/serverless` HTTP driver (`neon()`) for single one-shot edge reads, and WebSocket `Pool` when interactive `db.transaction(...)` is required.
   - **Cloudflare Workers**: Pair `postgres-js` (`max: 5`, `fetch_types: false`) with Cloudflare Hyperdrive bindings (`env.HYPERDRIVE.connectionString`).

## Implementation Blueprints

### 1. Indexed `pgTable` Schema, Relations & `$inferSelect` Types
```typescript
import { relations, sql } from "drizzle-orm";
import { index, integer, pgTable, text, timestamp, uniqueIndex, uuid } from "drizzle-orm/pg-core";

export const accounts = pgTable(
  "accounts",
  {
    id: uuid("id").defaultRandom().primaryKey(),
    email: text("email").notNull(),
    plan: text("plan").notNull().default("free"),
    createdAt: timestamp("created_at", { withTimezone: true }).defaultNow().notNull(),
  },
  (t) => [uniqueIndex("accounts_email_lower_idx").on(sql`lower(${t.email})`)]
);

export const ledgers = pgTable(
  "ledgers",
  {
    id: uuid("id").defaultRandom().primaryKey(),
    accountId: uuid("account_id")
      .notNull()
      .references(() => accounts.id, { onDelete: "cascade" }),
    deltaCents: integer("delta_cents").notNull(),
    idempotencyKey: text("idempotency_key").notNull(),
    createdAt: timestamp("created_at", { withTimezone: true }).defaultNow().notNull(),
  },
  (t) => [
    index("ledgers_account_created_idx").on(t.accountId, t.createdAt),
    uniqueIndex("ledgers_idempotency_idx").on(t.accountId, t.idempotencyKey),
  ]
);

export const accountsRelations = relations(accounts, ({ many }) => ({
  ledgers: many(ledgers),
}));

export const ledgersRelations = relations(ledgers, ({ one }) => ({
  account: one(accounts, { fields: [ledgers.accountId], references: [accounts.id] }),
}));

export type Account = typeof accounts.$inferSelect;
export type NewLedgerEntry = typeof ledgers.$inferInsert;
```

### 2. Driver Pooling, Prepared Statements & Row-Locked Interactive Transactions
```typescript
import { desc, eq, sql } from "drizzle-orm";
import { drizzle } from "drizzle-orm/postgres-js";
import postgres from "postgres";
import * as schema from "./schema";
import { accounts, ledgers } from "./schema";

// Supabase Transaction Pooler (port 6543) requires `prepare: false`; direct Postgres / Session mode uses `prepare: true`
const isTransactionPooler = process.env.DATABASE_URL?.includes(":6543") ?? false;
const client = postgres(process.env.DATABASE_URL!, {
  max: isTransactionPooler ? 10 : 20,
  idle_timeout: 20,
  prepare: !isTransactionPooler,
});

export const db = drizzle(client, { schema });

// 1) Hot-path Prepared Statement (use on direct / session-pooled connections)
const preparedAccountWithRecentLedgers = db.query.accounts
  .findFirst({
    where: eq(accounts.id, sql.placeholder("accountId")),
    columns: { id: true, email: true, plan: true },
    with: {
      ledgers: {
        orderBy: [desc(ledgers.createdAt)],
        limit: 10,
      },
    },
  })
  .prepare("get_account_with_recent_ledgers");

export async function getAccountSnapshot(accountId: string) {
  return preparedAccountWithRecentLedgers.execute({ accountId });
}

// 2) Interactive Transaction with Row-Level Locking & Idempotent Ledger Write
export async function applyCreditDelta(params: {
  accountId: string;
  deltaCents: number;
  idempotencyKey: string;
}) {
  return db.transaction(async (tx) => {
    // Lock parent account row to serialize concurrent balance checks
    const [acct] = await tx
      .select({ id: accounts.id })
      .from(accounts)
      .where(eq(accounts.id, params.accountId))
      .for("update");

    if (!acct) tx.rollback();

    const [{ balance }] = await tx
      .select({ balance: sql<number>`coalesce(sum(${ledgers.deltaCents}), 0)::int` })
      .from(ledgers)
      .where(eq(ledgers.accountId, params.accountId));

    if (balance + params.deltaCents < 0) {
      throw new Error("Insufficient balance");
    }

    const [entry] = await tx
      .insert(ledgers)
      .values(params)
      .onConflictDoNothing({ target: [ledgers.accountId, ledgers.idempotencyKey] })
      .returning();

    return { entry: entry ?? null, newBalance: balance + (entry ? params.deltaCents : 0) };
  });
}
```

## Anti-Patterns to Avoid
- **Leaving `prepare: true` against PgBouncer Transaction Mode (`:6543`)**: Triggers intermittent `42P05: prepared statement "s0" already exists` crashes under concurrent load.
- **Unindexed Foreign Keys in `pgTable`**: Postgres does *not* auto-index foreign key columns (`account_id`); omitting `index().on(t.accountId)` turns `ON DELETE CASCADE` and relational `with` joins into sequential table scans.
- **Over-fetching wide columns via bare `db.select().from(table)`**: Always project required columns (`columns: { id: true, ... }`) especially when tables store large JSONB or embedding vectors.
- **Running `drizzle-kit push` against production databases**: `push` skips reviewable migration history and can drop columns destructively. Always run `drizzle-kit generate`, inspect the SQL diff, and deploy via `drizzle-kit migrate`.

## Verification Commands
```bash
npx drizzle-kit check
npx drizzle-kit generate --name verify_noop
pnpm tsc --noEmit
pnpm vitest run
```
