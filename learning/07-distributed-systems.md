# 07 — Distributed systems and background work

## Lesson 1: distributed system ante enti?

Oka process lo anni code run ayite single-machine application. Client, API, PostgreSQL, worker, provider alag-alag process/service ayite network madhya lo untundi. Oka service fail ayina migataavi continue avvachu; adi partial failure. Network disconnect valla remote side effect jariginda leda ani local app ki teliyakapoachu.

**Hinglish analogy:** food delivery lo app, restaurant, rider alag-alag. Restaurant accept chesina reply network lo miss ayite customer side ki doubt. Invoice provider timeout kuda alage. Fault tolerance ante failure tarvata defined safe behavior; availability ante ippude request serve cheyyagalama; reliability ante time tho correct result ivvadama; resilience ante failure ni detect chesi recover cheyyagalama.

InvoiceGuard modular monolith ga undi; API and repository code one application lo modules, worker separate process, PostgreSQL separate service, mock provider separate process. Microservices automatic ga better kaavu: independent deploy/scale benefit untundi, kaani network, operations, data consistency kashtalu kuda perugutayi.

## Lesson 2: queue ante enti?

Client invoice pampiste, API database lo invoice tho paatu “idi provider ki pampali” ane job ni save chestundi. Worker ane separate process aa job ni teesukoni provider ni call chestundi. API provider slow ga unna kuda request accept chesi response ivvagaladu. Job PostgreSQL lo undi kabatti worker restart aina pani miss avvadu.

Idi mailroom laga: API parcel ni register chesi shelf meeda pettestundi; worker shelf nundi okati teesukoni delivery chestundi. Shelf PostgreSQL. Memory list matrame ayite process crash tho parcel poorthiga pothundi.

## Lesson 3: oka row ni iddaru workers teesukokunda?

`FOR UPDATE SKIP LOCKED` ante database oka job row ni lock chestundi. Rendava worker aa locked row kosam wait cheyyakunda vere row chustundi. Lock claim transaction varake; HTTP call jarige time lo transaction open undadu. Anduke provider slow ayina database lock pattukoni undadu.

## Lesson 4: lease mariyu fencing token

Worker job claim chesinappudu kontha samayam varaku lease untundi. Worker crash ayite aa lease expire ayyaka vere worker recover chestundi. Kaani paatha worker late ga malli vachhi result raayadaniki prayatninchavachu. Prathi claim ki fencing token perugutundi; database lo latest token tho match kakapothe stale worker result reject avutundi.

## Lesson 5: exactly-once enduku guarantee kaadu?

Provider invoice accept chesi response network lo poyindi anukondi. Mana worker ki timeout kanipistundi, provider side effect jarigindo teliyadu. PostgreSQL mariyu provider rendu veru systems; okka transaction lo rendu commit cheyyalem. Stable reference tho status lookup chesi reconcile cheyyali. Provider reliable lookup/idempotency support ivvakapothe exact once guarantee impossible.

## Lesson 6: safe retry vs reconcile

Provider request accept cheyyaledani nammakanga teliste safe retry. Timeout, broken response, ambiguous server error ante mundu status lookup. Mock lo timeout-before-accept scenario lookup lo not-found istundi; aa mock contract strongly consistent kabatti retry safe. Ee mock guarantee ni real provider ki automatic ga apply cheyyakudadhu.

Backoff retries madhya gap penchutundi; jitter workers andaru okesari retry cheyyakunda random variation istundi. `Retry-After` unte aa samayam kanna mundu retry cheyyakudadhu. Worker sleep cheyyakunda next run time database lo save chestundi.

## Lab

Follow [worker architecture local lab](../docs/WORKER_ARCHITECTURE.md#local-lab), then use `after_accept_timeout` and inspect audit events and mock stats. Observe one provider invoice but multiple HTTP calls: POST plus lookup. Then try `before_accept_timeout`; lookup returns definitive mock not-found, so a later POST safely creates one invoice. `docs/TEST_REPORT.md` records automated verification. Do not infer production throughput or live Marmin behavior from this local demonstration.

## Checkpoint

Answer the Phase 5 checkpoint question in chat one at a time. Your response will determine which parts need another explanation before the next phase.
