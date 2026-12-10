# InvoiceGuard technical interview bank — 150 questions

Answers are concise interview models, not a script to memorize. The Hinglish note explains the core intuition. Follow-up questions are included so practice can go deeper. Code references are listed once per category and point to the actual implementation; concepts not implemented are labeled accordingly. Difficulty: E = easy, M = medium, H = hard.

## Python — 20

References: [provider contracts](../app/providers/contracts.py), [worker](../app/worker.py), [repository records](../app/repositories/invoices.py), [auth](../app/core/auth.py).

1. **What is a Python protocol? (M)** EN: A structural interface checked by typing tools; implementations need not inherit. HI: Same methods ka contract, parent class zaroori nahi. Follow-up: How is `EInvoiceProvider` used? Ref: `contracts.py`; M.
2. **Why use type hints? (E)** EN: They communicate contracts and let static tools find mismatches; they do not validate runtime input. HI: Hints editor/checker ko guide karte hain, runtime guard nahi. Follow-up: What validates API JSON? Ref: Pydantic schemas; E.
3. **When is a dataclass useful? (E)** EN: For compact typed data records with generated initialization and comparisons. HI: Data carry karne wali class boilerplate kam karti hai. Follow-up: Why is `Principal` frozen? Ref: `auth.py`; E.
4. **What does `frozen=True` do? (E)** EN: Prevents attribute reassignment after construction, supporting safer value-like objects. HI: Object banne ke baad fields reassign nahi kar sakte. Follow-up: Does it deep-freeze nested objects? Ref: `Principal`; M.
5. **Why composition over inheritance? (M)** EN: It combines collaborators without imposing a fragile class hierarchy. HI: Behavior ko objects jod kar reuse karna, parent chain se nahi. Follow-up: Where is a provider injected? Ref: `main.py`; M.
6. **What is a context manager? (E)** EN: A construct that guarantees setup/cleanup around a block, including on exceptions. HI: `with` block resource cleanup reliable banata hai. Follow-up: How does SQLAlchemy transaction use it? Ref: `invoices.py`; E.
7. **Difference between `flush` and `commit`? (M)** EN: Flush sends SQL within the transaction; commit makes the transaction durable. HI: Flush DB ko statements bhejta hai; commit final karta hai. Follow-up: Why flush before linking IDs? Ref: invoice repository; M.
8. **Why use custom exceptions? (M)** EN: They preserve domain meaning so API/worker layers can classify failures. HI: Error type se safe retry/conflict behavior choose hota hai. Follow-up: Which exception means outcome uncertain? Ref: `submissions.py`; M.
9. **How do Python modules/packages help? (E)** EN: They group responsibilities and create import boundaries. HI: Related code alag files/packages mein organized hota hai. Follow-up: Where is provider code separated? Ref: `app/providers/`; E.
10. **What is a generator? (E)** EN: A lazy iterator yielding values on demand, reducing materialized data. HI: Saari list ek saath banaye bina item-by-item values. Follow-up: Where could streaming help? Ref: none used for invoice flow; M.
11. **What is a decorator? (E)** EN: A callable that wraps or transforms another callable. HI: Function ke around extra behavior ka wrapper. Follow-up: Which FastAPI decorators register routes? Ref: `api/v1.py`; E.
12. **What does Python's GIL mean? (M)** EN: In CPython, one thread executes Python bytecode at a time; I/O threads can still overlap waits. HI: CPU Python code threads se parallel nahi hota, network wait overlap ho sakti hai. Follow-up: What would CPU-heavy invoice conversion need? Ref: worker is I/O-bound; H.
13. **Threads vs processes? (M)** EN: Threads share memory and suit blocking I/O; processes isolate memory and can parallelize CPU work. HI: I/O ke liye threads, CPU work ke liye processes consider karo. Follow-up: Is this worker process-pooled? Ref: `worker.py`; M.
14. **What is a coroutine? (M)** EN: An awaitable computation that cooperatively yields control at `await`. HI: Event loop ko wait ke dauran doosra kaam karne deti hai. Follow-up: Is invoice route async? Ref: `api/v1.py`; M.
15. **Why not make every route async? (M)** EN: Async helps only when called dependencies are nonblocking; sync DB/provider calls can block the event loop. HI: Async keyword lagane se blocking I/O magically nonblocking nahi hota. Follow-up: How are sync FastAPI endpoints run? Ref: route definitions; H.
16. **What is dependency inversion? (M)** EN: High-level workflow depends on an abstraction rather than a concrete provider class. HI: Worker interface par depend karta hai, mock ki detail par nahi. Follow-up: How does test inject provider? Ref: `create_app`; M.
17. **How are credentials compared safely here? (M)** EN: Store a digest and compare candidate digests with constant-time `compare_digest`. HI: Plain key store nahi, digest compare hota hai. Follow-up: Does SHA-256 itself encrypt the key? Ref: `auth.py`; H.
18. **What is exception chaining? (M)** EN: `raise ... from exc` preserves the underlying cause while exposing a domain-level error. HI: Caller ko clean error mile aur debugging cause bhi bache. Follow-up: Where is DB outage mapped? Ref: `invoices.py`; M.
19. **Why normalize Decimal before hashing? (H)** EN: Equivalent decimal formatting should produce a stable semantic request fingerprint. HI: `1.0` aur `1.00` same meaning ho to replay same pehchane. Follow-up: How are line item order differences handled? Ref: `idempotency.py`; H.
20. **How should you investigate a Python test failure? (M)** EN: Reproduce minimally, inspect the first meaningful traceback, isolate a boundary, then assert behavior. HI: Pehle chhota reproducible case, phir root cause; assertion kamzor mat karo. Follow-up: How did you debug a real failure? Ref: learning debugging journal; M.

