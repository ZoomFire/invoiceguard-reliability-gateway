# Internet, networking and HTTP

## Analogy
Courier delivery: the sender writes a destination, the delivery network routes the parcel, and the receiver returns a receipt. On the web, the client sends a request to a server; the server returns a response.

## Definitions
- **Internet:** interconnected networks that route data packets between devices.
- **IP address:** a network address used to route packets to a device or interface.
- **DNS:** a naming service that resolves a human-readable host name to network address records.
- **Port:** a numbered endpoint that lets a host direct traffic to a particular application service.
- **Client-server:** a pattern where a client asks for work or data and a server handles the request.
- **HTTP:** a request/response protocol. A request can contain a method, path, headers and body; a response contains a status, headers and optional body.
- **HTTPS:** HTTP protected by TLS, which encrypts the connection and authenticates the server certificate.
- **JSON:** a text format commonly used to encode structured request and response data. HTTP itself is not limited to JSON.
- **Backend:** server-side application code that validates input, enforces rules, accesses persistence or other services, and returns results.

## Request flow

```text
Browser/client -- DNS lookup --> IP address
Browser/client -- TCP + TLS connection to host:port --> Web server
Browser/client -- HTTP request (method/path/headers/body) --> Backend route
Backend -- validation and business rules --> Database/provider
Backend -- HTTP response (status/headers/JSON) --> Browser/client
```

Example request body: `{"invoice_number":"INV-1","amount":125.50}`. The server should validate it before storing or forwarding it.

## Project usage
A React dashboard or ERP client will send HTTP requests to a FastAPI backend. The backend will validate the invoice, persist it and a processing job, and return a response. A worker later contacts the provider. A client-side timeout only means the client did not receive a timely response; it does not prove that the provider rejected the invoice. InvoiceGuard must retain and reconcile uncertain outcomes instead of blindly retrying.

## Tradeoffs and security
JSON is readable and widely supported but can be larger than binary formats. HTTPS protects data in transit, but does not replace authorization, input validation, or secure storage. Localhost is a loopback name/address for the same machine; `localhost:8000` means local machine, port 8000.

## Common mistakes
- Treating a timeout as proof that a remote operation failed.
- Confusing a hostname with an IP address or a port with a machine.
- Assuming HTTP always carries JSON.
- Assuming HTTPS means the application itself is secure.

## Interview questions and short answers
1. **What does DNS do?** It resolves domain names to network records clients can use to connect.
2. **What is a port?** A numbered endpoint used by a host to route network traffic to an application service.
3. **What is the difference between HTTP and HTTPS?** HTTPS protects HTTP traffic with TLS and authenticates the server certificate.
4. **What is a request body?** Optional data sent with a request, often JSON for an API.
5. **Why is a timeout ambiguous in an invoice flow?** The remote service may have accepted the invoice even though the response was lost.

## Revision summary
Client sends a request; server processes and responds. DNS finds network addresses, ports select services, HTTP structures messages, HTTPS adds TLS protection, and JSON is a common payload format.
