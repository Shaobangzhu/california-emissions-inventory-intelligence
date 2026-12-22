# Local evidence log

**2026-12-22 UTC.** Engineering checks passed locally. The scientific benchmark is conditional. Owner acceptance, remote checks, provider validation and release remain open. This log contains observations from this checkout only.

## Baseline

The checkout already tracked the requested feature branch. The initial clean tree contained only README.md and no applicable project instructions. Origin matched the intended owner and project over SSH. SSH fetch failed authentication (128). HTTPS ls-remote verified main and the feature, and a direct HTTPS fetch of main succeeded. Both matched local HEAD and main at `eb0620a95d643dd312f153b1db76711687efc65c`. The ancestor check returned 0 and the left/right count was 0/0. No branch recreation, staging or commit was needed.

Git 2.53.0, system Python 3.14.4, Node 22.23.4, npm 10.9.9, Docker 29.9.3 and Compose 5.7.1 were present. uv and Python 3.12 were initially absent. Used a local uv 0.14.0 binary verified against PyPI metadata and its managed CPython 3.12.16. No global package change. Initial ports 5173, 4173, 8000 and 55432 were free, with no CEII containers or volumes.

## Command outcomes

| Gate | Exit | Local observations |
|---|---:|---|
| Compose config --quiet, up -d --wait, pg_isready and direct SELECT 1 | 0 | PostgreSQL 18.7, ceii_test login and database, returned 1 |
| sh scripts/api-check.sh | 0 | uv lock --check, sync --locked, Ruff lint and format, strict mypy, 27 pytest passes, zero skips |
| Alembic heads, upgrade head, current within API checks | 0 | Empty output for heads and current, version table count 0, no domain revisions |
| Real stop and restoration | 0 | Checked project directory, name, port and test DB. Ready 200 → 503 → 200, health stayed 200 during outage |
| sh scripts/web-check.sh | 0 | npm ci, ESLint, tsc, 7 Vitest passes, Vite production bundle |
| e2e npm ci, Chromium install, npm run test:e2e | 0 | Playwright 1.66.1, 2 passes, no retries or skips, real ready 200, JS and CSS 200, axe zero violations, separate single 503 and keyboard recovery |
| Clean source-only repetition | 0 | New ignored directory, no copied credential files or node_modules, new ceii01verify project on 55433, fresh API environment, 26 API tests at that point, 7 web, 2 browser and 4 research checks. No raw data, zero of 24 local files matched as expected |
| Final recheck after adding inherited-routing guard | 0 | 27 API, 7 web, 2 browser, 4 offline research tests. npm ls passed. SHA-256 of all three locks unchanged through reinstall. Separate locked no-dev API installation exposed only the two GET paths |
| research/worksheet.py --extract and direct rerun | 0 | 24/24 local hashes, 16 rows, one valid polygon, 129 mobile rows. Four reference rows independently compared to the visual transcription. Direct road-weighted sums and integer-cent worked example agreed with the worksheet |
| actionlint 1.7.12, YAML/JSON parse, Render and Vercel schemas | 0 | Three read-only bounded jobs. Action release tags and action.yml checked upstream. Local jsonschema 4.26.0 and PyYAML 6.0.5. No live validation |
| npm audit, npm audit --omit=dev and pip-audit | 0 | Zero reported advisories in web runtime and full web, E2E and exported locked API dependencies including development packages. Local project omitted from advisory lookup. Scientific utilities and container OS were outside this scan |

All browser/API processes started for tests were closed. Both CEII containers were stopped and named volumes retained. No listeners remained on the selected ports. The original ignored credentials remain necessary to reuse these volumes. Do not reuse the verification project as a fresh instance.

## Diagnostics and limitations

- npm 10 failed initial dependency-tree resolution twice with edgesOut. npm 11 generated the web lock in the project cache. Normal npm 10 ci and peer checks passed. Vite 8 needs Node 22.12 or later on this line and ESLint 10 needs at least 22.13.
- First API collection failed (2) because async SQLAlchemy needed greenlet. The asyncio extra fixed it. Starlette's httpx warning was resolved with httpx2. The first synthetic zero-reference test exposed a diagnostic division by zero. It now reports undefined and passes.
- The initial browser run warned about conflicting NO_COLOR and FORCE_COLOR. Unsetting NO_COLOR for the later session removed the warning. pip-audit warned about no-deps mode. An explicit lock export including hashes was checked again using uv tool run pip-audit. The standalone uvx launcher was unavailable.
- A source-only test directory in an existing checkout is a clean installation rehearsal with shared tool caches. It does not verify GitHub Actions, a new remote clone, hosted builds, production network behavior, backups or real migrations. No scientific provider is needed by CI. See [scientific findings](../research/scientific-data-feasibility.md) and the [owner checklist](../docs/qa.md).