## REST APIs and FastAPI — 20

References: [API routes](../app/api/v1.py), [app composition](../app/main.py), [schemas](../app/schemas/invoice.py).

21. **What makes an API REST-like? (E)** EN: Resource-oriented URLs, standard HTTP semantics and stateless requests. HI: Resource ko URL se identify karo, method/status ka standard meaning rakho. Follow-up: Is every endpoint perfectly RESTful? Ref: routes; M.
22. **What is FastAPI's main role here? (E)** EN: Define HTTP routes, validate/serialize data, compose dependencies and generate OpenAPI. HI: Request ko typed Python path se response tak le jaata hai. Follow-up: Which layer owns persistence? Ref: route/service; E.
23. **What is ASGI? (M)** EN: An async-capable Python server/application interface for HTTP and other protocols. HI: Uvicorn aur FastAPI ke beech standard handshake. Follow-up: What does Uvicorn do? Ref: `main.py`; M.
24. **When should POST return 201? (E)** EN: When the requested resource was created; here invoice exists even while provider work is queued. HI: Local resource create hua, external processing abhi queued ho sakti hai. Follow-up: Why not return provider accepted? Ref: create route; M.
25. **Why is GET idempotent? (E)** EN: Repeating a read should not create additional side effects. HI: GET dobara karne se naya invoice/job nahi banta. Follow-up: Which provider status endpoint is read-only? Ref: route; E.
26. **What does Pydantic validate? (E)** EN: Shape, types and declared constraints at the API boundary. HI: JSON ko expected typed schema mein check karta hai. Follow-up: What remains a DB constraint? Ref: schemas/models; M.
27. **What is FastAPI dependency injection? (M)** EN: Declared dependencies resolve per request and compose auth/services without manual route wiring. HI: Function parameters ke through shared auth/repository behavior milta hai. Follow-up: How does `require_scope` compose? Ref: `auth.py`; M.
28. **What is middleware? (E)** EN: Request/response wrapping logic applied across routes. HI: Har request ke around common processing. Follow-up: Which middleware adds request ID? Ref: `app/core/middleware.py`; E.
29. **Why standardized errors? (M)** EN: Stable error envelopes let clients handle validation, conflict and outage consistently. HI: Har error ka predictable format client ko easy banata hai. Follow-up: What metadata is included? Ref: `main.py`; M.
30. **401 vs 403? (E)** EN: 401 means authentication is missing/invalid; 403 means authenticated identity lacks permission. HI: 401 key problem, 403 scope kam hai. Follow-up: What happens for a missing key? Ref: `auth.py`; E.
31. **When return 409? (E)** EN: When a request conflicts with current resource/idempotency state. HI: Key ko different payload se reuse karne par conflict. Follow-up: Is duplicate reference also 409? Ref: `api/v1.py`; E.
32. **What does 422 mean here? (E)** EN: Request structure or domain validation failed before creation. HI: Request ka data schema/business rule se match nahi hua. Follow-up: How is validation envelope shaped? Ref: `main.py`; E.
33. **What does 429 signal? (E)** EN: Caller exceeded a quota; `Retry-After` can indicate when to try again. HI: Rate limit hit, header next retry ka wait bata sakta hai. Follow-up: Is limiter distributed? Ref: `rate_limit.py`; M.
34. **What does 503 signal? (E)** EN: Required service/storage is unavailable; caller may retry according to policy. HI: DB/auth service unavailable hai; transient failure. Follow-up: How does `/ready` differ from `/health`? Ref: `main.py`; E.
35. **How is an idempotency key passed? (E)** EN: An opaque `Idempotency-Key` header scopes client retries to one operation. HI: Same logical request ko same key do. Follow-up: What if body changes? Ref: create route; E.
36. **Why paginate? (E)** EN: Bound response size and query work as records grow. HI: Ek call mein limited page laate hain. Follow-up: What is max page size? Ref: API query; E.
37. **What is OpenAPI? (E)** EN: Machine-readable API schema used for docs and client tooling. HI: Endpoints/schema ka standard contract document. Follow-up: Where served? Ref: FastAPI defaults; E.
38. **What is lifespan handling? (M)** EN: Startup/shutdown scope for shared resources such as DB engines and HTTP clients. HI: Process start/stop par resources open/close. Follow-up: Which resources close here? Ref: `main.py`; M.
39. **How is request size limited? (M)** EN: Middleware rejects bodies above configured size before parsing/processing. HI: Huge payload ko app resources exhaust karne se roko. Follow-up: Is this enough against all DoS? Ref: middleware; H.
40. **Why separate route, service, repository? (M)** EN: HTTP concerns, use-case coordination and persistence are independently testable. HI: Har layer ka ek clear kaam. Follow-up: Where is fingerprint created? Ref: service/repo; M.

