# Incident Management System (IMS)

A production-grade SRE-focused incident management pipeline built with FastAPI, React, and Docker.

## Architecture Diagram

```
Client -> FastAPI Ingestion -> Bounded Async Queue (10k)
                        |             |
                        |             +--> Metrics / Backpressure
                        |
                        v
                   Debouncer (10s window)
                        |
                        v
                 Async Worker Fleet (3 workers)
                        |
                        v
          Storage Layers: raw_store, workitem_store, cache, aggregation
                        |
                        v
         Workflow Engine (State + Strategy patterns)
                        |
                        v
                  UI Dashboard / RCA suggestions
```

## What Was Upgraded

- **Queue + Backpressure**: Bounded `asyncio.Queue` with full-queue rejection, warning logs, and metrics exposure.
- **True Async Workers**: Multiple background consumers with failure isolation.
- **Debouncing**: Component-level 10-second active mapping + TTL cleanup.
- **Storage Separation**: explicit modules for raw signals, work items, cache, and aggregation.
- **Workflow Engine**: strict State Pattern and Strategy Pattern alerting.
- **Observability**: `/health` and `/metrics`, structured logging, queue size, and incident rate.
- **Resilience**: retryable DB writes, idempotent signal ingestion, graceful worker error handling.
- **Advanced Feature**: RCA suggestion engine for common failure patterns.

## Backpressure Handling

The ingestion layer is protected by a bounded queue with capacity `10000`:

- Incoming signals are accepted only when queue space exists.
- If the queue is full, the API returns `429 Too Many Requests`.
- The system logs backpressure warnings and queue metrics every 5 seconds.

This keeps the SRE pipeline stable under overload and surfaces load pressure quickly.

## Debouncing Design

Signals are grouped by `component_id` within a 10-second window:

- If a component already has an active incident, new signals are attached to the same work item.
- If no active work item exists, a new incident is created.
- A cleanup task removes stale debounce entries after 10 seconds to prevent memory leaks.

This means 100 rapid signals for a single component typically produce one work item, not 100.

## Queue-Based Architecture

- Ingestion receives signals immediately and enqueues them.
- Worker tasks consume the queue asynchronously.
- Queue buffering decouples ingestion from storage latency and backend processing.
- This design enables horizontal scaling by adding more worker instances or a distributed queue.

## Design Patterns Used

### State Pattern
Work item transitions are executed through state handler classes:
- `OpenState`
- `InvestigatingState`
- `ResolvedState`
- `ClosedState`

Transitions are managed by class methods, preventing ad-hoc if/else state logic.

### Strategy Pattern
Alert behavior is driven by severity strategy classes:
- `P0AlertStrategy`
- `P1AlertStrategy`
- `P2AlertStrategy`

Each strategy uses severity-specific handling, making alert extensions easy.

## Scaling Strategy

This project is designed to be production-ready with obvious scaling paths:

- Add worker instances horizontally for higher throughput.
- Replace the in-memory queue with Redis/RabbitMQ for distributed processing.
- Replace in-memory cache and raw store with Redis/MongoDB.
- Use PostgreSQL for transactional incident storage and sharding by component.

## How to Run

```bash
docker-compose up --build
```

Then visit:

- Backend API: `http://localhost:8000`
- Frontend: `http://localhost:3000`

## Testing and Load Simulation

### Random signal generation

```bash
python scripts/signal_generator.py random 50
```

### Failure burst simulation

```bash
python scripts/signal_generator.py burst db_outage
```

Available scenarios:
- `db_outage`
- `cache_failure`
- `api_degradation`

## API Endpoints

- `POST /signals` - ingest a new signal
- `GET /work-items` - list incidents
- `GET /work-items/{id}` - incident detail
- `PUT /work-items/{id}` - update state and RCA
- `POST /suggest-rca` - rule-based RCA recommendation
- `GET /health` - service health and queue metrics
- `GET /aggregation` - component signal counts
- `GET /metrics` - queue and incident throughput metrics
