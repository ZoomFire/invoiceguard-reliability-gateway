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
19. **How does InvoiceGuard handle concurrent invoice submissions now?** Phase 3 persists a canonical request fingerprint under a unique `(tenant_id, operation, idempotency_key)` constraint and replays the associated invoice for matching retries. The separate `(tenant_id, reference_number)` constraint blocks the same business invoice sent under a different key.
20. **How do you safely change a production schema?** Add backward-compatible migrations, deploy code that can handle both shapes, backfill in bounded work, then remove old columns only after old code is gone. Alembic revisions provide version history.
21. **Why use NUMERIC(14,2)?** It gives an explicit precision/scale ceiling for currency values and exact decimal storage; amounts exceeding it are rejected by the database.
22. **Read Committed versus Repeatable Read?** Read Committed takes a new committed snapshot for each statement; Repeatable Read keeps one transaction snapshot. Our execution demo observed values 1 then 2 in Read Committed, and 2 then 2 in Repeatable Read.
23. **What does Alembic do?** It records ordered schema revisions and applies upgrades/downgrades. Models describe mappings; migrations change the actual database schema.
24. **Why separate migration owner and app roles?** The owner can change schema; the app role can perform DML but cannot create roles/databases or alter schema. This limits runtime privileges.
25. **Why synchronous SQLAlchemy instead of async SQLAlchemy?** The API routes are synchronous `def` endpoints which FastAPI runs in its worker thread pool, so synchronous Psycopg fits without blocking an event loop. Async would be another consistent option if the application used async routes and driver end-to-end.

## Phase 3 concurrency and idempotency interview questions

Each professional answer is followed by a Hinglish explanation. These answers describe the implemented local feature, not a claimed Marmin implementation.