## SQL and PostgreSQL — 20

References: [models](../app/db/models.py), [schema guide](../docs/DATABASE_SCHEMA.md), [SQL practice](07-sql-practice.md).

41. **Why PostgreSQL for invoices? (E)** EN: Relational constraints and ACID transactions protect related financial records. HI: Invoice/items/job ko consistent rakhne ke built-in guarantees. Follow-up: When would a document DB fit? Ref: models; E.
42. **What is a primary key? (E)** EN: A unique row identity, referenced by related tables. HI: Row ki unique pehchaan. Follow-up: Why UUIDs here? Ref: models; E.
43. **What is a foreign key? (E)** EN: A database-enforced reference to a related row. HI: Galat/nonexistent parent row se relation rokta hai. Follow-up: What delete behavior is used? Ref: migrations; E.
44. **Why a unique tenant/reference constraint? (M)** EN: It prevents duplicate business invoice references under concurrency at the database boundary. HI: Concurrent requests bhi same tenant mein duplicate reference commit nahi kar sakte. Follow-up: Why tenant-scoped? Ref: initial migration; M.
45. **What is normalization? (M)** EN: Organizing facts to reduce duplication and update anomalies. HI: Same fact baar-baar inconsistent copy na ho. Follow-up: Why separate line items? Ref: schema; M.
46. **Why `NUMERIC` not float? (E)** EN: Decimal storage avoids binary floating-point approximation for financial values. HI: 0.1 jaise amounts binary rounding surprises se bachte hain. Follow-up: Does it define tax law? Ref: models; E.
47. **What is a transaction? (E)** EN: A group of statements committed or rolled back as one unit. HI: Sab write success, ya sab rollback. Follow-up: Which records form invoice creation transaction? Ref: repository; E.
48. **What are ACID properties? (M)** EN: Atomicity, consistency, isolation and durability characterize transaction guarantees. HI: All-or-nothing, valid state, controlled concurrency, committed data persistent. Follow-up: What does the app rely on most? Ref: PostgreSQL repo; M.
49. **What is MVCC? (H)** EN: PostgreSQL tracks row versions so readers can observe snapshots while writers proceed. HI: Readers/writers ko har baar table lock par serialize nahi karna padta. Follow-up: How does isolation change snapshots? Ref: isolation demo; H.
50. **What is an index? (E)** EN: An auxiliary structure that can speed reads at storage/write cost. HI: Lookup shortcut, par writes/storage mehnga. Follow-up: How to confirm use? Ref: query plan docs; E.
51. **Why composite index? (M)** EN: It can support queries filtering/order by a matching column prefix. HI: Multiple columns ke common query pattern ke liye. Follow-up: What is column order significance? Ref: migration 02; M.
52. **What does EXPLAIN ANALYZE do? (M)** EN: Executes a query and reports actual plan/timing and row estimates. HI: Query sach me kaise chala, actual time ke saath. Follow-up: Is one timing universal? Ref: `demo_query_plans.py`; M.
53. **What is `READ COMMITTED`? (M)** EN: Each statement sees a committed snapshot as of that statement start. HI: Transaction ke next statement mein newer commit dikh sakta hai. Follow-up: How does Repeatable Read differ? Ref: isolation demo; H.
54. **What is a deadlock? (M)** EN: Transactions wait on each other's locks in a cycle; DB aborts one. HI: Dono ek doosre ka lock chhodne ka wait karte hain. Follow-up: How reduce risk? Ref: jobs repo; H.
55. **What does `SKIP LOCKED` do? (H)** EN: It lets competing workers skip rows already locked by another claimant. HI: Busy job par wait nahi, next eligible job lo. Follow-up: What ordering tradeoff? Ref: `jobs.py`; H.
56. **What is a SQLAlchemy Session? (M)** EN: Unit-of-work/identity-map abstraction that coordinates DB operations and transactions. HI: ORM object changes ko transaction mein manage karta hai. Follow-up: Session lifetime here? Ref: `db/session.py`; M.
57. **What does Alembic solve? (E)** EN: Versioned schema change history and forward/backward migration operations. HI: DB schema changes repeatable and reviewable hote hain. Follow-up: Why not create tables on API startup? Ref: migrations; E.
58. **What is rollback? (E)** EN: Abort a transaction and discard uncommitted writes. HI: Current transaction ke pending changes cancel. Follow-up: Why did a bad line item leave no invoice? Ref: tests; E.
59. **What does `ON CONFLICT DO NOTHING` do here? (H)** EN: It attempts the unique idempotency insert and makes the DB constraint arbitrate races. HI: SELECT-then-INSERT race ke bajay unique constraint winner decide karta hai. Follow-up: How is loser handled? Ref: invoices repo; H.
60. **How would you inspect a slow query? (M)** EN: Capture query and parameters safely, inspect plan/rows/indexes, reproduce representative data, then measure. HI: Guess se index nahi; plan aur workload dekho. Follow-up: What did local index demo show? Ref: `docs/TEST_REPORT.md`; M.

