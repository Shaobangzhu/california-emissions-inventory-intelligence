"""Independent rectangular extraction and rank check for the reviewed archive."""

import json
import re
from decimal import Decimal

import pymupdf

from monitoring import archive


def require(ok, label):
    if not ok:
        raise ValueError(f"Monitoring acceptance failed at {label}")


def main():
    data = json.loads(archive.verify(archive.VERSION))
    sites = {site["aqs"]: site for site in data["sites"]}
    require(len(sites) == len(data["sites"]) == 6, "station count")
    raw = archive.originals(archive.DATA)
    page = pymupdf.open(stream=raw["table.pdf"], filetype="pdf")[1]
    text = page.get_textpage()
    seen = set()
    blanks = 0
    for y in (299, 308.3, 317.7, 327, 336.4, 345.7, 355, 364.5):
        key, *tokens = [
            page.get_textbox((x - 17, y - 5.1, x + 17, y + 4.3), textpage=text).strip()
            for x in (163, 203, 244, 366, 407, 448, 582)
        ]
        require(key not in seen and re.fullmatch("06065[0-9]{4}", key), "identity")
        seen.add(key)
        if not any(tokens):
            require(key not in sites, "empty rows")
            blanks += 1
            continue
        site = sites[key]
        for field, values in [("pm10", tokens[:3]), ("pm25", tokens[3:])]:
            reading = site[field]
            if any(values):
                require(
                    reading["state"] == "reported"
                    and values
                    == [str(reading["days"]), reading["peak"], reading["mean"]],
                    "table field",
                )
            else:
                require(reading == {"state": "unreported"}, "blank")
        name = site["record"]
        record = raw[name]
        doc = (
            record.decode("latin1")
            if name.endswith("html")
            else pymupdf.open(stream=record, filetype="pdf")[2].get_text()
        )
        require(key in doc and site["name"] in doc, "agency crosswalk")
        # Compare different agency coordinate resolutions. Never replace the
        # selected annual coordinates or silently average the two positions.
        for field, pattern in (("lat", r"33[.]\d{5,6}"), ("lon", r"-11[67][.]\d{5,6}")):
            require(
                any(
                    abs(Decimal(token) - Decimal(site[field])) < Decimal("0.0002")
                    for token in re.findall(pattern, doc)
                ),
                field,
            )
    require(blanks == 2 and set(sites) <= seen, "inclusion")
    for field, count in (("pm10", 6), ("pm25", 3)):
        values = [
            (s["name"], s[field])
            for s in sites.values()
            if s[field]["state"] == "reported"
        ]
        require(len(values) == count, "coverage")
        for metric in ("mean", "peak"):
            ranks = {
                name: 1
                + sum(
                    Decimal(other[metric]) > Decimal(v[metric]) for _, other in values
                )
                for name, v in values
            }
            print(field, metric, sorted(ranks.items(), key=lambda x: x[1]))
            if field == "pm10":
                require(
                    ranks["Lake Elsinore"] == (6 if metric == "mean" else 2),
                    "Lake Elsinore rank",
                )
    print("Verified eight table rows, six crosswalks and nine reported summaries.")


if __name__ == "__main__":
    main()
