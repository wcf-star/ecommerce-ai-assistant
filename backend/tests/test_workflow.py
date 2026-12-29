from contextlib import ExitStack
import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.main import app
from app.models import MaterialDraft
from app.services.workflow import backfill

DATA = dict(title="杯子", position="随行", audience="用户", concept="小巧",
            priceRange="待验证", highlights=["轻"], sellingPoints=["轻便"],
            detail="提纲", instructions="请清洗", parameters=[dict(label="容量", value="1L")],
            faq=[dict(question="能装水吗", answer="可以")])
INPUT = dict(category="杯子", product="杯子，1L", market="国内", audience="用户",
             strategyMarkdown="策略正文", attachments=[dict(name="a.csv", text="竞品内容")])


class Workflow(unittest.TestCase):
    def setUp(self):
        vectors = patch('app.services.hybrid.semantic', return_value=[])
        vectors.start()
        self.addCleanup(vectors.stop)
        stack = ExitStack()
        self.addCleanup(stack.close)
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.db = sessionmaker(engine, autoflush=False)
        for module in ("app.services.material", "app.api.routes.material",
                       "app.api.routes.review", "app.api.routes.knowledge"):
            stack.enter_context(patch(module + ".SessionLocal", self.db))
        stack.enter_context(patch("app.services.material.build_analysis",
                                return_value=dict(stats={}, nlp={}, total=0)))
        self.chat = stack.enter_context(patch("app.services.material.chat",
                                           return_value=json.dumps(DATA)))
        from contextlib import asynccontextmanager

        @asynccontextmanager
        async def isolated(app):
            yield
        stack.enter_context(patch.object(app.router, "lifespan_context", isolated))
        self.client = stack.enter_context(TestClient(app, base_url="http://testserver/api/v1/"))

    def test_missing_title_uses_configured_model(self):
        partial = {k: v for k, v in DATA.items() if k != "title"}
        self.chat.side_effect = [json.dumps(partial), "补全的标题"]
        with patch("app.services.material.get_settings") as settings:
            settings.return_value.model_name = "configured-model"
            response = self.client.post("materials/generate", json=INPUT)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "补全的标题")
        self.assertEqual(response.json()["basis"]["model"], "configured-model")
        self.assertEqual([call.kwargs["model"] for call in self.chat.call_args_list],
                         ["configured-model", "configured-model"])

    def test_flow(self):
        c = self.client
        r = c.post("materials/generate", json=INPUT)
        self.assertEqual(r.status_code, 200, r.text)
        prompt = self.chat.call_args.args[0][1]["content"]
        self.assertIn("竞品内容", prompt)
        self.assertIn("策略正文", prompt)
        for expected in (200, 422):
            self.assertEqual(c.post("materials/1/submit", json={"actor": "甲"}).status_code, expected)

        def act(action, expected=200, **kwargs):
            info = c.get("reviews").json()[0]
            payload = {"actor": "乙", "revision": info["revision"], "action": action, **kwargs}
            response = c.post("reviews/1/actions", json=payload)
            self.assertEqual(response.status_code, expected, response.text)

        act("approve", 422)
        act("start")
        act("reject", 422, reason="  ")
        act("reject", reason="补充标题")
        act("submit", 422)
        act("edit", content={**DATA, "title": "新版"})
        act("submit")
        act("start")
        self.assertEqual(c.get("knowledge").json(), [])
        act("approve", 409, revision=1)
        with patch("app.services.workflow.publish", side_effect=ValueError("写入失败")):
            act("approve", 422)
        self.assertEqual(c.get("reviews").json()[0]["status"], "reviewing")
        self.assertEqual(c.get("knowledge").json(), [])
        act("approve")
        act("approve", 422)
        act("edit", 422, content=DATA)
        docs = c.get("knowledge").json()
        self.assertEqual(len(docs), 4)
        self.assertTrue(all(d["taskId"] == 1 and d["version"] == 2 for d in docs))
        act("revise", content=DATA)
        act("submit")
        act("start")
        act("approve")
        docs = c.get("knowledge").json()
        self.assertEqual([d["version"] for d in docs if d["status"] == "active"], [3]*4)
        self.assertEqual(len(c.get("reviews/1").json()["versions"]), 3)
        self.assertEqual(c.post("knowledge/search", json={"query": "新版"}).json()["items"], [])

    def test_invalid_generation_and_files(self):
        self.chat.return_value = "{}"
        self.assertEqual(self.client.post("materials/generate", json=INPUT).status_code, 422)
        self.assertEqual(self.client.get("materials/history").json(), [])
        response = self.client.post("materials/parse", files={"file": ("a.csv", b"name,price")})
        self.assertEqual(response.json()["text"], "name,price")

    def test_legacy(self):
        with self.db.begin() as session:
            session.add(MaterialDraft(product="旧", market="国内", audience="用户", position="旧",
                        status="pending_review", input_payload={}, result_payload=DATA))
        for _ in range(2):
            with self.db.begin() as session:
                backfill(session)
        self.assertEqual(len(self.client.get("reviews").json()), 1)
        self.assertEqual(len(self.client.get("reviews/1").json()["events"]), 1)