## Distributed systems — 25

References: [worker](../app/worker.py), [jobs repo](../app/repositories/jobs.py), [queue architecture](../docs/QUEUE_ARCHITECTURE.md), [reconciliation](../docs/RECONCILIATION.md).

61. **What is a partial failure? (M)** EN: One component fails while others continue, leaving the caller uncertain. HI: Network path ka ek side fail, doosra side kaam kar chuka ho sakta hai. Follow-up: InvoiceGuard example? Ref: timeout test; M.
62. **Why use a background worker? (E)** EN: Separate slow/retriable provider work from the client request lifecycle. HI: Client ko jaldi durable queued ack; slow external call baad mein. Follow-up: What is committed before ack? Ref: invoice repo; E.
63. **Is PostgreSQL a queue here? (E)** EN: The app stores durable job rows in PostgreSQL and workers claim them. HI: Separate broker nahi; DB table mein durable work. Follow-up: What is tradeoff? Ref: queue docs; M.
64. **What does `SKIP LOCKED` prevent? (M)** EN: Multiple workers claiming the same locked job row at once. HI: Do worker ek hi row par wait/claim nahi karte. Follow-up: Does it guarantee global FIFO? Ref: jobs repo; H.
65. **What is a lease? (M)** EN: Temporary ownership that expires if a worker stops renewing/finishing. HI: Job ka time-limited claim. Follow-up: What happens on expiry? Ref: jobs repo; M.
66. **What is a fencing token? (H)** EN: A monotonically increasing claim generation used to reject stale worker updates. HI: Purane worker ka late write newer claim ko overwrite na kare. Follow-up: Is token external-provider fencing? Ref: jobs repo; H.
67. **Why not hold DB transaction across HTTP? (M)** EN: Network latency would retain locks/connections and increase contention. HI: Slow network ke dauran DB lock khula nahi rakhna. Follow-up: What persists before call? Ref: worker; M.
68. **What is at-least-once delivery? (M)** EN: Work may execute repeatedly until acknowledged; handlers must be duplicate-safe. HI: Same job ya callback repeat aa sakta hai. Follow-up: Which local guards exist? Ref: job/event uniqueness; H.
69. **Can you guarantee exactly-once external processing? (H)** EN: Not across independent systems without a cooperative provider protocol; local transactions cannot atomically commit remote effects. HI: DB aur provider ek transaction share nahi karte. Follow-up: What mitigates duplicates? Ref: reliability docs; H.
70. **What is exponential backoff? (E)** EN: Increase retry delay with attempt count to reduce pressure during outages. HI: Har failure par wait badhta hai. Follow-up: Why cap it? Ref: `worker.py`; E.
71. **Why add jitter? (M)** EN: Randomized delay prevents many clients retrying simultaneously. HI: Sab retry ek hi second par na thok dein. Follow-up: Which test checks it? Ref: provider tests; M.
72. **What is `Retry-After`? (E)** EN: Provider hint for minimum wait before a retry. HI: Provider batata hai kab dobara try karna. Follow-up: Which formats parsed? Ref: mock adapter; M.
73. **What is a dead-letter state? (M)** EN: Terminal holding state after bounded safe retries are exhausted. HI: Auto retry rok kar operator review ke liye park. Follow-up: Is it a separate broker queue? Ref: jobs schema; M.
74. **What is reconciliation? (M)** EN: Query external state to resolve an uncertain operation before deciding next action. HI: Provider se status pooch ke local state correct karna. Follow-up: When does this app reconcile? Ref: worker; M.
75. **Why is retrying a timeout dangerous? (M)** EN: The provider may have committed the first request while its response was lost. HI: Timeout rejection ka proof nahi. Follow-up: What stable key helps lookup? Ref: provider submission; H.
76. **What is eventual consistency? (M)** EN: Replicas/components may temporarily show different state but converge later. HI: Provider aur app state kuch waqt ke liye alag ho sakti hai. Follow-up: What mechanism converges? Ref: webhook/reconciliation; M.
77. **What is a state machine? (M)** EN: Explicit states and allowed transitions constrain lifecycle changes. HI: Har status se allowed next status define. Follow-up: How does webhook revision guard help? Ref: webhook repo; H.
78. **What is a transactional outbox? (H)** EN: Persist business update and event/job record in one DB transaction, then publish separately. HI: DB commit ke saath message intent save. Follow-up: Does InvoiceGuard have a named outbox table? Ref: invoice repo; H.
79. **What is the inbox pattern? (H)** EN: Persist incoming event with uniqueness before acknowledging, then process asynchronously. HI: Webhook ko pehle durable store, baad mein process. Follow-up: Which table implements it? Ref: webhook models; H.
80. **What is backpressure? (H)** EN: Limiting incoming work when downstream capacity is constrained. HI: Provider slow ho to queue ko unlimited badhne se rokna. Follow-up: What signal would you monitor? Ref: metrics; H.
81. **What is a circuit breaker? (M)** EN: Stop calls temporarily after repeated failures, then probe recovery. HI: Failing provider ko baar-baar hit na karo. Follow-up: Is one implemented? Ref: known limitations; M.
82. **What is CAP theorem? (H)** EN: During a network partition, a distributed system must trade consistency against availability; it is not a blanket design menu. HI: Partition ke time dono guarantee simultaneously nahi. Follow-up: Which system is current? Ref: PostgreSQL MVP; H.
83. **What changes for multiple workers? (M)** EN: DB row locking allows competing claims; shared quotas and measured connection capacity still matter. HI: Work parallel hoga, par provider/DB limit rahegi. Follow-up: What test covers competing claim? Ref: provider integration; M.
84. **Why is a job dedupe key useful? (M)** EN: It prevents equivalent logical work from being enqueued more than once. HI: Same invoice ke liye duplicate job row rokne ka guard. Follow-up: Which unique scope? Ref: model migration; M.
85. **What is a worker heartbeat? (E)** EN: Timestamped liveness signal used to estimate whether a worker is stale. HI: Worker recently alive tha ya nahi. Follow-up: Is it an alerting system? Ref: ops API; E.

