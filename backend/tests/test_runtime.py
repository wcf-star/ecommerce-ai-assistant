from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.main import app
from app.models import Category, MarketReport
from app.services import report, hybrid, market


class RuntimeTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.url = "sqlite:///" + str(Path(temp.name) / "runtime.db")
        self.engine = create_engine(self.url)
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(self.engine)
        with self.db.begin() as db:
            db.add(Category(id=1, name="sample"))
            db.add(MarketReport(id=1, category_id=1, title="test", markdown="test", status="generated"))

    def test_restart_pending_report(self):
        with patch.object(report, "SessionLocal", self.db):
            token = report.request_report("sample")["job"]
        self.engine.dispose()
        other = create_engine(self.url)
        self.addCleanup(other.dispose)
        with patch.object(report, "SessionLocal", sessionmaker(other)), patch.object(
                report, "generate_report", return_value={"id":"report-1"}):
            report.run_job(token)
            self.assertEqual(report.request_report("sample", job_id=token)["report"]["id"], "report-1")

    def test_share_links(self):
        a, b = TestClient(app), TestClient(app)
        url = "/api/v1/market/attachments"
        with patch("app.api.routes.market.SessionLocal", self.db):
            self.assertEqual(a.post(url + "/1?page=chat").status_code, 200)
            self.assertEqual(b.post(url + "/1?page=chat").status_code, 409)
            row = b.get(url + "?page=chat").json()[0]
            self.assertEqual(row["reportId"], "report-1")
            self.assertEqual(b.delete(url + "/" + str(row["id"])).status_code, 204)
            self.assertEqual(a.get(url + "?page=chat").json(), [])

    def test_stats_deduplication(self):
        with patch.object(market, "SessionLocal", self.db):
            first = market._persist_stats(1, {"total": 1})
            self.assertEqual(first, market._persist_stats(1, {"total": 1}))
            self.assertNotEqual(first, market._persist_stats(1, {"total": 2}))

    def test_search_does_not_write_index(self):
        with patch.object(hybrid, "collection") as collection, patch.object(hybrid, "embed") as embed:
            store = collection.return_value
            store.query.return_value = {"ids": [[]], "distances": [[]]}
            hybrid.semantic("question", [{"title":"title", "id":"test", "content":"body"}])
            embed.assert_called_once_with(["question"])
            store.upsert.assert_not_called()
            store.delete.assert_not_called()
            store.get.assert_not_called()
