# Phase 1 interview questions

Answers describe the current Phase 1 code and its limitations.

1. **What happens when a client sends an HTTP request?** DNS/network delivery reaches Uvicorn, FastAPI middleware and routing run, the body is parsed and validated, service/repository logic executes, then a status, headers, and response body return. Hinglish: request route se service/repository tak jaati hai, phir response wapas.
2. **Why choose FastAPI?** It integrates Python type hints, Pydantic validation, and OpenAPI generation. Hinglish: typed schemas aur docs jaldi milte hain; production security/persistence phir bhi khud design karni hoti hai.
3. **What is REST?** An architectural style that exposes resources through a uniform interface and standard semantics.
4. **POST versus PUT?** POST commonly creates or triggers an operation and is not inherently idempotent; PUT replaces a resource and is defined as idempotent.
5. **What is an idempotent API operation?** Repeating the same operation has the same intended effect as performing it once. Hinglish: repeat karne se extra duplicate side effect na ho.
6. **How does FastAPI validate requests?** It parses request data against type hints/Pydantic models and returns a validation response before the handler runs if constraints fail.
7. **What is dependency injection?** Supplying an object's dependency from outside the consumer; our routes receive a service that wraps a repository.
8. **What is ASGI?** An asynchronous interface standard between Python web servers and applications; Uvicorn speaks ASGI to FastAPI.
9. **Concurrency versus parallelism?** Concurrency overlaps progress among tasks; parallelism runs tasks simultaneously, typically on multiple cores.
10. **How does Python's event loop work?** It schedules coroutines and resumes them when awaited non-blocking operations are ready. Blocking calls stall that loop's thread.
11. **What if 1,000 clients access this API simultaneously?** This demo uses synchronous handlers and one in-process memory repository, with no load test or horizontal coordination. We must measure it; production would need durable shared storage, capacity controls, and appropriate worker/server configuration.
12. **Why avoid floats for money?** Binary floating point can represent decimal fractions approximately, causing rounding surprises. Decimal supports base-10 arithmetic and explicit rounding. Hinglish: paise-level hisaab mein predictable rounding chahiye.
13. **How are errors handled?** Validation, not-found, conflict, HTTP, and unexpected failures map to JSON error envelopes with request IDs; unexpected details are logged rather than exposed.
14. **How would you design an e-invoicing API?** Separate submission acceptance from provider processing, persist idempotency and job state transactionally, model lifecycle transitions, and reconcile ambiguous timeouts before retries.
15. **What is a Pydantic response model?** A declared output shape that validates/serializes returned data and contributes to OpenAPI documentation.
16. **Why use a repository interface?** It isolates service logic from persistence choices; the current implementation is in-memory and can later be replaced behind the same contract.
17. **Why is 201 used here?** The API creates a local invoice record synchronously, even though it does not submit to a provider.
18. **Why would a future queue return 202?** The API could acknowledge durable acceptance while a worker completes provider processing later.
19. **Why use request correlation IDs?** One identifier connects an HTTP response to its structured log entries, simplifying investigation.
20. **Is this API tax compliant?** No. It uses explicitly documented demonstration arithmetic and does not implement jurisdictional tax rules, e-invoice schemas, or provider integration.

## Phase 2 database interview questions

Each answer is professional English followed by a Hinglish explanation. These answers describe the current implementation, not future jobs/authentication.

