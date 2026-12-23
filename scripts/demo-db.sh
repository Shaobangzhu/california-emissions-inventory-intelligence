#!/bin/sh
# Run only against this checkout's existing, unexposed production Compose DB.
set -eu
project=${1:?Expected project}
envfile=${2:?Expected private environment file}
case "${3:-}" in provision|import) ;; *) echo 'Expected provision or import' >&2; exit 1 ;; esac
[ -z "${DOCKER_HOST:-}${DOCKER_CONTEXT:-}${COMPOSE_FILE:-}" ]
[ "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" = unix:///var/run/docker.sock ]
[ "$(stat -c %a "$envfile")" = 600 ]
production() {
    docker compose --env-file "$envfile" -p "$project" -f compose.prod.yaml "$@"
}
db=$(production ps --status running -q db)
labels='{{index .Config.Labels "com.docker.compose.project.working_dir"}}|{{index .Config.Labels "com.docker.compose.project"}}|{{index .Config.Labels "com.docker.compose.service"}}|{{.Config.Image}}|{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql"}}{{.Name}}{{end}}{{end}}|{{len .HostConfig.PortBindings}}|{{range $k,$v := .NetworkSettings.Networks}}{{$k}}{{end}}'
[ "$(docker inspect -f "$labels" "$db")" = "$PWD|$project|db|postgres:18-bookworm|${project}_pgdata|0|${project}_default" ] ||
    { echo 'Compose database ownership mismatch' >&2; exit 1; }
[ "$(docker volume inspect -f '{{index .Labels "com.docker.compose.project"}}' "${project}_pgdata")" = "$project" ]
address=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$db")
[ -n "$address" ]
production run --rm --no-deps -T --user "$(id -u):$(id -g)" \
    --env-from-file "$envfile" -e "CEII_DB_ADDRESS=$address" \
    -v "$PWD/data/demo:/demo:ro" api /app/.venv/bin/python -m ceii.demo_transfer "$3"
