#!/bin/bash
set -euo pipefail

if [[ ! $POSTGRES_PASSWORD =~ ^[a-f0-9]{64}$ ||
      ! $CEII_API_PASSWORD =~ ^[a-f0-9]{64}$ ||
      $POSTGRES_PASSWORD == "$CEII_API_PASSWORD" ]]; then
    echo "Expected two different 64-character lowercase hex passwords" >&2
    exit 1
fi

psql_owner() {
    psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"
}

psql_owner <<'SQL'
CREATE ROLE ceii_api LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
REVOKE ALL ON DATABASE postgres, template1, ceii_prod FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE ceii_prod TO ceii_api;
SQL

# Let psql encrypt the password before it reaches the server.
printf '%s\n' "$CEII_API_PASSWORD" "$CEII_API_PASSWORD" | psql_owner -c '\password ceii_api'