## API integrations — 10

References: [provider contract](../app/providers/contracts.py), [HTTP adapter](../app/providers/mock_marmin.py), [integration research](../docs/MARMIN_INTEGRATION_RESEARCH.md).

86. **Why define an adapter? (M)** EN: Normalize provider-specific HTTP into a stable internal contract. HI: Har provider ka format core workflow mein leak na ho. Follow-up: What does the contract return? Ref: `contracts.py`; M.
87. **Why configure HTTP timeouts? (E)** EN: Bound how long a worker waits and when to classify uncertain work. HI: Hang hamesha ke liye wait na kare. Follow-up: What timeout types exist? Ref: adapter; M.
88. **How do connection pools help? (M)** EN: Reuse TCP/TLS connections and bound connection creation overhead. HI: Har request pe naya connection setup avoid. Follow-up: How is HTTPX client lifecycle handled? Ref: `main.py`; M.
89. **What does HTTP 429 mean? (E)** EN: Provider rate-limited the caller; obey `Retry-After` when valid. HI: Provider ne quota limit batayi. Follow-up: How avoid retry storm? Ref: retry policy; M.
90. **How handle a malformed 200 response? (M)** EN: Treat it as a protocol error; if side effect may have occurred, reconcile. HI: Success status par broken body acceptance ka proof nahi. Follow-up: Why not blind retry? Ref: tests; H.
91. **What is contract testing? (M)** EN: Verify consumer/provider expectations against an agreed schema or sandbox behavior. HI: Dono systems request/response assumptions match karte hain ya nahi. Follow-up: Has Marmin contract test run? Ref: capability matrix; M.
92. **Why separate mock-provider process? (M)** EN: It exercises HTTP boundaries and isolated provider state rather than calling an in-process fake. HI: Network behavior real-ish aur data store alag. Follow-up: What remains unrealistic? Ref: mock main; M.
93. **What if provider accepts but reply is lost? (H)** EN: Mark uncertain and query by stable external reference before any resubmission. HI: Status lookup pehle; accepted mila to POST repeat nahi. Follow-up: What if lookup is eventually consistent? Ref: reconciliation; H.
94. **How add a second provider? (M)** EN: Implement the protocol, map capabilities/errors, persist provider identity and add contract/failure tests. HI: Adapter naya, core state machine stable, par semantics explicitly map. Follow-up: Can every provider share idempotency behavior? Ref: `contracts.py`; H.
95. **How would you integrate Marmin's sandbox? (M)** EN: Confirm official docs/auth/payload/signature requirements, use synthetic credentials/data, implement a separate adapter and contract tests, then verify with sandbox. HI: Mock ko Marmin samajh kar assume nahi; official contract se test. Follow-up: What evidence is missing today? Ref: research doc; M.

