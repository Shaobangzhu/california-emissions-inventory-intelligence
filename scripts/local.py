"""Create isolated local settings once, without reading inherited database URLs."""

from pathlib import Path
from secrets import token_hex
from argparse import ArgumentParser

parser = ArgumentParser()
parser.add_argument("--pg-port", type=int, default=55432)
port = parser.parse_args().pg_port
if not 1024 <= port <= 65535:
    parser.error("Invalid port")
dev, test = token_hex(24), token_hex(24)
files = {
    ".env": f"POSTGRES_PASSWORD={dev}\nTEST_PASSWORD={test}\nPG_PORT={port}\n",
    "apps/api/.env": f"DATABASE_URL=postgresql://ceii_dev:{dev}@127.0.0.1:{port}/ceii_dev\n",
    "apps/api/.env.test": f"CEII_TEST_URL=postgresql://ceii_test:{test}@127.0.0.1:{port}/ceii_test\n",
    "apps/web/.env": Path("apps/web/.env.example").read_text(),
}
if any(Path(name).exists() for name in files):
    raise SystemExit("Existing settings found. Preserve credentials and inspect setup.")
for name, content in files.items():
    path = Path(name)
    path.touch(mode=0o600, exist_ok=False)
    path.write_text(content)
