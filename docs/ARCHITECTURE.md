# Architecture and execution model

![System layers](graphics/architecture.svg)

The Python standard-library implementation is the primary reference, with optional exact C++ execution for a narrowly defined measurement-summary protocol. The application is deliberately not distributed. The GUI is a static local HTML/CSS/JavaScript client backed by a synchronous loopback HTTP adapter. There is one asynchronous job worker and two separate SQLite stores.

| Boundary | Ownership and invariant |
|---|---|
| Registry | Named operations and typed integer parameters; normalization before fingerprinting |
| Service | Fixed local subprocess commands, no shell; bounded output and time; native results checked against exact reference |
| Jobs | At most 8 active requests including running; 16 transient snapshots; duplicate active request rejected |
| Records | Append-only completed results; 128 records and 64 MiB logical metadata/data budget |
| Library | Imported evidence only; 32 entries and 64 MiB logical payload budget; 12 MiB GUI upload cap |
| HTTP | Loopback binding, fixed routes, strict Host/Origin checks and write token |
| Native executable | Trusted owner-selected local path, not a request argument |

## Request lifecycle

```mermaid
sequenceDiagram
    participant U as Local browser
    participant H as HTTP and registry
    participant Q as Job manager
    participant W as Trusted worker
    participant R as Experiment store
    U->>H: Operation and parameters
    H->>Q: Submit normalized request
    Q-->>U: Job identifier via HTTP
    Q->>W: Execute bounded fixed operation
    W-->>Q: Result or terminal error
    alt Completed and not cancelled
        Q->>R: Transactional record publication
        R-->>Q: Commit
    end
    U->>H: Poll job snapshot
    H-->>U: Current or terminal status
```

The CLI service adapter can execute without the job queue or durable store. In the studio, result publication and cancellation are serialized. Failed and cancelled jobs are not durably saved as completed experiments.

```mermaid
stateDiagram-v2
    [*] --> Queued
    Queued --> Running
    Queued --> Cancelled
    Running --> Completed: valid result and successful publication
    Running --> Failed: execution or publication failure
    Running --> Cancelled: cancellation before publication
    Completed --> [*]
    Failed --> [*]
    Cancelled --> [*]
```

A completed job can be evicted from transient memory; its durable completed record stays. After restart the transient queue is not restored. Completed records and imported evidence remain available.

## Execution contracts

Python receives normalized requests using the fixed module entry point. The service validates the result header, JSON object shape and output bounds. C++ execution is explicit and limited in the studio to the four registry measurement fixtures; output must match exact Python rational strings. No implicit fallback masks native failures.

The reference research path includes floating-point ranking scores and diagnostics. Exact rational functions use bounded decimal-grid measurements. Native exact arithmetic and floating-point information-theory calculations are not interchangeable.

## Trust boundaries and recovery

![Evidence separation](graphics/evidence.svg)

The local owner, installed source and chosen executable are trusted. Browser requests and imported evidence are validated; hashes are unsigned. SQLite transactions and immutable triggers protect normal application operation, not a malicious owner who edits the database or source. File permissions and OS process isolation remain the owner's responsibility.

The connection watchdog imposes a 30-second total socket I/O deadline in addition to five-second inactivity handling. It does not preempt synchronous computation; a write may commit after client disconnection. Worker output limits are monitored, not hard OS quotas. No public-service availability or multi-user isolation claim is made.

See [G1](CAMPAIGN_G1.md), [G3](CAMPAIGN_G3.md) and [installation recovery](INSTALL.md).
