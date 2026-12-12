"""Check the disclosed transaction fields directly in the seven original repository ZIPs."""

import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
from verify import HERE, read_rows


def check(task):
    url, records, cache = task
    path = cache / url.rsplit("/", 1)[1]
    if not path.exists():
        part = path.with_suffix(".part")
        with urlopen(url, timeout=90) as response, part.open("wb") as stream:
            shutil.copyfileobj(response, stream)
        part.replace(path)
    ids = [k.encode("ascii") for k in records]
    found = set()
    with (
        zipfile.ZipFile(path) as archive,
        archive.open(archive.namelist()[0]) as stream,
    ):
        header = next(csv.reader([next(stream).decode("utf-8-sig")]))
        for line in stream:
            if not any(k in line for k in ids):
                continue
            row = dict(zip(header, next(csv.reader([line.decode("utf-8")]))))
            key = row["Dissemination Identifier"]
            if key in records:
                for field, value in records[key].items():
                    assert row[field] == value, (key, field, row[field], value)
                found.add(key)
    assert found == records.keys(), (path.name, found)
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return dict(url=url, sha256=digest.hexdigest(), identifiers=sorted(found))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    by_url = defaultdict(dict)
    for r in read_rows("ibov_notices.csv"):
        by_url[r["source"]][r["Dissemination Identifier"]] = {
            k: v for k, v in r.items() if k not in ("day", "source")
        }
    for r in json.loads((HERE / "spx_pair.json").read_text()):
        by_url[r["source"]][r["id"]] = {
            "Execution Timestamp": r["execution"],
            "Effective Date": r["effective"],
            "Expiration Date": r["expiry"],
            "Strike Price": r["strike"],
        }
    with ThreadPoolExecutor(max_workers=3) as pool:
        report = list(
            pool.map(
                check, [(u, rows, args.cache) for u, rows in sorted(by_url.items())]
            )
        )
    (HERE / "revision" / "transaction_source_check.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(
        sum(len(r["identifiers"]) for r in report),
        "notices matched in",
        len(report),
        "original daily files.",
    )


if __name__ == "__main__":
    main()
