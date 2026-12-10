# DSA fundamentals for Product Engineer interviews

This lesson covers the data structures named in the interview plan. It connects them to InvoiceGuard where a real connection exists and labels generic coding problems as practice. InvoiceGuard is a backend integration project, not a DSA showcase.

## 1. Big-O: describe growth, not a timing promise

Big-O describes how work or memory grows as input size `n` grows. It abstracts away constants and machine details. It does not predict milliseconds, database latency, or production capacity.

| Complexity | Typical example | What it means as input grows |
|---|---|---|
| `O(1)` | Hash-set membership on average | Work is roughly independent of collection size on average. |
| `O(log n)` | Binary search in a sorted array | Each step discards a fixed fraction of remaining candidates. |
| `O(n)` | One pass through invoice items | Work grows proportionally with item count. |
| `O(n log n)` | Comparison sort / sort object keys | Work grows faster than a scan but slower than a nested full scan. |
| `O(n²)` | Compare every pair in a nested loop | Doubling input can make work roughly four times larger. |

For every answer, state the input size and whether you mean time or extra space. A loop over a few invoice lines may be perfectly fine even if another data structure has better asymptotic complexity. For database work, query plans, indexes, network calls, locks, and I/O can dominate Python-level Big-O.

## 2. Arrays/lists and strings

Python `list` is a dynamic array. Indexing by position is `O(1)`, scanning is `O(n)`, and inserting/removing near the front is `O(n)` because later elements shift. Invoice request line items are represented as ordered lists; their order matters and is retained in the canonical fingerprint.

Strings are immutable sequences of characters. A new concatenated string generally requires copying characters, so repeated `result += piece` in a loop can be quadratic. Accumulating pieces in a list and joining once is typically linear in total output length.

**InvoiceGuard connection:** `canonical_invoice_request` walks each line item once and constructs canonical values. The JSON encoder then serializes them. Complexity should be described in terms of request size and line-item count, not as an API latency guarantee.

## 3. Hash maps and hash sets

A dictionary maps keys to values; a set stores distinct keys. Lookup/insert/delete are usually `O(1)` average, but worst-case behavior can degrade and memory use grows with stored entries. Hashing is a data-structure lookup mechanism; it is not the same as cryptographic hashing.

**InvoiceGuard connections:**

- `VALID_SCOPES` is a `frozenset`; membership checks avoid scanning a list of supported scope strings.
- API-key issuance uses `set(scopes)` to remove duplicate scopes before sorting them for storage.
- Canonical JSON sorts mapping keys, which costs `O(k log k)` for `k` keys at each encoded object. It preserves the line-item list order because the order is meaningful input.
- SHA-256 then digests the serialized bytes. Its input is still processed byte by byte; it does not make serialization or database work constant time.

Do not confuse an in-memory set/dictionary with the database's unique constraint. The PostgreSQL unique index is the cross-process authority for idempotency; a Python set in one API process cannot coordinate other processes or survive a restart.

## 4. Sorting and searching

Sorting typically costs `O(n log n)` time and additional memory depends on the algorithm and language implementation. Binary search costs `O(log n)` time but requires sorted input and efficient indexed access. A linear search works on unsorted input and costs `O(n)`.

**InvoiceGuard connection:** deterministic JSON canonicalization sorts object keys so equivalent dictionaries serialize consistently. The invoice item array is deliberately not sorted: sorting it would change semantic item positions and could make distinct requests appear equivalent. PostgreSQL job selection is a separate concern: indexes and `ORDER BY` let the database choose eligible due work; it is not Python's binary search over an in-memory array.

## 5. Stacks and queues

A stack is last-in, first-out (LIFO); it is useful for nested structure traversal, undo operations, and matching delimiters. A queue is commonly first-in, first-out (FIFO); a deque supports efficient operations at both ends. Neither is automatically durable or shared across processes.

**InvoiceGuard distinction:** the background work queue is stored in PostgreSQL. `FOR UPDATE SKIP LOCKED`, due-time ordering, leases, and database constraints provide durable multi-process claiming. It is not a `collections.deque`, and the selection policy is not necessarily strict FIFO: due time, job type, priority, and row availability matter. A local Python queue would lose work on process exit unless paired with durable storage.

## 6. Cost reasoning examples

| Operation | Time | Extra space | Caveat |
|---|---:|---:|---|
| Scan `n` line items to build a canonical representation | `O(n)` plus field serialization | `O(n)` output representation | Request-size limit and DB/API work also matter. |
| Sort `k` JSON object keys | `O(k log k)` | implementation dependent | Nested objects may repeat this work. |
| Compare each of `n` values with every later value | `O(n²)` | usually `O(1)` | Can be replaced with a set/map when equality/hash semantics permit. |
| Look up a value in a Python set | `O(1)` average | set storage is `O(n)` | Hashing and worst-case collisions exist; this is not a distributed invariant. |
| Query eligible jobs in PostgreSQL | Not described by Python Big-O alone | DB index/storage costs | Inspect SQL, indexes, query plan and real workload; do not infer latency from the source loop. |

## Practice — attempt before looking up solutions

1. Given `n` invoice reference strings, return the first repeated value. Describe a simple nested-loop solution and a set-based solution, including time and extra-space costs. State what to do if the definition of “same reference” is case-insensitive.
2. Given `n` currency codes, return their frequency map. Which data structure fits and what is the expected time complexity?
3. Write binary search over a sorted list, then explain why it cannot be applied directly to an unsorted list of invoices without first sorting and defining the sort key.
4. Validate properly nested `()[]{}` delimiters with a stack. Explain why a queue has the wrong removal order.
5. A reviewer suggests replacing InvoiceGuard's database uniqueness check with a Python set for speed. Explain the correctness failure across multiple API processes and restarts.

For each implementation, include empty input, one element, duplicates, and boundary cases. Explain complexity aloud; correctness and clear assumptions come before micro-optimization. No answer key is provided until you attempt the exercises.
