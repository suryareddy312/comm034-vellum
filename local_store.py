"""Process-local adapter used by the development server and tests."""
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from editor import Editor


class LocalStore:
    def __init__(self):
        self.mutex = threading.RLock()
        self.docs, self.data, self.versions = {}, {}, {}
        self.pool = ThreadPoolExecutor(max_workers=4)
        self.archive = None
        self.completed = 0

    def get(self, key):
        with self.mutex:
            r = self.docs.get(key)
            if r and r["_until"] < time.monotonic():
                del self.docs[key]
                return None
            return deepcopy(r)

    def create(self, doc):
        with self.mutex:
            if self.get(doc["id"]):
                return False
            self.docs[doc["id"]] = dict(doc, _until=time.monotonic()+doc["ttl"])
            return True

    def dispatch(self, key, token, raw):
        self.data[token] = raw
        self.pool.submit(Editor(self).work, key, token)

    def read(self, token):
        return self.data[token]

    def discard(self, token):
        self.data.pop(token, None)

    def lock(self, r):
        with self.mutex:
            doc = self.docs.get(r["id"])
            if not doc or doc["state"] != "waiting" or doc["token"] != r["token"]:
                return False
            doc["state"] = "reading"
            return True

    def finish(self, r):
        with self.mutex:
            if self.docs[r["id"]]["token"] != r["token"]:
                raise RuntimeError("Expired claim")
            self.docs[r["id"]] = dict(r, _until=float("inf"))
            self.completed += 1

    def unlock(self, r):
        with self.mutex:
            if self.docs[r["id"]]["token"] == r["token"]:
                self.docs[r["id"]]["state"] = "waiting"

    def scan(self):
        with self.mutex:
            return [deepcopy(d) for d in self.docs.values() if d.get("state")=="ready"]

    def snapshot(self):
        with self.mutex:
            return self.archive, self.archive

    def publish(self, payload, version):
        with self.mutex:
            if version is not self.archive:
                return False
            self.archive = payload
            return True
