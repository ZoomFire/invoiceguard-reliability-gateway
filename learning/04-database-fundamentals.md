# Database fundamentals and PostgreSQL

## Analogy
RAM is a whiteboard cleared when the application process exits. A database is a managed records room: it keeps data on disk, indexes it, checks rules, and coordinates people accessing it at the same time.

## Beginner terms
- **Data:** recorded facts such as invoice number and amount.
- **Database:** organized, persistent collection of data.
- **DBMS:** software that manages storage, queries, access, concurrency, and recovery.
- **RDBMS:** a DBMS that represents related information in tables and uses constraints/keys to connect it.
- **Table / row / column:** a named set of records / one record / one attribute.
- **Schema:** database's named structure: tables, columns, types, constraints, and relationships.
- **Database server:** PostgreSQL process that owns database files and accepts client connections.
- **Database client:** `psql`, pgAdmin, or InvoiceGuard/SQLAlchemy sending SQL and receiving results.
- **Connection URL:** describes a driver and location such as `postgresql+psycopg://user:password@127.0.0.1:55432/invoiceguard_dev`.
- **Persistent storage:** survives application restart because committed data is stored by the DBMS.

## Why PostgreSQL for InvoiceGuard
Invoices and line items have stable relationships. PostgreSQL gives us foreign keys, unique/check constraints, transactions, numeric decimal columns, and useful query/index tools in one relational system. MySQL is also a capable relational database; the choice is based on the team's familiarity, tooling, and this project's needs, not universal superiority. SQLite is excellent for embedded/simple local use but is not a valid substitute for PostgreSQL-specific concurrency tests. MongoDB's document model can fit flexible aggregates; our MVP benefits more from explicit relational constraints and joins.

File-based JSON can be easy to inspect, but safe concurrent writes, uniqueness, queries, transaction rollback, and access control become application responsibilities. The Phase 1 dictionary lost all invoice state when Uvicorn stopped. PostgreSQL is designed to persist committed transactions and coordinate concurrent clients.

| Database | Model | Useful fit | Tradeoff for this project |
|---|---|---|---|
| PostgreSQL | Relational SQL | Constraints, joins, NUMERIC, mature transactions and isolation | Requires a server and schema/migration management; chosen for the MVP. |
| MySQL | Relational SQL | Strong general application database option | Equally viable; team/tooling choice, not inherently worse. |
| SQLite | Embedded relational file | Lightweight local tools, prototypes, desktop apps | Not used to claim PostgreSQL lock/isolation behavior. |
| MongoDB | Document/NoSQL | Flexible nested aggregates and evolving document shapes | This MVP values relational integrity and invoice/item joins more. |

SQL databases organize data in relational tables and use SQL queries/constraints. “NoSQL” is a broad label for different models (document, key-value, graph, wide-column); the right choice depends on access patterns and consistency/integrity needs.

## InvoiceGuard schema
The paragraph below is a **Phase 2 historical snapshot**. The current schema also includes provider submissions, processing jobs, worker heartbeats, audit events, API keys, webhook account mappings and a durable webhook inbox. See the [current schema guide](../docs/DATABASE_SCHEMA.md) and [capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md). Tenant identity now comes from the authenticated API key; it is not selected by an API request parameter.

## Important SQL categories
- **DDL:** schema changes: `CREATE`, `ALTER`, `DROP`, `TRUNCATE`. These can be destructive; practice only on disposable data.
- **DML:** changes rows: `INSERT`, `UPDATE`, `DELETE`.
- **DQL:** reads data: `SELECT`.
- **TCL:** controls transactions: `BEGIN`, `COMMIT`, `ROLLBACK`, `SAVEPOINT`.
- **DCL:** permissions: `GRANT`, `REVOKE`.

Invoice examples:

```sql
SELECT reference_number, total_amount
FROM invoices
WHERE status = 'received' AND currency = 'INR'
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;

SELECT i.reference_number, item.position, item.description, item.line_total
FROM invoices AS i
INNER JOIN invoice_items AS item ON item.invoice_id = i.id
ORDER BY i.created_at DESC, item.position;

SELECT currency, COUNT(*) AS invoice_count, SUM(total_amount) AS total_value,
       AVG(total_amount) AS average_value, MIN(total_amount), MAX(total_amount)
FROM invoices
GROUP BY currency
HAVING COUNT(*) > 0;

WITH recent AS (
    SELECT id, reference_number, total_amount
    FROM invoices
    ORDER BY created_at DESC
    LIMIT 10
)
SELECT DISTINCT reference_number FROM recent WHERE total_amount > 0;
```

`WHERE` filters rows before grouping; `HAVING` filters groups after `GROUP BY`; `AND`/`OR` combine predicates; `DISTINCT` removes duplicate output values. A subquery is a query nested in another query; a CTE names a temporary query result for clarity. `RIGHT`/`FULL OUTER JOIN` are available in PostgreSQL, though an `INNER`/`LEFT` join commonly expresses this model's needs.