1. **Why PostgreSQL instead of MongoDB for InvoiceGuard?** PostgreSQL gives this MVP relational foreign keys, unique/check constraints, transactions, and NUMERIC types that map directly to invoices and line items. **Hinglish:** Invoice aur items ka relation aur integrity rules SQL mein seedhe express hote hain; MongoDB useful ho sakta hai when document flexibility is the priority.
2. **What is ACID?** Atomicity, consistency, isolation, and durability describe core transaction guarantees. **Hinglish:** related writes all-or-none, rules valid, concurrent work controlled, and committed data persisted.
3. **What is a transaction?** A bounded unit of database work that commits all successful changes or rolls them back on failure.
4. **What happens if a transaction fails midway?** SQLAlchemy's `Session.begin()` context rolls back the transaction; our test proves an invoice header flushed before an invalid item is absent after rollback.
5. **Primary key versus unique key?** A primary key is the row's chosen identifier and is non-null; a unique constraint protects uniqueness of another candidate business key. **Project:** UUID ID versus `(tenant_id, reference_number)`.
6. **What is a foreign key?** A constraint requiring a referenced parent row to exist. **Project:** invoice tenant and item invoice references.
7. **How does an index work?** It maintains an additional searchable/orderable structure so the database can find rows without scanning/sorting every table row.
8. **When should you avoid an index?** If a column has little selectivity, is rarely queried, or write cost/storage outweigh read benefits. Every insert/update may maintain indexes.
9. **What is normalization?** Organizing tables to reduce duplicated facts and update anomalies. **Project:** items are separate rows; seller/buyer names remain invoice snapshots to preserve the submitted document's historic values.
10. **What is a race condition?** Outcome depends on interleaving concurrent operations. **Project:** two requests can pass an application-only duplicate check; database unique constraint arbitrates atomically.
11. **What is a deadlock?** Transactions wait on locks held by one another in a cycle; PostgreSQL aborts one transaction so the other can proceed.
12. **What is MVCC?** PostgreSQL keeps row versions so transactions can read a consistent snapshot while other transactions write, reducing reader/writer blocking.
13. **What is transaction isolation?** Rules for which concurrent changes a transaction may observe. PostgreSQL defaults to Read Committed; our two-connection demo also exercised Repeatable Read.
14. **Flush versus commit?** Flush sends pending ORM changes to the database inside the current transaction; commit makes the transaction permanent. **Hinglish:** flush transaction ke andar SQL chalata hai; commit final karta hai.
15. **What is connection pooling?** Reuse a bounded set of database connections instead of opening a new TCP connection for every operation. Our engine sets a pool size and overflow limit.
16. **What is the N+1 query problem?** One query loads N parents and then one extra query per parent for relationships. Our list response uses `selectin` loading to batch invoice items.
17. **Why Decimal and NUMERIC for money?** Decimal base-10 arithmetic plus PostgreSQL NUMERIC(14,2) avoids binary floating point approximation in totals.
18. **How do database constraints prevent duplicates?** PostgreSQL checks a unique index/constraint as part of each write, including concurrent writes. InvoiceGuard maps that named violation to HTTP 409.
19. **How would you handle concurrent invoice submissions?** Persist an idempotency key and payload hash under a unique tenant/key constraint, then return the existing result for a matching replay. Current Phase 2 only constrains tenant/reference; full idempotency is Phase 3.
20. **How do you safely change a production schema?** Add backward-compatible migrations, deploy code that can handle both shapes, backfill in bounded work, then remove old columns only after old code is gone. Alembic revisions provide version history.
21. **Why use NUMERIC(14,2)?** It gives an explicit precision/scale ceiling for currency values and exact decimal storage; amounts exceeding it are rejected by the database.
22. **Read Committed versus Repeatable Read?** Read Committed takes a new committed snapshot for each statement; Repeatable Read keeps one transaction snapshot. Our execution demo observed values 1 then 2 in Read Committed, and 2 then 2 in Repeatable Read.
23. **What does Alembic do?** It records ordered schema revisions and applies upgrades/downgrades. Models describe mappings; migrations change the actual database schema.
24. **Why separate migration owner and app roles?** The owner can change schema; the app role can perform DML but cannot create roles/databases or alter schema. This limits runtime privileges.
25. **Why synchronous SQLAlchemy instead of async SQLAlchemy?** The API routes are synchronous `def` endpoints which FastAPI runs in its worker thread pool, so synchronous Psycopg fits without blocking an event loop. Async would be another consistent option if the application used async routes and driver end-to-end.
