# Architecture and scope

The [React explorer](explorer.md) has five routes and two ways to serve the results.

## Public demo

The [Lightsail deployment](public-demo.md#current-deployment) serves static files over HTTPS. The browser reads a reviewed snapshot. On Overview it also reads the restricted browser configuration, requests the Esri basemap and elevation, then loads the separate historical wind field when the 3D scene is ready. The other four routes skip map initialization. Public requests never reach FastAPI or PostgreSQL.

If ArcGIS fails, the local locator and rankings remain available. If the wind file fails, the terrain and station readings remain usable.

## Private research

The private explorer waits for explicit map activation. Its FastAPI factory serves two probes, fourteen [inventory and export GETs](api.md) and two independent monitoring GETs. The process creates a lazy async SQLAlchemy engine during lifespan when a database URL is available and disposes it at shutdown. There is no import-time connection. The browser never receives database settings.

| GET | HTTP | JSON | Meaning |
|---|---:|---|---|
| /health | 200 | `{"status":"live"}` | Process serves requests without a DB lookup |
| /ready | 200 | `{"status":"ready"}` | One actual SELECT 1 succeeded |
| /ready | 503 | `{"status":"unavailable"}` | No URL, failed connection, timeout or failed probe |

Pool size 2 per process, no overflow, 1 second checkout, 2 second connection timeout, 1500 ms transaction-local statement timeout and 4 second async probe deadline. The browser applies 6 seconds to both calls, validates HTTP and JSON, aborts superseded work and exposes pending, unavailable, malformed, timed out and unreachable states. Retry is keyboard accessible. Operational log events contain no raw exception strings. CORS controls browser access only. It cannot authorize requests.

The local Compose service uses PostgreSQL 18 on loopback, a persistent named volume and a development bootstrap role. ceii_test owns a separate test database. The migration environment is deliberately restricted to its exact role, database, loopback host, explicit port and generated password format, without query overrides. The [domain schema](database-schema.md) holds local, versioned research candidates. [Ingestion](data-engineering.md) and [SQL reports](sql-analytics.md) run offline. The development bootstrap role is unsuitable for deployment.

## Offline estimation

The [estimation package](../apps/api/src/ceii/estimation) runs under the locked data group. Its domain, sensitivity and reconciliation modules require only the standard library. Frozen inputs exclude published mass. The service joins a pinned source candidate to a verified database snapshot, projects activity and factors, then compares the outputs to separate references. The CLI offers read-only selection and explicit complete-batch persistence. SQL independently groups stored cell facts. Scientific review and publication remain separate decisions. No API request starts calculations or loads files.

## Research data flow

Offline acquisition → immutable raw snapshots → validation and normalization → deterministic Python computation → scientific checks → PostgreSQL publication → read-only FastAPI → React with ArcGIS → reports. Keep raw, staging, processed and published generations separate. Proposed keys include vintage, source, year, county text GEOID, basin, district, road and size fraction. County activity, road and region shares and reference totals have different grains. Reconcile at their own grain before joining. Native analytical SQL should check uniqueness, coverage and conservation independently.

| Stage | Deliverable and entry condition |
|---|---|
| 1 | Foundation and feasibility accepted |
| 2 | Local ingestion and analytical SQL accepted |
| 3 | Estimation and scientific QA accepted with documented rounding and exception policy |
| 4 | Read-only inventory analytics implemented for local review, public exposure disabled |
| 5 | ArcGIS and reporting UI for verified geography |
| 6 | Public web deployment on AWS Lightsail with Docker Compose and HTTPS |

The demo covers Riverside County in 2023 and two nested particle fractions. The five views use React Router and native charts. Only Overview uses ArcGIS. Mobile-source and community pages remain deferred. A county display needs no PostGIS, orchestration or extra services. No public write, ingestion or administration endpoints are planned here.

## Request boundaries

The factory defaults to disabled selections. The [private Compose overlay](deployment.md#private-research-demo) verifies a pinned manifest and production role at startup. Only the one-time importer receives owner access and the scoped CSV files. For development inventory a dedicated loopback launcher obtains two explicit pins, runs the existing archive and persisted batch checks in a separate offline process, then hands only the pins and an in-memory snapshot digest to the factory. Preview requires development mode and the generated test target. Only the verification subprocess needs the data group. The HTTP process imports packaged SQL, Pydantic models and the async database stack. The React bundle receives no database settings.

Every selected inventory request starts a repeatable-read, read-only transaction, checks the scoped digest and identity, then executes at most one analytical query. The API pool and disposal lifecycle are shared with the probes. See [SQL catalog](sql-analytics.md) and [security boundaries](api.md#operating-boundaries). The digest detects changes since verification. It conveys no rights or scientific approval. The mobile artifact has an independent storage boundary. No DDL change was required.

### Independent monitoring projection

A content-addressed projection fits six eligible sites and a single year without changing the guarded inventory schema. The Python review environment runs PDF and GIS extraction. In development a startup subprocess verifies the registry, every provider hash, county bytes and the exact reviewed projection. The launcher checks the returned bytes again and constructs immutable bounded models. In the private demo the factory verifies the read-only projection against the same reviewed digest without archives. HTTP handlers have no file access. A replacement requires a reviewed new pin and a process restart. This trades searchable history for small, reproducible snapshots. Observations never enter inventory SQL, modeled calculations or downloads.