## ACID and transaction intuition
- **Atomicity:** related writes happen all or none.
- **Consistency:** constraints hold before and after a committed transaction.
- **Isolation:** concurrent work is kept from seeing forbidden partial states according to the isolation level.
- **Durability:** after commit, the DBMS records data for recovery after application restart and system failure, subject to storage configuration.

If invoice insert succeeds and item insert fails without a transaction, we could keep a header with missing lines. One SQLAlchemy `Session.begin()` block will place both in the same database transaction. Raising an exception rolls it back.

## Keys, normalization, and relationships
- Primary key uniquely identifies a row. Candidate keys are attributes that could be chosen as the primary key. A composite key uses multiple columns.
- Foreign key points to an existing row. Unique, NOT NULL, CHECK and DEFAULT constraints make integrity rules explicit in the database.
- A unique constraint can be a candidate key. `UNIQUE (tenant_id, reference_number)` is composite because both columns together define the tenant-local reference.
- 1:1 means one row matches at most one related row; 1:many means one tenant has many invoices; many:many requires a join table with foreign keys on both sides.
- `INNER JOIN` returns matches only; `LEFT JOIN` retains every left row and fills missing right values with NULL; `RIGHT JOIN` is the mirrored form; `FULL OUTER JOIN` keeps unmatched rows from both sides too. Current invoice detail requires items, so its normal join is INNER.
- 1NF: each column stores one value per row. 2NF: non-key values depend on the entire composite key. 3NF: non-key values depend on the key, not another non-key value.
- Denormalization intentionally duplicates/derives data to serve measured read patterns; totals in invoice headers are stored snapshots for an invoice document and validated against line values.
- Seller/buyer details are snapshots on the invoice, not live links to a mutable customer master. This preserves what the submitted invoice said at creation time.
- `Invoice → InvoiceItem` is one-to-many. Many-to-many is not required in the current schema.

## PostgreSQL connection and safety
Local development runs an ignored user-owned PostgreSQL cluster on `127.0.0.1:55432`; dev and test use separate databases. `.env` is ignored. The application role can read/write tables; a separate owner role applies migrations. Never copy production credentials into local files.

## SQL categories and safe usage

The migration's `CREATE TABLE`/`CREATE INDEX` are actual DDL. `ALTER` changes schema; `DROP` removes an object; `TRUNCATE` removes all rows from a table. Treat those as dangerous unless the database is disposable. The test reset uses `TRUNCATE` only on invoice tables in the dedicated local test DB. Do not copy destructive snippets into a production connection.

`INSERT`, `UPDATE`, and `DELETE` are DML. The API executed an invoice `INSERT`. To teach a safe update/delete, begin a transaction in disposable test data and roll it back:

```sql
BEGIN;
UPDATE invoices SET status = 'received' WHERE reference_number = 'INV-DB-001';
DELETE FROM invoices WHERE reference_number = 'INV-DB-001';
ROLLBACK; -- returns test rows to their previous values
```

The sample intentionally uses a unique test invoice and is a syntax illustration; the shipped API has no UPDATE or DELETE endpoints.

`GRANT` and `REVOKE` are DCL. Local setup created `invoiceguard_owner` and `invoiceguard_app`; it granted the app role connect/read/write rights and default table/sequence privileges, while withholding schema ownership and role/database administration.

`BEGIN`/`COMMIT`/`ROLLBACK` are TCL. A `SAVEPOINT name` sets an inner rollback point and `ROLLBACK TO SAVEPOINT name` rewinds only work since that point. The implemented repository uses an outer transaction; its actual test flushed an invoice header, violated an item CHECK constraint, and verified both invoice count before and after rollback were 0.

## SQL result and query-plan demonstrations

The live dev database query examples returned one invoice: INR 118.00. The aggregate query returned count 1, sum/min/max 118.00, average 118.00; `INNER JOIN`, `DISTINCT`, a subquery, and a CTE all returned the actual demo invoice. Run `python scripts/demo_sql_queries.py` to reproduce.

`python scripts/demo_query_plans.py` inserts 10,000 synthetic invoice headers in `invoiceguard_test`, measures an actual `EXPLAIN ANALYZE` before and after the composite index, then rolls back the entire transaction. The observed plan changed from `Seq Scan + Sort` (5.632 ms) to `Index Scan` (0.085 ms) on this run. This is a one-run learning observation, not a performance benchmark claim. More indexes cost storage and write work; add them only for measured query patterns.

## Actual local environment and migrations

- PostgreSQL 18.7 server and client binaries live under ignored `.local/postgres/pgsql`; its data cluster is `.local/postgres/data`, bound to `127.0.0.1:55432`.
- Dev and test DBs are `invoiceguard_dev` and `invoiceguard_test`. `.env` is ignored; the setup script generated strong local role passwords and never overwrites an existing `.env`.
- The EDB ZIP was 389,502,595 bytes and matched published SHA-256 `94467cc84fef454fd38706fe22596065bf3deab6e45e3514e8aeae5111db6523` before extraction.
- Alembic revisions `20261209_01` and `20261209_02` applied to both databases. The test DB downgraded to base and upgraded to head again; dev data was not downgraded.
- API returned a persistent invoice after restart. While PostgreSQL was stopped, `/health` stayed 200, `/ready` was 503 and DB-backed invoice GET was 503; after DB restart the invoice remained readable.

