import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.main import app


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        vectors = patch('app.services.hybrid.semantic', return_value=[])
        vectors.start()
        self.addCleanup(vectors.stop)
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        db = patch("app.api.routes.knowledge.SessionLocal", sessionmaker(engine))
        db.start()
        self.addCleanup(db.stop)
        self.client = TestClient(app, base_url="http://testserver/api/v1/knowledge/")
        self.addCleanup(self.client.close)

    def test_retrieval(self):
        c = self.client
        self.assertEqual(c.post("categories", json={"name": "耳机"}).status_code, 201)
        self.assertEqual(c.get("categories").json(), ["耳机"])
        files = [("files", ("说明.txt", ("其他内容。" * 80 + "无线蓝牙耳机续航时间约8小时").encode())),
                 ("files", ("问答.md", "问：颜色？\n答：蓝色\n问：耳机续航？\n答：约8小时".encode()))]
        self.assertEqual(c.post("imports", data={"category": "耳机"}, files=files).status_code, 201)
        q = {"query": "这款无线蓝牙耳机的续航时间是多久？"}
        hits = c.post("search", json=q).json()["items"]
        self.assertEqual(len(hits), 2)
        self.assertGreater(hits[0]["score"], hits[1]["score"])
        self.assertIn("8小时", hits[0]["snippet"])
        self.assertEqual(hits[1]["snippet"], "问：耳机续航？\n答：约8小时")
        path = "documents/" + hits[0]["id"]
        self.assertEqual(c.patch(path, json={**hits[0], "status": "disabled"}).status_code, 200)
        self.assertEqual(len(c.post("search", json=q).json()["items"]), 1)
        self.assertEqual(c.delete(path).status_code, 204)
        self.assertEqual(len(c.get("").json()), 1)

    def test_delete_category(self):
        c = self.client
        name = "活动/夏季"
        c.post("categories", json={"name": name})
        self.assertEqual(c.delete("categories", params={"name":"商品参数"}).status_code, 409)
        self.assertEqual(c.delete("categories", params={"name":name}).status_code, 204)
        self.assertEqual(c.get("categories").json(), [])
        self.assertEqual(c.delete("categories", params={"name":name}).status_code, 404)
        c.post("categories", json={"name": name})
        c.post("imports", data={"category":name}, files={"files":("demo.md", b"test")})
        self.assertEqual(c.delete("categories", params={"name":name}).status_code, 409)
        self.assertEqual(c.get("").json()[0]["content"], "test")

    def test_validation(self):
        for q in ("   ", "问" * 201):
            self.assertEqual(self.client.post("search", json={"query": q}).status_code, 422)
        files = [("files", ("one.txt", b"valid")), ("files", ("empty.txt", b""))]
        res = self.client.post("imports", data={"category": "商品参数"}, files=files)
        self.assertEqual(res.status_code, 422)
        self.assertEqual(self.client.get("").json(), [])

    def test_page_counts_and_filters(self):
        files = [("files", (f"guide{i}.txt", f"sample {i}".encode())) for i in range(5)]
        c = self.client
        self.assertEqual(c.post("imports", data={"category": "运营策略"}, files=files).status_code, 201)
        data = c.get("?page=3&size=2").json()
        self.assertEqual((data["total"], len(data["items"])), (5, 1))
        self.assertEqual(c.get("?page=1&q=guide3").json()["total"], 1)
        self.assertEqual(c.get("?folders=true&status=active").json()["counts"], {"运营策略": 5})
        self.assertEqual(c.get("?page=1&size=101").status_code, 422)

    def test_long_markdown(self):
        c = self.client
        body = "# 推广\n## 首发\n" + "测" * 16000 + "\n## 后续\n复购提醒"
        file = ("guide.md", body.encode())
        self.assertEqual(c.post("imports/check", files={"file":file}).json()["length"], len(body))
        self.assertEqual(c.get("").json(), [])
        self.assertEqual(c.post("imports", data={"category":"运营策略"}, files={"files":file}).status_code, 201)
        self.assertEqual(c.get("").json()[0]["content"], body)
        hit = c.post("search", json={"query":"复购提醒"}).json()["items"][0]
        self.assertIn("推广 › 后续", hit["snippet"])
        for n, status in [(500000, 200), (500001, 422)]:
            self.assertEqual(c.post("imports/check", files={"file":("test.md", b"a"*n)}).status_code, status)
