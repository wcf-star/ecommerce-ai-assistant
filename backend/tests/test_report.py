from threading import Event
import unittest
from unittest.mock import patch
import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.session import Base
from app.models import Category
from app.services import report


class ReportTests(unittest.TestCase):
    def test_same_job(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        db = sessionmaker(engine)
        with patch.object(report, "SessionLocal", db), patch.object(report, "generate_report", return_value={"id":"ok"}) as mock:
            first = report.request_report("sample")
            self.assertEqual(first, report.request_report("sample"))
            report.run_job(first["job"])
            report.run_job(first["job"])
            self.assertEqual(report.request_report("sample", job_id=first["job"])["state"], "done")
            mock.assert_called_once()

    def test_timeout_and_retry(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        db = sessionmaker(engine)
        with db.begin() as session:
            session.add(Category(name="sample"))
        with patch.object(report, "SessionLocal", db), patch.object(report, "build_analysis", return_value={}), patch.object(report, "chat", side_effect=[httpx.ReadTimeout("slow"), "AI result"]) as chat:
            self.assertTrue(report.generate_report("sample")["fallback"])
            self.assertTrue(report.generate_report("sample")["fallback"])
            self.assertFalse(report.generate_report("sample", True)["fallback"])
            self.assertEqual(chat.call_count, 2)
