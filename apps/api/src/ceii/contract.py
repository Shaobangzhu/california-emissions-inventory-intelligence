"""Print the public contract offline and enforce the full GET allowlist."""

import json

from fastapi.routing import APIRoute
from starlette.routing import BaseRoute

from .config import Settings
from .main import create_app

INVENTORY = (
    "status",
    "metadata",
    "summary",
    "roads",
    "regions",
    "cells",
    "comparisons",
    "factors",
    "sensitivity",
    "quality",
    "methodology",
    "sources",
)
EXPECTED = {
    "/health",
    "/ready",
    "/api/v1/monitoring/status",
    "/api/v1/monitoring/stations",
    "/api/v1/exports/inventory.csv",
    "/api/v1/exports/inventory.json",
    *("/api/v1/inventory/" + name for name in INVENTORY),
}


def contract() -> str:
    app = create_app(Settings(environment="development", origins="", database_url=None))
    routes: list[BaseRoute] = []
    for entry in app.routes:
        nested = getattr(entry, "original_router", None)
        routes.extend(nested.routes if nested else [entry])
    if len(routes) != len(EXPECTED) or any(
        not isinstance(route, APIRoute)
        or route.path not in EXPECTED
        or route.methods != {"GET"}
        for route in routes
    ):
        raise ValueError("Unexpected route, including hidden endpoints")
    schema = app.openapi()
    paths = schema["paths"]
    if set(paths) != EXPECTED or any(set(path) != {"get"} for path in paths.values()):
        raise ValueError("Unexpected API surface")
    return json.dumps(schema, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    print(contract(), end="")