1. **What is idempotency?** Repeating a logical operation with the same key and same input produces one durable effect. InvoiceGuard returns the original invoice on replay. **Hinglish:** ek request 1 baar bhejo ya retry ho, invoice row ek hi bane.
2. **Why is it important in financial systems?** A client may time out after the database commits and cannot tell whether to retry. Idempotency makes that retry safe. **Hinglish:** response kho sakta hai, commit nahi; same key se result dobara milta hai.
3. **Is POST idempotent by default?** No. HTTP POST may create a new resource each time; application-level key handling adds a replay contract. **Hinglish:** POST ko khud se retry-safe assume nahi karte.
4. **How do you make POST idempotent?** Require a scoped key, canonicalize/fingerprint the request, store the result transactionally under a database unique constraint, and replay it for matching retries. **Hinglish:** same input + same key ko pehchaan kar purana result do.
5. **What is a race condition?** Interleaving concurrent operations causes an outcome that depends on timing, such as two check-then-insert requests both seeing no row.
6. **What is a critical section?** Code that accesses shared mutable state and needs coordination. Here PostgreSQL's unique insert arbitrates concurrent claims.
7. **Concurrency versus parallelism?** Concurrency overlaps task progress; parallelism executes at the same instant. Multiple database connections may interleave whether or not CPU work is parallel.
8. **Why does the Python GIL not prevent this race?** It does not make multiple SQL statements one transaction and does not coordinate other processes/hosts. PostgreSQL handles the shared durable state.
9. **What is a mutex?** A lock coordinating threads in one process. It is insufficient for multiple Uvicorn workers or API instances and is not our cross-instance correctness mechanism.
10. **What is an atomic operation?** A state transition observed as one indivisible unit. The claim, invoice, items and completion update commit in one PostgreSQL transaction.
11. **Why is check-before-insert unsafe?** Another request can insert after the check and before this insert. A database unique constraint is the final authority.
12. **How does a unique constraint handle concurrent inserts?** PostgreSQL arbitrates conflicting index entries; one transaction commits the key, and the competing INSERT resolves against that row. Application code then reads its committed state.
13. **How does INSERT ON CONFLICT work here?** It attempts the composite unique insert and uses DO NOTHING when another transaction already owns the same tenant/operation/key; we then compare the stored fingerprint.
14. **What is a request fingerprint?** A deterministic digest of the normalized semantic request, used to distinguish a legitimate retry from reusing one key for different data.
15. **Why SHA-256?** It is widely available and deterministic for compact content comparison. It is not an authorization token or encryption.
16. **Hashing versus encryption?** Hashing is one-way verification; encryption is reversible with a key. Our fingerprint cannot reconstruct the invoice payload.
17. **What if a key is reused with different data?** Return 409 and keep the original committed invoice unchanged.
18. **Why return 409?** The new request conflicts with the existing meaning of that key or with the tenant's business invoice reference.
19. **What if the server crashes after commit?** The retry finds the completed database record and reserializes its linked invoice response; no second invoice is created.
20. **How does it work across multiple API instances?** All instances share PostgreSQL's unique constraint and transaction; no process-local lock is needed.
21. **What is a deadlock?** Transactions wait in a cycle on resources. PostgreSQL aborts one; keep transactions short and consider bounded retries only for known transient serialization/deadlock errors. Current claim/create path has no explicit retry loop.
22. **How does isolation affect this?** Isolation determines statement snapshots and anomalies. The unique constraint still arbitrates uniqueness independently of a preflight read.
23. **How prevent duplicate payment processing?** Persist an operation key at the local boundary; for a remote payment provider, also use its documented idempotency contract and reconcile ambiguous outcomes.
24. **Does local idempotency guarantee exactly-once provider delivery?** No. The local invoice transaction cannot atomically commit a remote HTTP side effect. A later outbox/job and reconciliation flow is required.
25. **How was concurrency tested?** Ten independent TestClient requests use the same PostgreSQL repository/connection pool. Tests assert all responses, one non-replay winner, identical invoice IDs, and exactly one committed invoice and idempotency row. A live script measures 10/50/100 attempts locally.
26. **Why separate idempotency records from invoices?** They represent request delivery/replay identity, while invoice reference is business identity. Separate scope/lifecycle avoids mixing transport keys with accounting fields.
27. **Why no automatic key expiration?** A late retry after deletion could create a second financial transaction. Retention and tombstones need an explicit recovery and legal policy.
28. **How are tenants isolated today?** The API uses one fixed demo tenant server-side; no client tenant selector exists. Tests call the repository with another internal tenant and verify the same key is independent.
29. **Why not Redis distributed locks?** PostgreSQL is already the durable authority for these invoice writes. A second lock service would add failure modes without improving correctness for this MVP.
30. **How is a failed transaction recovered?** The Session.begin context rolls back the claim, header and items. A retry can claim the same key. Unexpected integrity errors are not swallowed.

## Phase 5 distributed systems and worker interview questions

