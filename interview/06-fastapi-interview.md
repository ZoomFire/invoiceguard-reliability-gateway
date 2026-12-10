# FastAPI, REST and HTTP interview

## InvoiceGuard request path

`create_app` composes middleware, the versioned router, repository/provider dependencies, lifespan cleanup, and standardized error handlers ([app/main.py](../app/main.py#L38)). `create_invoice` declares typed body/header/dependencies and a response model ([api/v1.py](../app/api/v1.py#L201)). FastAPI validates before entering route logic and documents the API via OpenAPI.

## Interview answer: why return 201 then expose `queued`?

**English:** “The API's resource is the locally accepted invoice. HTTP 201 means that invoice was durably created; `processing_status=queued` makes clear that provider processing is asynchronous and not complete. The worker result is read later through status resources. This avoids holding a client request open for an external provider call.”

**Hinglish:** 201 ka matlab local invoice ban gaya, provider accepted ye guarantee nahi. `queued` status dono stages ko clearly alag rakhta hai.

## Practice

Explain when this API returns 401, 403, 409, 422, 429, 503, and 504. Then trace one malformed invoice from request validation to the standardized error envelope in `app/main.py`.
