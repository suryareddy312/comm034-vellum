"""One Parquet object per published edition. Reads never scan the cache."""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
from editor import stamp

SQL = Path(__file__).with_suffix(".sql").read_text().split("-- statement")


def connect():
    from duckdb import connect as open_db
    return open_db(config={"threads": 1, "memory_limit": "192MB"})


def open_edition(db, path, payload):
    if payload:
        path.write_bytes(payload)
        db.execute("CREATE TABLE catalogue AS SELECT * FROM read_parquet(?)", [str(path)])
    else:
        db.execute(SQL[0])


def dictionaries(db, query):
    result = db.execute(query)
    names = [col[0] for col in result.description]
    return [dict(zip(names, row)) for row in result.fetchall()]


def report(store):
    payload, _ = store.snapshot()
    with TemporaryDirectory() as tmp, connect() as db:
        open_edition(db, Path(tmp)/"read.parquet", payload)
        totals, openings, lengths, runs = [dictionaries(db,q) for q in SQL[1:]]
        return dict(totals=totals[0], openings=openings, lengths=lengths,
                    runs=runs, bytes=len(payload or b""))


def facts(doc):
    k, t, data = doc["id"], doc["finished"], doc["result"]
    yield ("label", k, None, data["words"], data["sentences"], t)
    for size, n in data["histogram"]:
        yield ("length", k, None, size, n, t)
    for metric, series in (("openings","opening"),("terms","term")):
        for name, n in data[metric]:
            yield (series, k, name, n, None, t)


def publish(store, source):
    for _ in range(3):
        payload, version = store.snapshot()
        with TemporaryDirectory() as tmp, connect() as db:
            path = Path(tmp)
            open_edition(db, path/"before.parquet", payload)
            history = dictionaries(db, SQL[-1])
            if source == "button" and history:
                age = datetime.now(timezone.utc) - datetime.fromisoformat(history[0]["published"])
                if age.total_seconds() < 8:
                    raise BlockingIOError("An edition just went live. Try again in eight seconds.")
            known = {r[0] for r in db.execute(
                "SELECT item FROM catalogue WHERE series = 'label'").fetchall()}
            added = []
            for doc in store.scan():
                if doc["id"] not in known:
                    added.extend(facts(doc))
                    known.add(doc["id"])
            n = sum(r[0]=="label" for r in added)
            now = stamp()
            added.append(("run", now, source, len(known), n, now))
            db.executemany("INSERT INTO catalogue VALUES (?,?,?,?,?,?)", added)
            target = path/"next.parquet"
            db.execute("COPY catalogue TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",[str(target)])
            if store.publish(target.read_bytes(), version):
                return dict(published=now, drafts=len(known), additions=n, source=source)
    raise RuntimeError("Concurrent publishers. Retry this transfer.")