1. **Why use a durable queue?** Persisting work in PostgreSQL means a process restart does not lose accepted work. **Hinglish:** job database me hai, RAM me nahi; restart ke baad bhi worker ise dhoond lega.
2. **Why separate API and worker?** The API can acknowledge quickly while slow provider I/O runs independently and can scale separately. **Hinglish:** API ka kaam job likhna; worker ka kaam bahar call karna.
3. **Why is the invoice and job one transaction?** Either both commit or neither does, so no accepted invoice is left without its required work. **Hinglish:** invoice bana par job nahi bana, aisi aadhi state nahi chahiye.
4. **What does `FOR UPDATE SKIP LOCKED` do?** It locks a selected row and lets concurrent workers skip locked rows to claim different jobs. **Hinglish:** jis job par lock hai usko chhodkar doosra worker agli job uthata hai.
5. **Why commit before provider HTTP?** A remote call may be slow or hang; keeping a DB transaction open would hold locks and consume connections. **Hinglish:** provider ka wait karte waqt database lock pakad ke nahi rakhna.
6. **What is a lease?** A time-bounded claim that permits recovery if its worker disappears. **Hinglish:** worker ko thodi der ke liye kaam diya; expire hua to doosra le sakta hai.
7. **What is a fencing token?** A monotonically increasing claim number that rejects writes from an older worker. **Hinglish:** naya worker token 2 le; purana token 1 ab result save nahi kar sakta.
8. **Does fencing stop duplicate external calls?** No. It fences database writes, but cannot undo a request the provider already received. **Hinglish:** database update rok sakta hai; provider ko gaya call wapas nahi bula sakta.
9. **What is at-least-once processing?** A job may run again after crash or lease expiry so work is not silently lost. **Hinglish:** kaam chhootne se bachane ke liye kabhi dobara chal sakta hai.
10. **Why can’t arbitrary systems guarantee exactly once?** Local DB and remote provider do not share one atomic commit protocol. **Hinglish:** apna database aur provider ek hi transaction me commit nahi karte.
11. **What is the transactional outbox pattern?** Store business change and intent-to-publish in one local transaction, then relay it; delivery remains at least once. InvoiceGuard's durable job acts as a local queue record, but remote effects still need idempotency/reconciliation. **Hinglish:** data aur “baad me bhejna hai” dono ek transaction me save.
12. **What is an ambiguous outcome?** The client lacks evidence whether the provider accepted the request, commonly after timeout or malformed response. **Hinglish:** response nahi mila, par provider ne kaam kiya ho sakta hai.
13. **What is reconciliation?** Querying provider state by a stable reference to resolve an ambiguous attempt before deciding what to do next. **Hinglish:** wahi reference poochhkar pata karo provider ne invoice liya tha ya nahi.
14. **When is retry safe?** Only when provider semantics establish the operation did not take effect, or a documented idempotency key makes repetition safe. **Hinglish:** pakka ho ki pehli baar effect nahi hua tabhi POST dobara.
15. **Why is mock `not_found` treated specially?** Its one SQLite store makes lookup strongly consistent; a real provider may be eventually consistent, so absence may be inconclusive. **Hinglish:** demo ki guarantee real provider par bina proof nahi lagate.
16. **What is exponential backoff?** Increasing delay between attempts reduces pressure during outages. **Hinglish:** baar-baar turant call nahi; har baar gap badhao.
17. **Why add jitter?** Random variation prevents many workers from retrying in a synchronized burst. **Hinglish:** sab workers ek hi second me line na laga dein.
18. **How does `Retry-After` interact with local backoff?** Treat it as a lower bound on next attempt time, even if longer than the normal cap. **Hinglish:** provider bole 10 second baad, to 2 second wale local rule se pehle mat jao.
19. **Why persist `scheduled_at` instead of sleeping?** A worker can serve other jobs and the schedule survives restart. **Hinglish:** worker soega nahi; database me waqt likhkar doosra kaam karega.
20. **Dead letter versus manual review?** Dead letter means known-safe automated attempts exhausted; manual review means an external outcome remains ambiguous. **Hinglish:** pehle me retry policy khatam; doosre me insaan ko pehle sachchai dekhni hai.
21. **How does crash recovery distinguish before and after I/O?** A durable execution-stage marker is committed immediately before the network call. **Hinglish:** database me pehle nishan likho ki ab bahar call shuru hogi.
22. **Why is the external-start marker conservative?** A crash just after writing it but before sending may cause extra lookup, but avoids an unsafe blind duplicate. **Hinglish:** kabhi zaroorat se zyada check hoga, par duplicate risk kam hoga.
23. **What does heartbeat show?** Last-seen time, status, and active job; it is a liveness hint, not proof that provider work will succeed. **Hinglish:** worker recently zinda dikha, iska matlab kaam complete hona guaranteed nahi.
24. **Which queue metrics matter?** Ready depth, oldest-ready age, attempt counts, completion latency, dead letters, manual review, and stale workers. **Hinglish:** kitni job padi, sabse purani kitni der se, aur kitni atki.
25. **How would you scale worker throughput?** Add workers sharing PostgreSQL and measure DB/provider limits; `SKIP LOCKED` distributes rows. Then tune bounded concurrency, pools, provider limits, and lease renewal from load data. **Hinglish:** pehle measurements, phir workers badhao; provider limit ka bhi khayal.
26. **What bottlenecks appear at one million invoices/day?** Average is about 11.6/sec, but peaks, indexes, connection pools, provider quotas, and audit write volume dominate sizing. Partition/archive only after measured evidence and retention requirements. **Hinglish:** average chhota lag sakta hai, par peak aur provider quota asli limit bana sakte hain.
27. **How would you handle PostgreSQL outage?** API readiness fails and cannot atomically accept new work; existing worker operations fail and retry after connectivity returns. Do not acknowledge unpersisted work. **Hinglish:** database unavailable ho to job save nahi hua; client ko accepted bolna galat hoga.
28. **How avoid hot-row contention?** Each job is an independent row; short transactions and skip-locked claims reduce waiting. A single global queue counter would create a hotspot and is avoided. **Hinglish:** alag job rows par workers kaam baantte hain; ek global counter par sabko nahi rokte.
29. **Why keep audit events?** Mutable job rows show current truth; append-only events explain how it got there and support debugging/operator review. **Hinglish:** current status alag; pehle kya-kya hua uska timeline alag.
30. **What are the biggest production gaps?** Provider contract proof, auth/tenant authorization, lease renewal, load testing, alerting, retention, deployment, and secure operator workflows. The local mock proves mechanics, not production readiness. **Hinglish:** demo mechanics sikhata hai; production se pehle identity, load aur provider proof chahiye.
# Phase 6 — security and webhook interview questions

