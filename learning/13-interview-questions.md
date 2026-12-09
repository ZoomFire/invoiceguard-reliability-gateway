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
