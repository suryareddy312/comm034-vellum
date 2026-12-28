import unittest
from editor import Editor, CHOICES
from local_store import LocalStore
from collection import report, publish


class Collection(unittest.TestCase):
    def setUp(self):
        self.store = LocalStore()

    def fill(self):
        Editor(self.store).submit([("one.txt",b"A pin. A small pin."),
                                   ("two.txt",b"The old wax is cracked.")], CHOICES)
        self.store.pool.shutdown()

    def test_isolation(self):
        self.fill()
        self.assertEqual(0,report(self.store)["totals"]["drafts"])
        publish(self.store,"button")
        self.store.scan = None
        v = report(self.store)
        self.assertEqual(3.33, v["totals"]["mean"])
        self.assertEqual(2,v["openings"][0]["uses"])
        self.assertEqual(3,sum(r["frequency"] for r in v["lengths"]))
        self.assertTrue(self.store.archive.startswith(b"PAR1"))

    def test_replay(self):
        self.fill()
        self.assertEqual(2,publish(self.store,"button")["additions"])
        self.assertEqual(0,publish(self.store,"timer")["additions"])
        self.assertEqual(2,len(report(self.store)["runs"]))

    def test_race(self):
        self.fill()
        original = self.store.publish
        calls = []
        def collide(data, old):
            calls.append(1)
            return len(calls)>1 and original(data, old)
        self.store.publish = collide
        self.assertEqual(2,publish(self.store,"timer")["drafts"])
        self.assertEqual(2,len(calls))

    def test_empty(self):
        publish(self.store,"timer")
        self.assertEqual(None,report(self.store)["totals"]["mean"])

    def test_cooldown(self):
        publish(self.store,"button")
        with self.assertRaises(BlockingIOError):
            publish(self.store,"button")