## Authentication and security — 15

References: [auth](../app/core/auth.py), [webhook signatures](../app/core/webhook_signatures.py), [security docs](../docs/SECURITY.md).

96. **Authentication vs authorization? (E)** EN: Authentication establishes identity; authorization checks allowed actions. HI: Kaun ho vs kya kar sakte ho. Follow-up: Which dependency checks scope? Ref: auth; E.
97. **Why hash API keys? (M)** EN: A database leak should not expose reusable plaintext credentials. HI: DB dump se original key turant na mile. Follow-up: Where plaintext is shown? Ref: `issue_api_key`; M.
98. **Why constant-time comparison? (H)** EN: It reduces timing leakage about how many digest bytes match. HI: Comparison time secret ke matching prefix par depend na kare. Follow-up: Which function? Ref: auth; H.
99. **What is least privilege? (E)** EN: Grant each key only scopes needed for its job. HI: Read-only client ko admin rights mat do. Follow-up: Give a metrics example. Ref: scopes; E.
100. **How is tenant identity chosen? (M)** EN: From authenticated API-key metadata, not a caller-supplied tenant parameter. HI: Client apna tenant ID badal kar doosra data nahi maang sakta. Follow-up: Where filter occurs? Ref: repository; M.
101. **What does HMAC provide? (M)** EN: Message authenticity/integrity using a shared secret, not confidentiality. HI: Payload secret nahi hota; sender signature verify hoti hai. Follow-up: Does HMAC encrypt? Ref: webhook helper; M.
102. **Why sign raw bytes? (M)** EN: Verification must use the exact bytes the sender signed. HI: JSON reformat hone se signature mismatch ho sakti hai. Follow-up: When parse JSON? Ref: webhook route; M.
103. **What is replay protection? (M)** EN: Reject stale signed requests and deduplicate event identifiers. HI: Captured old callback dobara apply na ho. Follow-up: Which timestamp window? Ref: settings/tests; M.
104. **Why deduplicate webhook events? (M)** EN: Providers commonly retry delivery; unique event identity avoids applying it twice. HI: Same callback repeat ho sakta hai. Follow-up: What if same ID different payload? Ref: webhook repo; H.
105. **How protect against out-of-order callbacks? (H)** EN: Compare event revision/state guards and reject stale transitions. HI: Purana event newer state ko piche na le jaye. Follow-up: Are all providers revisioned? Ref: mock protocol; H.
106. **What is SQL injection? (E)** EN: Attacker-controlled SQL syntax altering a query; parameterized ORM statements reduce this risk. HI: User input query ka code na ban jaye. Follow-up: Does ORM eliminate all risk? Ref: repositories; M.
107. **What is CORS? (E)** EN: Browser policy controlling cross-origin script access; it is not API authentication. HI: Browser origin permission, key security ka substitute nahi. Follow-up: Why no current allowlist? Ref: frontend architecture; M.
108. **CSRF vs XSS? (M)** EN: CSRF abuses a browser's ambient credentials; XSS executes attacker-controlled script in a trusted origin. HI: CSRF cross-site action, XSS page mein malicious script. Follow-up: What auth model is used? Ref: frontend security; M.
109. **What is SSRF? (M)** EN: Server induced to request attacker-chosen/internal destinations. HI: Attacker app ke server se internal network call karwaye. Follow-up: Could arbitrary provider URL cause it? Ref: config; H.
110. **What remains before production security review? (M)** EN: Central secret rotation, shared rate limiting, CSP policy, RLS review, vulnerability scans and independent penetration testing. HI: Local tests security certificate ya audit nahi. Follow-up: Which item has a current test? Ref: limitations; M.

## React and TypeScript — 10

References: [entry/router](../web/src/main.tsx), [API client](../web/src/api.ts), [session](../web/src/session.tsx), [workspace](../web/src/pages/WorkspacePages.tsx).