For each item, first answer in English, then use the Hinglish prompt to check your intuition. Project-specific answers describe current local behavior only.

1. **Authentication vs authorization?** Authentication verifies a credential and constructs identity; authorization checks that identity's permission. *Gate pe ID, room par badge.*
2. **401 vs 403?** 401 means identity is absent or invalid; 403 means identity is valid but lacks the required scope. *Pehle identity, phir permission.*
3. **Why API keys for ERP clients?** They are simple machine credentials with tenant binding, expiry, revocation and scopes. *Server-to-server client ko user login session nahi chahiye.*
4. **How are keys stored?** InvoiceGuard stores SHA-256 digest and indexed nonsecret prefix; raw key is shown once. *Secret ko baad mein dekhna possible nahi.*
5. **Why SHA-256 for API keys but not passwords?** Random key entropy is high; a human password is guessable and needs a slow memory-hard KDF. *Random 256-bit key vs chhota human password.*
6. **Why constant-time comparison?** It reduces timing leakage while checking secrets/signatures. *Match kitne characters hue, response time se guess karna mushkil hota hai.*
7. **What is a scope?** A named permission checked by the backend per route. *Key valid hone se har action allowed nahi hota.*
8. **API key vs JWT?** API key is a long-lived client credential with server-side revocation; JWT is a signed claims token with expiry and issuer/audience validation. *JWT automatically authorization nahi karta.*
9. **Is JWT encrypted?** Usually no: Base64URL encoding plus signature does not hide payload claims. *Encoded text readable hota hai.*
10. **What is OAuth?** A delegation framework for clients to obtain scoped tokens without sharing a user's password. *Third party ko limited access dena.*
11. **What is multi-tenancy?** Multiple customer organizations share an app while their records remain isolated. *Same building, alag locked offices.*
12. **How prevent BOLA?** Check object ownership on every lookup and mutation, not just UUID randomness. *ID guess mushkil hona authorization nahi.*
13. **How is tenant selected?** From the authenticated key row; request data cannot select it. *Tenant id client se nahi lete.*
14. **Application isolation vs PostgreSQL RLS?** App adds tenant predicates; RLS enforces row policy in DB too. Current repo uses app predicates only. *Defense in depth future step.*
15. **Hash vs encryption?** Hash is one-way verification; encryption is reversible with a key. *Key ko verify karna hai, recover nahi.*
16. **What is HMAC?** A keyed message authentication code that verifies origin under shared-key trust and integrity. *Secret ke saath sealed envelope.*
17. **HMAC vs digital signature?** HMAC shares one secret; digital signature uses private/public keys and supports public verification. *Shared secret vs asymmetric proof.*
18. **Why raw-body signing?** It authenticates exact transmitted bytes; parse/reserialize can change byte representation. *Whitespace bhi signature bytes ka hissa.*
19. **Why isn't HMAC enough for replay defense?** A previously valid signed request remains valid if replayed. Timestamp and unique event ID persistence are separate. *Old envelope par same seal valid rahega.*
20. **What is a webhook?** Provider initiated HTTP notification after an event. *Provider khud callback karta hai.*
21. **Webhook vs polling?** Webhook sends updates when available; polling repeatedly asks and consumes request capacity. *Doorbell vs baar-baar darwaza check.*
22. **What is at-least-once delivery?** A provider retries until acknowledgement, so duplicates are possible. *ACK lost hua toh event phir aa sakta hai.*
23. **How deduplicate events?** Unique provider/account/event key plus digest comparison; identical retry is acknowledged, changed content is rejected. *Same ticket retry safe, ticket reuse with different order conflict.*
24. **What is an inbox pattern?** Persist inbound event durably, ACK, then process idempotently. *Received parcel pehle register hota hai.*
25. **Why ACK after commit?** If DB persistence fails, sender must see failure and retry. *Commit se pehle 2xx data loss kar sakta hai.*
26. **How handle event ordering?** Use provider sequence/version only when contract guarantees it; otherwise consume latest authoritative state and protect terminal transitions. *Timestamp alone total order nahi.*
27. **What does mock revision mean?** Synthetic monotonic counter used to test stale events; not claimed as a Marmin field. *Demo mechanism, provider contract nahi.*
28. **How safely fetch resource_url?** Restrict to fixed host/path, reject redirects, validate TLS; never fetch arbitrary user-supplied URL. *SSRF se internal service hit ho sakti hai.*
29. **What is SQL injection?** Attacker input changes SQL structure; parameterized ORM expressions keep input as values. *String concat SQL avoid.*
30. **Does ORM eliminate SQL injection?** No; unsafe raw SQL, dynamic identifiers or string-built filters can remain vulnerable. *ORM tool hai, automatic shield nahi.*
31. **What is CORS?** Browser policy controlling cross-origin browser requests; it is not API authentication. *curl/browser ke bahar CORS nahi rokti.*
32. **What is CSRF?** A browser is tricked into sending ambient cookies; explicit API-key header and no cookie sessions change this threat. *Cookie automatically saath jaati hai.*
33. **What is XSS?** Untrusted content executes script in a browser origin; current API has no HTML UI. *Future frontend needs output encoding/CSP.*
34. **What is SSRF?** Server is induced to fetch attacker-controlled destinations; current mock is loopback-fixed and redirects disabled. *Server ko internal URL par bhejna.*
35. **What is a token bucket?** Tokens refill over time and each request consumes one; excess receives 429. Current limits are per process. *Local bucket multiple replicas mein shared nahi.*
36. **How do you manage secrets?** Keep out of source control/logs, inject via environment/secret manager, scope, expire and rotate. *Leak ho toh revoke/rotate.*
37. **What is an audit event?** Durable, sanitized record of who changed state and why. *Investigation ke liye timeline.*
38. **What happens on DB failure during webhook receipt?** No durable event means no successful ACK; provider can retry. *Fail closed.*
39. **Marmin vs mock signature?** Marmin docs current use raw-body HMAC-SHA256 Base64 in `X-HMAC-Signature`; mock v1 signs timestamp + event ID + raw body and hex-encodes. *Protocols mix nahi karne.*
40. **How would you secure an enterprise e-invoicing API?** Threat model, strong machine identity, per-tenant authorization, audited state changes, durable idempotency/inbox, rate controls, secret rotation and provider contract tests. *Har boundary par trust verify.*

Understanding checkpoint is still pending; implementation evidence is not proof of learner mastery.
