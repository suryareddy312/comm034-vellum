from concurrent.futures import ThreadPoolExecutor
import time
import unittest
from editor import Editor, CHOICES, LIMIT
from local_store import LocalStore


class EditorTests(unittest.TestCase):
    def setUp(self):
        self.store = LocalStore()
        self.app = Editor(self.store)

    def tearDown(self):
        self.store.pool.shutdown()

    def send(self, *files, choices=CHOICES):
        job = self.app.submit(files, choices)
        for _ in range(100):
            if job["done"]:
                return job["drafts"]
            time.sleep(.01)
            job = self.app.poll(job["ticket"])
        self.fail("queue did not drain")

    def test_overlap(self):
        with ThreadPoolExecutor(6) as p:
            list(p.map(lambda i:self.send((str(i)+".txt",b"One.")), range(15)))
        self.assertEqual(1, self.store.completed)

    def test_reuse_and_choice(self):
        first, second = self.send(("a.txt",b"Hi."), ("b.txt",b"Hi."),choices=["terms"])
        self.assertEqual("duplicate",second["mode"])
        self.assertNotIn("lengths",first["metrics"])
        later, = self.send(("c.txt",b"Hi."),choices=["lengths"])
        self.assertEqual("cached",later["mode"])
        self.assertIn("lengths",later["metrics"])
        self.assertEqual(1,self.store.completed)

    def test_same_name_changes(self):
        a,b = self.send(("x.txt",b"1"),("x.txt",b"2"))
        self.assertNotEqual(a["digest"],b["digest"])

    def test_invalid_before_submission(self):
        for bad in (b" ", b"\xff", b"\0", b"T"*(LIMIT+1)):
            with self.assertRaises(ValueError):
                self.send(("a.txt",b"Hi"),("b.txt",bad))
        self.assertFalse(self.store.docs)

    def test_paths(self):
        self.assertEqual("draft.txt",self.send(("../../draft.txt",b"X"))[0]["name"])

    def test_unknown_ticket(self):
        with self.assertRaises(KeyError):
            self.app.poll("a"*32)

    def test_redelivery(self):
        self.send(("x.txt", b"Clay"))
        r = self.store.scan()[0]
        self.app.work(r["id"], r["token"])
        self.assertEqual(self.store.completed,1)
        self.assertFalse(self.store.data)
