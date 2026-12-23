# Controlled road exports

Downloads are limited to the development `local_preview`. In `private_demo`, Sources explains the redistribution restriction and both attachment routes return 403 `exports_disabled` for valid requests. The private transfer package has no HTTP route.

Only CEII baseline road-level comparisons against agency road-cell sums are downloadable. One road, path and pollutant define a record for the selected version. Both formats use the same validated records and accept only road, path and pollutant. The maximum is 4 × 2 × 2 = 16. Order follows path, pollutant and road in the database. The default is all sixteen. No caller-supplied filename, file path, query expression, dataset or run is supported.

The [Export schema](openapi.json) defines column names. CSV follows model declaration order, identical to JSON object field order. Both include the version pair, local mode, text GEOID, vintage, source, units, path, scenario, basis, signed and absolute differences, relative percentage, diagnostic, computational and scientific status and authorization. JSON is a UTF-8 array with exact decimal strings. CSV is UTF-8 with a header and CRLF, lowercase booleans and an empty field for null. Import GEOID as text in spreadsheet software. A leading apostrophe protects formula-like text after whitespace checks. Negative decimals keep the minus sign.

Run the [client sequence](api.md#client-sequence) in the same shell first. Use a new ignored directory under the checkout root. Both responses are attachments with fixed ceii-roads filenames. Never redistribute these research outputs.

```sh
mkdir -p data/staging
out=$(mktemp -d data/staging/roads.XXXXXXXX)
for ext in csv json
do
  curl -fsS -H "Inventory-Version: $version" "$base/api/v1/exports/inventory.$ext" -o "$out/roads.$ext"
done
python3 - "$out" <<'PY'
import csv, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
records = json.loads((root / "roads.json").read_bytes())
with (root / "roads.csv").open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len(records) == 16
for row, item in zip(rows, records, strict=True):
    assert list(row) == list(item) and row["geoid"] == "06065"
    assert row == {k: "" if v is None else str(v).lower() if isinstance(v, bool) else str(v) for k,v in item.items()}
print("16 matching road records")
PY
```

The [same availability and version errors](api.md) apply to both formats. On an error discard partial local files and recheck status. These endpoints exclude raw files, full agency transcriptions and mobile outputs.

## Browser review

In Sources choose a pollutant, calculation path and road, then CSV or JSON. The web client checks the selected inventory generation, attachment name, media type, schema, identity and filters before offering the original bytes. The API exposes Content-Disposition to the configured local origins. Changing filters or leaving the view cancels pending work. Recheck status and retry after a conflict. Disabled inventory cannot produce a download. Keep files in private storage even when computational verification succeeds. No monitor records, geometry, raw archives or mobile outputs are available through these actions.