111. **What is a React component? (E)** EN: A reusable function that returns UI based on props/state. HI: Input ke hisaab se screen ka reusable hissa. Follow-up: Name a Workspace component. Ref: WorkspacePages; E.
112. **Props vs state? (E)** EN: Props are passed in; state is component-managed data that can trigger rerender. HI: Props bahar se, state component ke andar badalta. Follow-up: Where is theme/key state? Ref: session; E.
113. **What is a hook? (E)** EN: A function such as `useState` or `useQuery` that connects component to React behavior. HI: Component mein state/effect/server data capability. Follow-up: Which server-state hook is used? Ref: workspace; E.
114. **Why TanStack Query? (M)** EN: It coordinates server-state caching, loading/error states and refetching/polling. HI: API data lifecycle ka reusable manager. Follow-up: When invalidate a query? Ref: mutation code; M.
115. **What is TypeScript's benefit? (E)** EN: Static types expose contract mismatches during development. HI: API response shape mistakes build time par pakad sakte hain. Follow-up: Is it runtime validation? Ref: `types.ts`; E.
116. **What does a typed API client do? (M)** EN: Centralizes request/response types, auth headers and error mapping. HI: Har component raw fetch logic duplicate nahi karta. Follow-up: How avoid logging key? Ref: api client; M.
117. **Why keep key in memory? (M)** EN: It avoids persistent browser storage exposure in this demo, at the cost of re-entry after reload. HI: Reload pe key mit jaati, local storage mein nahi padti. Follow-up: Is memory XSS-proof? Ref: session; H.
118. **How does the UI show async jobs? (M)** EN: It reads durable status resources and refreshes them; the API remains authoritative. HI: Queued response ke baad polling/latest query state dikhati hai. Follow-up: Is it server push? Ref: frontend architecture; M.
119. **What is a controlled form? (E)** EN: Input values are driven by React state and validated before submission. HI: Form value React state se control. Follow-up: Why validate money client and server? Ref: WorkspacePages/schema; M.
120. **What does responsive design mean? (E)** EN: Layout adapts to viewport/content constraints rather than fixed desktop dimensions. HI: Mobile/tablet par content usable reflow kare. Follow-up: What was measured? Ref: responsive audit; E.

## Testing and debugging — 10

References: [test report](../docs/TEST_REPORT.md), [backend tests](../tests/), [frontend tests](../web/src/).

121. **Unit vs integration test? (E)** EN: Unit isolates a small unit; integration verifies multiple real boundaries together. HI: Ek function vs DB/API/worker components saath. Follow-up: Which test hits PostgreSQL? Ref: provider integration; E.
122. **What does a pytest fixture do? (E)** EN: Provides repeatable setup/teardown dependencies for tests. HI: Test se pehle known state set, test ke baad cleanup/dispose. Follow-up: Which DB does this fixture truncate? Ref: `conftest.py`; M.
123. **Why a real PostgreSQL test DB? (M)** EN: It exercises PostgreSQL constraints, locking and SQL behavior unlike SQLite substitutes. HI: Race/unique semantics actual DB par verify. Follow-up: How is target protected? Ref: env preflight; H.
124. **What is a test double? (E)** EN: A controlled fake/mock replacing a dependency for a test. HI: Provider response ko predictable banane wala substitute. Follow-up: Where is independent HTTP mock instead? Ref: tests; E.
125. **What does 80% coverage tell you? (M)** EN: 80% of measured statements executed; it says nothing alone about assertion quality or requirements. HI: Line run hui, correctness prove nahi. Follow-up: Which modules are low? Ref: coverage; M.
126. **What is a regression test? (E)** EN: A test preserving behavior after a bug fix or change. HI: Purani bug wapas aaye to pakadne ke liye. Follow-up: Give race regression example. Ref: idempotency tests; E.
127. **How should you debug intermittent concurrency failure? (H)** EN: Capture invariant and schedule, make a deterministic barrier/reproduction, inspect DB state and transaction boundaries. HI: Random retry nahi; race ko sync points se repeatable banao. Follow-up: Which lab tested unsafe SELECT-then-INSERT? Ref: tests/docs; H.
128. **What does p95 mean? (M)** EN: 95% observed samples were no slower than p95; sample size and workload matter. HI: 100 request sample ka 95th cutoff, guarantee nahi. Follow-up: Why p99 noisy with small n? Ref: performance report; M.
129. **Throughput vs latency? (E)** EN: Throughput is completed work per time; latency is duration per operation. HI: Requests/sec vs ek request ka wait. Follow-up: Can higher concurrency worsen latency? Ref: benchmark; M.
130. **How test a timeout-after-accept scenario? (M)** EN: Mock accepts/stores then times out; assert reconciliation finds it and no second POST occurs. HI: Pehli call ka side effect ho, reply gum; retry count assert karo. Follow-up: Which test? Ref: provider tests; M.

## Docker and DevOps — 10

References: [Dockerfile](../Dockerfile), [Compose](../docker-compose.yml), [CI](../.github/workflows/ci.yml), [deployment report](../docs/DEPLOYMENT_TEST_REPORT.md).