## SQLAlchemy and generated SQL

**ORM** (Object Relational Mapper) maps database rows to Python objects. SQLAlchemy 2.x typed models use `Mapped[...]` and `mapped_column(...)`; `Engine` owns a connection pool, `Session` manages unit-of-work/transaction state, `flush()` sends pending SQL inside the transaction, and commit makes it durable. Alembic revisions, rather than `Base.metadata.create_all()`, own schema changes.

Raw SQL used for the paginated list shape:

```sql
SELECT id, reference_number, total_amount
FROM invoices
WHERE tenant_id = :tenant_id
ORDER BY created_at DESC, id ASC
LIMIT :limit OFFSET :offset;
```

Equivalent SQLAlchemy Core shape:

```python
select(InvoiceModel).where(InvoiceModel.tenant_id == tenant_id)\
    .order_by(InvoiceModel.created_at.desc(), InvoiceModel.id)\
    .offset(offset).limit(limit)
```

SQLAlchemy compiles the expression into parameterized SQL and binds the values separately. The repository executes a separate `COUNT(*)` for the page total and loads items with `selectin` eager loading, avoiding one item query per invoice (the N+1 pattern). The actual models/repository are linked from [17-code-walkthrough.md](17-code-walkthrough.md).

## Concurrency, locks and isolation

- **Dirty read:** seeing uncommitted data; PostgreSQL prevents this, and its Read Uncommitted behaves like Read Committed.
- **Non-repeatable read:** same row differs on a second read; actual two-connection Read Committed demo returned 1 then 2.
- **Phantom:** repeated predicate query sees newly inserted matching rows; PostgreSQL Repeatable Read snapshot prevents this inside one transaction.
- **Lost update:** one writer overwrites another's based-on-old-value change; use atomic SQL, row locks or optimistic version checks for update workflows.
- **Row lock:** protects rows being changed/locked. **Table lock:** protects table operations at a broader scope; ordinary reads/writes usually use row locks plus table-level lock modes.
- **Optimistic locking:** check a version/value at write time and reject stale writes. **Pessimistic locking:** lock before changing. Current invoice records are append-only through this API, so neither update strategy is implemented.
- **Deadlock:** lock-wait cycle; PostgreSQL aborts a victim transaction. Keep transactions short and acquire multiple locks in consistent order.
- PostgreSQL's default is **Read Committed**. Our actual Repeatable Read demo saw 2 then 2 while another connection committed 3, because the first transaction kept its snapshot. Serializable asks PostgreSQL to reject executions it cannot make equivalent to a serial order; callers must be ready to retry serialization failures.
- Phase 2 sent 12 requests with one business reference: one 201, eleven 409, and one row persisted. Phase 3 now adds request-key replay in a separate table while retaining that business uniqueness rule; see [learning/05-concurrency-and-idempotency.md](05-concurrency-and-idempotency.md).
- **Autocommit:** PostgreSQL client mode normally commits each standalone statement automatically when no explicit transaction is open; our SQLAlchemy repository explicitly groups multi-row work.
- **SAVEPOINT:** lets a caller roll back a failed sub-operation while keeping an outer transaction usable. The current invoice creation does not swallow child-write failures, so it rolls back the entire invoice; savepoints can help future batch ingestion.

## Query and performance vocabulary

`EXPLAIN` shows planner intent; `EXPLAIN ANALYZE` executes the query and reports actual row/time observations. Sequential scans read table pages; index scans traverse the index and fetch matching rows. B-tree indexes suit ordered/range/equality access. A composite index's leftmost columns and order must match the workload. A unique index both enforces integrity and accelerates lookup; partial indexes target a subset; hash indexes serve equality in selected cases. Excess indexes cost space and make writes slower.

## Actual commands

```powershell
python -m pip install -e ".[database,test]"
./scripts/setup_local_postgres.ps1
./scripts/migrate.ps1 -Database development
./scripts/migrate.ps1 -Database test
python -m pytest -q
python scripts/demo_transaction.py
python scripts/demo_isolation.py
python scripts/demo_sql_queries.py
python scripts/demo_query_plans.py
```

## Common mistakes
- Assuming process memory is durable.
- Using SQLite tests to claim PostgreSQL locking behavior.
- Storing money as float/double precision.
- Relying only on app checks instead of a database unique constraint under concurrency.
- Running `DROP` or `TRUNCATE` against the wrong database.
- Committing `.env` or plaintext API keys.

## Interview revision
25 database Q&As are in [13-interview-questions.md](13-interview-questions.md). Main takeaway: PostgreSQL owns durable, constrained shared state; SQLAlchemy maps Python objects to SQL, but it does not remove the need to understand transactions, SQL, or generated queries.
