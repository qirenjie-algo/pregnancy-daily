"""备孕日历测试：时间模型、内容、渲染、HTTP 与静态导出。

运行：python -m unittest discover -s tests -v
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pregnancy.content import (  # noqa: E402
    build_card,
    history_days,
    load_checklist,
    load_classroom,
    load_meals,
    markdown,
    plain_text,
)
from pregnancy.preconception import Preconception, parse_date  # noqa: E402
from pregnancy.push import build_message, dispatch  # noqa: E402

START = dt.date(2026, 12, 6)


class TestPreconception(unittest.TestCase):
    def test_first_day(self):
        day = Preconception(START, START)
        self.assertEqual(day.days, 1)
        self.assertEqual(day.label, "备孕第 1 天")
        self.assertIsNone(day.cycle_day)
        self.assertIsNone(day.phase)

    def test_days_count(self):
        day = Preconception(START, START + dt.timedelta(days=9))
        self.assertEqual(day.days, 10)
        self.assertEqual(day.label, "备孕第 10 天")

    def test_before_start(self):
        day = Preconception(START, START - dt.timedelta(days=3))
        self.assertEqual(day.days, 1)

    def test_cycle_phase(self):
        period = dt.date(2026, 12, 1)
        day = Preconception(START, dt.date(2026, 12, 14), period, 28)
        self.assertEqual(day.cycle_day, 14)
        self.assertEqual(day.phase, "排卵日前后")
        self.assertEqual(day.fertile_range, (9, 15))

        day2 = Preconception(START, dt.date(2026, 12, 18), period, 28)
        self.assertEqual(day2.phase, "黄体期")

    def test_parse(self):
        self.assertEqual(parse_date("2026-12-06"), START)
        self.assertEqual(parse_date(dt.datetime(2026, 12, 6, 9, 0)), START)


class TestContent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = {"start_date": START.isoformat(), "height_cm": 165, "pre_weight_kg": 55}
        cls.day = Preconception(START, START)

    def test_classroom(self):
        lessons = load_classroom()
        self.assertGreaterEqual(len(lessons), 20)
        tags = {item.get("tag") for item in lessons}
        self.assertIn("备孕须知", tags)
        self.assertIn("孕期知识", tags)
        for item in lessons:
            self.assertTrue(item.get("title") and item.get("hook"))
            self.assertTrue(len(item.get("sections", [])) >= 3)

    def test_meals(self):
        meals = load_meals()
        self.assertGreaterEqual(len(meals["menus"]), 5)
        for menu in meals["menus"]:
            for key in ("breakfast", "morning_snack", "lunch", "afternoon_snack", "dinner", "evening_snack"):
                self.assertTrue(menu.get(key))

    def test_checklist(self):
        checklist = load_checklist()
        self.assertGreaterEqual(len(checklist["items"]), 12)
        self.assertGreaterEqual(len(checklist["todo"]), 8)
        for item in checklist["items"]:
            self.assertTrue(item.get("group") and item.get("name"))

    def test_card(self):
        card = build_card(self.day, self.config)
        self.assertEqual(card.subject, "备孕第 1 天｜%s" % card.lesson["title"])
        self.assertEqual(len(card.diet.meals), 6)
        self.assertTrue(card.safety.get("title"))
        self.assertEqual(len(card.hacks), 2)
        self.assertEqual(len(card.checklist), 3)
        self.assertEqual(len(card.todos), 2)
        self.assertIn("BMI", card.weight_text)

    def test_lesson_mix(self):
        """备孕课为主，每 4 天插一节怀孕知识。"""
        tags = set()
        for offset in range(8):
            day = Preconception(START, START + dt.timedelta(days=offset))
            tags.add(build_card(day, self.config).lesson.get("tag"))
        self.assertIn("备孕须知", tags)
        self.assertIn("孕期知识", tags)

    def test_diet_deterministic(self):
        a = build_card(self.day, self.config).diet.meals
        b = build_card(self.day, self.config).diet.meals
        self.assertEqual(a, b)
        other = build_card(Preconception(START, START + dt.timedelta(days=1)), self.config).diet.meals
        self.assertNotEqual(a, other)

    def test_markdown(self):
        card = build_card(self.day, self.config)
        text = markdown(card, "https://example.com/prep/", {"push_image": True})
        self.assertIn("备孕第 1 天", text)
        self.assertIn("今日科普", text)
        self.assertIn("今日饮食", text)
        self.assertIn("备孕清单", text)
        self.assertNotIn("孕周", text)
        self.assertNotIn("预产期", text)
        self.assertNotIn("%s", text)
        self.assertIn("https://example.com/prep/assets/day-", text)

    def test_plain_text(self):
        card = build_card(self.day, self.config)
        text = plain_text(card)
        self.assertIn("备孕第 1 天", text)
        self.assertIn("今日科普", text)

    def test_history_days(self):
        day = Preconception(START, START + dt.timedelta(days=4))
        rows = history_days(day, load_classroom())
        self.assertEqual(len(rows), 5)
        self.assertTrue(rows[-1]["is_today"])
        self.assertEqual(rows[0]["date"], START.isoformat())

    def test_message_chunks(self):
        card = build_card(self.day, self.config)
        msg = build_message(card, self.config, "https://example.com/prep/")
        chunks = msg.chunks(3800)
        for chunk in chunks:
            self.assertLessEqual(len(chunk.encode("utf-8")), 3800)
        self.assertNotIn("![", "\n".join(chunks))

    def test_dry_run(self):
        card = build_card(self.day, self.config)
        msg = build_message(card, self.config, "")
        results = dispatch({"channels": [{"name": "t", "type": "bark", "key": "k"}]}, msg, dry_run=True)
        self.assertTrue(results[0]["ok"])


class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import app as app_module

        cls.app = app_module
        app_module.Handler.config = {
            "start_date": START.isoformat(),
            "push_time": "07:30",
            "port": 8787,
            "base_url": "",
            "channels": [],
            "_today": START.isoformat(),
        }
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app_module.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path), timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8")

    def test_home(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("备孕第 1 天", body)
        self.assertIn("今日科普", body)
        self.assertIn("备孕清单", body)
        self.assertIn("安全提醒", body)
        self.assertNotIn("孕周", body)

    def test_api(self):
        status, body = self.get("/api/today")
        data = json.loads(body)
        self.assertEqual(data["day"]["days"], 1)
        self.assertEqual(len(data["diet"]["meals"]), 6)
        self.assertTrue(data["lesson"]["title"])

    def test_history(self):
        status, body = self.get("/history")
        self.assertEqual(status, 200)
        self.assertIn("往期回顾", body)

    def test_checklist(self):
        status, body = self.get("/checklist")
        self.assertEqual(status, 200)
        self.assertIn("孕前检查", body)

    def test_day_page(self):
        status, body = self.get("/day/2026-12-06")
        self.assertEqual(status, 200)
        self.assertIn("备孕第 1 天", body)

    def test_day_out_of_range(self):
        for bad in ("/day/2026-12-07", "/day/2026-01-01", "/day/not-a-date"):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self.get(bad)
            self.assertEqual(ctx.exception.code, 404)

    def test_assets(self):
        with urllib.request.urlopen("http://127.0.0.1:%d/assets/day-6.webp" % self.port, timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            data = resp.read()
        self.assertEqual(data[:4], b"RIFF")

    def test_health(self):
        status, body = self.get("/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])


class TestExport(unittest.TestCase):
    def test_export_site(self):
        from pregnancy.site import export_site

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            stats = export_site({"start_date": START.isoformat(), "push_time": "07:30"}, out, today=START)
            self.assertTrue((out / "index.html").exists())
            self.assertTrue((out / "day" / "2026-12-06.html").exists())
            self.assertTrue((out / "history.html").exists())
            self.assertTrue((out / "checklist.html").exists())
            self.assertTrue((out / "assets" / "day-6.webp").exists())
            self.assertGreaterEqual(stats["pages"], 6)

            index = (out / "index.html").read_text(encoding="utf-8")
            self.assertNotIn('href="/', index)
            self.assertNotIn('src="/', index)
            self.assertIn('src="assets/day-', index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
