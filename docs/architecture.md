# Architecture and scope

Today a React single route calls a FastAPI application factory. The UI uses two probes. Fourteen additional GETs form the [versioned inventory API](api.md). The process creates a lazy async SQLAlchemy engine during lifespan when a database URL is available and disposes it at shutdown. There is no import-time connection. The browser has no provider or database access.

| GET | HTTP | JSON | Meaning |
|---|---:|---|---|
| /health | 200 | `{"status":"live"}` | Process serves requests without a DB lookup |
| /ready | 200 | `{"status":"ready"}` | One actual SELECT 1 succeeded |
| /ready | 503 | `{"status":"unavailable"}` | No URL, failed connection, timeout or failed probe |

Pool size 2 per process, no overflow, 1 second checkout, 2 second connection timeout, 1500 ms transaction-local statement timeout and 4 second async probe deadline. The browser applies 6 seconds to both calls, validates HTTP and JSON, aborts superseded work and exposes pending, unavailable, malformed, timed out and unreachable states. Retry is keyboard accessible. Operational log events contain no raw exception strings. CORS controls browser access only. It cannot authorize requests.

The local Compose service uses PostgreSQL 18 on loopback, a persistent named volume and a development bootstrap role. ceii_test owns a separate test database. The migration environment is deliberately restricted to its exact role, database, loopback host, explicit port and generated password format, without query overrides. The [domain schema](database-schema.md) holds local, versioned research candidates. [Ingestion](data-engineering.md) and [SQL reports](sql-analytics.md) run offline. The development bootstrap role is unsuitable for deployment.

## Offline estimation

The [estimation package](../apps/api/src/ceii/estimation) runs under the locked data group. Its domain, sensitivity and reconciliation modules require only the standard library. Frozen inputs exclude published mass. The service joins a pinned source candidate to a verified database snapshot, projects activity and factors, then compares the outputs to separate references. The CLI offers read-only selection and explicit complete-batch persistence. SQL independently groups stored cell facts. Scientific review and publication remain separate decisions. No API request starts calculations or loads files.

## Proposed data flow

Offline acquisition → immutable raw snapshots → validation and normalization → deterministic Python computation → scientific checks → PostgreSQL publication → read-only FastAPI → React with ArcGIS → reports. Keep raw, staging, processed and published generations separate. Proposed keys include vintage, source, year, county text GEOID, basin, district, road and size fraction. County activity, road and region shares and reference totals have different grains. Reconcile at their own grain before joining. Native analytical SQL should check uniqueness, coverage and conservation independently.

| Stage | Deliverable and entry condition |
|---|---|
| 1 | Foundation and feasibility accepted |
| 2 | Local ingestion and analytical SQL accepted |
| 3 | Estimation and scientific QA accepted with documented rounding and exception policy |
| 4 | Read-only inventory analytics implemented for local review, public exposure disabled |
| 5 | ArcGIS and reporting UI for verified geography |
| 6 | AWS Lightsail and Docker Compose, legacy hosting configuration retirement, validation, recovery rehearsal and separately approved release |

V1 target is January 4, 2027, subject to review. Scope is one county, 2023 and two nested fractions. Planned views are Overview, Area Source Inventory, Methodology, Data Quality, and Reports & Sources. Defer React Router, Recharts, ArcGIS, optional compatible CLU reuse after rights and interface review, and all mobile-source or community pages. A county display needs no PostGIS, orchestration or extra services. No public write, ingestion or administration endpoints are planned here.

## Request boundaries

The regular factory never selects a dataset. A dedicated loopback launcher obtains two explicit pins, runs the existing archive and persisted batch checks in a separate offline process, then hands only the pins and an in-memory snapshot digest to the factory. Preview requires development mode and the generated test target. Only the verification subprocess needs the data group. The HTTP process imports packaged SQL, Pydantic models and the async database stack. The React bundle receives no database settings.

Every selected request starts a repeatable-read, read-only transaction, checks the scoped digest and identity, then executes at most one analytical query. The API pool and disposal lifecycle are shared with the probes. See [SQL catalog](sql-analytics.md) and [security boundaries](api.md#operating-boundaries). The digest detects changes since verification. It conveys no rights or scientific approval. The mobile artifact has an independent storage boundary. No DDL change was required.
