import io
from itertools import combinations
import unittest
from web import build
from editor import CHOICES
from local_store import LocalStore

class Routes(unittest.TestCase):
    def setUp(self):
        self.store = LocalStore()
        self.client = build(self.store).test_client()

    def tearDown(self):
        self.store.pool.shutdown()

    def test_combinations(self):
        for n in range(1,4):
            for opts in combinations(CHOICES,n):
                reply = self.client.post("/analyse",data=dict(show=list(opts),example="bowl"))
                self.assertIn(reply.status_code,(200,202))
                self.store.pool.shutdown()
                data = self.client.get("/jobs/"+reply.json["ticket"]).json
                self.assertEqual(3,len(data["drafts"]))
                keys = data["drafts"][0]["metrics"]
                self.assertEqual(set(opts), set(keys).intersection(CHOICES))
        self.assertEqual(3,self.store.completed)

    def test_upload(self):
        post = self.client.post("/analyse",data=dict(
            draft=(io.BytesIO(b"Blue."),"blue.txt"),show="terms"))
        self.assertIn(post.status_code,(200,202))

    def test_reject(self):
        for show in ("","nonsense"):
            self.assertEqual(400,self.client.post("/analyse",data={
                "example":"bowl","show":show}).status_code)
        self.assertEqual(404,self.client.get("/jobs/nope").status_code)

    def test_publication(self):
        self.assertEqual(400,self.client.post("/publish").status_code)
        self.assertEqual(200,self.client.post("/publish", headers={"X-Vellum":"edition"}).status_code)
        self.assertEqual("button",self.client.get("/edition").json["runs"][0]["source"])

    def test_status(self):
        self.assertEqual("LocalStore", self.client.get("/health").json["backend"])