131. **Image vs container? (E)** EN: Image is an immutable packaged template; container is a running instance. HI: Recipe vs us recipe se chalta process. Follow-up: Has this image built? Ref: report; E.
132. **Why multi-stage build? (M)** EN: Keep frontend/build tools out of the final runtime image. HI: Build ka saman final runtime mein nahi bhejna. Follow-up: Which stages exist? Ref: Dockerfile; E.
133. **Why non-root runtime? (M)** EN: Limit impact if the app process is compromised. HI: Process ko unnecessary admin rights nahi. Follow-up: How does entrypoint handle mounted volume ownership? Ref: scripts; H.
134. **What is Docker Compose service DNS? (E)** EN: Containers on a Compose network can resolve each other by service name. HI: API `db` naam use kare, apna localhost nahi. Follow-up: Why is DB port loopback-bound on host? Ref: Compose; E.
135. **Why use volumes? (E)** EN: Persist DB/provider files outside disposable container layers. HI: Container delete/recreate ho, data volume mein rahe. Follow-up: Which volume holds DB? Ref: compose; E.
136. **What is a health check? (E)** EN: A command reports process/service health to an orchestrator. HI: Service truly responds kar raha hai ya nahi check. Follow-up: How differ readiness? Ref: Dockerfile/app; M.
137. **What is CI? (E)** EN: Automated checks run on code changes to catch regressions before merge/release. HI: Push/PR par repeatable tests. Follow-up: Has this workflow run on GitHub? Ref: report; E.
138. **Why least workflow permissions? (M)** EN: Reduce what CI token can change if a job is compromised. HI: Pipeline ko jitni permission chahiye utni hi. Follow-up: What permission is configured? Ref: ci.yml; M.
139. **Why advisory lock migrations? (H)** EN: Serialize concurrent schema migration attempts across app services. HI: API/worker dono deploy par ek hi time schema na badlein. Follow-up: Which lock type? Ref: migration script; H.
140. **What blocks deployment today? (E)** EN: Docker is unavailable and cloud provisioning has not been approved. The public GitHub repo is configured, but its first Actions run failed two outage tests due to a fixed-port assumption; corrected tests pass locally and await rerun. No public service URL exists. HI: Repo public hai; first CI mein port assumption mila, fix local pass hua, remote rerun pending. Follow-up: What must be verified next? Ref: deployment report; E.

## Product engineering — 10

References: [product requirements](../docs/PRODUCT_REQUIREMENTS.md), [interaction audit](../docs/INTERACTION_AUDIT.md), [capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md).

141. **What is product engineering? (E)** EN: Balancing user outcomes, technical integrity, delivery and learning from evidence. HI: Feature sirf code nahi, user problem aur tradeoff bhi. Follow-up: Show one product choice. Ref: React workspace; E.
142. **Who is the primary user? (E)** EN: ERP integration developers; finance operations and reliability engineers are adjacent personas. HI: Integration dev ke saath ops teams ko status/recovery chahiye. Follow-up: What evidence validates these personas? Ref: business domain; M.
143. **Why show `queued`? (M)** EN: It sets truthful expectations about durable acceptance versus eventual provider completion. HI: User ko pata rahe request save hui par processing baaki. Follow-up: How can UI refresh? Ref: API status; M.
144. **How avoid misleading UX during failure? (M)** EN: Show uncertainty/retry/manual-review distinctly and provide correlation/status context. HI: “Failed” bolkar accepted possibility chhupana dangerous. Follow-up: Which state indicates ambiguity? Ref: worker; M.
145. **Why keep workspace gated? (M)** EN: Avoid exposing shared privileged credentials; require a user-supplied scoped key. HI: Public visitors ko admin key dena unsafe. Follow-up: What onboarding is missing? Ref: session; M.
146. **How prioritize a feature? (M)** EN: Compare user impact, risk reduction, effort, dependencies and evidence. HI: Sabse visible nahi, sabse valuable/risky piece pehle. Follow-up: Why idempotency early? Ref: API design; M.
147. **How make a technical claim credible? (E)** EN: Tie it to a reproducible test/measurement and state the boundary. HI: Number ke saath workload, machine, scope batao. Follow-up: Defend the 100-request result. Ref: performance report; E.
148. **What is a product tradeoff in this project? (M)** EN: PostgreSQL queue reduces infrastructure complexity but couples queue load to the relational DB. HI: Simple operations ke badle shared DB load. Follow-up: What evidence would justify a broker? Ref: decision guide; M.
149. **How discuss AI-assisted coding honestly? (M)** EN: Disclose assistance, then demonstrate decisions, verification, debugging and independent modification. HI: Authorship ka jhootha claim nahi; actual understanding dikhao. Follow-up: What bug did you personally find? Ref: debugging journal; M.
150. **What would you improve next? (M)** EN: First build and run containers/CI, then validate a real provider contract and operational controls before production claims. HI: Pehle config ko execute/verify, phir provider and operations gap. Follow-up: What is a safe first step? Ref: capability matrix; M.
