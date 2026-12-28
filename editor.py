"""Submit batches, coalesce work and project a result onto requested columns."""
import hashlib
import re
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from labels import measure

CHOICES = ("terms", "openings", "lengths")
LIMIT = 128 * 1024


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def validate(files, choices):
    if not 1 <= len(files) <= 6:
        raise ValueError("Choose one to six .txt drafts.")
    if not choices or set(choices).difference(CHOICES):
        raise ValueError("Choose at least one valid analysis.")
    for name, raw in files:
        if not name.lower().endswith(".txt") or not 0 < len(raw) <= LIMIT:
            raise ValueError("Use non-empty .txt files up to 128 KiB each.")
        if not raw.decode("utf-8-sig").strip() or b"\0" in raw:
            raise ValueError("Each label needs readable UTF-8 text.")


def filename(name):
    return re.sub(r"[^\w .()'-]", "_", re.split(r"[/\\]", name)[-1])[-85:]


class Editor:
    def __init__(self, store):
        self.store = store

    def submit(self, files, choices):
        validate(files, choices)
        index, order = {}, []
        for name, raw in files:
            key = hashlib.sha256(raw).hexdigest()
            order.append((key, filename(name), key in index))
            index.setdefault(key, (filename(name), raw))

        def reserve(key):
            old = self.store.get(key)
            if old:
                return "cached" if old["state"] == "ready" else "joined"
            name, raw = index[key]
            token = secrets.token_hex(16)
            record = dict(id=key, kind="draft", state="waiting", token=token,
                          name=name, created=stamp(), ttl=300)
            if not self.store.create(record):
                return "joined"
            self.store.dispatch(key, token, raw)
            return "new"

        with ThreadPoolExecutor(max_workers=4) as pool:
            modes = dict(zip(index, pool.map(reserve, index)))
        parts = [[k, n, "duplicate" if dup else modes[k]] for k,n,dup in order]
        receipt = dict(id=secrets.token_hex(16), kind="receipt", ttl=900,
                       choices=list(dict.fromkeys(choices)), items=parts)
        self.store.create(receipt)
        return self.poll(receipt["id"])

    def work(self, key, token):
        record = self.store.get(key)
        if not record or record["token"] != token or record["state"] == "ready":
            self.store.discard(token)
            return
        started = time.monotonic()
        if not self.store.lock(record):
            return
        try:
            raw = self.store.read(token)
            if hashlib.sha256(raw).hexdigest() != key:
                raise RuntimeError("Unexpected label content")
            result = measure(raw)
            record.update(state="ready", result=result, ttl=-1, finished=stamp(),
                          work_ms=round((time.monotonic() - started)*1000, 2))
            self.store.finish(record)
        except Exception:
            self.store.unlock(record)
            raise
        self.store.discard(token)

    def poll(self, ticket):
        job = self.store.get(ticket)
        if not job or job.get("kind") != "receipt":
            raise KeyError(ticket)
        keys = list(dict.fromkeys(row[0] for row in job["items"]))
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = dict(zip(keys, pool.map(self.store.get, keys)))
        output = []
        for key, name, mode in job["items"]:
            r = rows[key]
            if not r:
                raise KeyError(ticket)
            if r["state"] != "ready":
                return dict(ticket=ticket, done=False, pending=sum(
                    not row or row["state"] != "ready" for row in rows.values()))
            allowed = ["words", "sentences"] + job["choices"]
            if "lengths" in allowed:
                allowed.append("histogram")
            output.append(dict(name=name, mode=mode, digest=key,
                               metrics={k:r["result"][k] for k in allowed}))
        return dict(ticket=ticket, done=True, drafts=output)
