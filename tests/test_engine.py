"""Unit tests guaranteeing zero repeats, valid charts, image hashing, and weekly recap integrity."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src import charts, config, selector, weekly


class TestDailyExecutiveBrief(unittest.TestCase):
    def setUp(self) -> None:
        self.books = selector.load_json(config.BOOKS_FILE)
        self.marketing = selector.load_json(config.MARKETING_FILE)
        self.capital = selector.load_json(config.CAPITAL_FILE)

    def test_catalogs_are_substantial_and_unique(self) -> None:
        for name, data in [
            ("books", self.books),
            ("marketing", self.marketing),
            ("capital", self.capital),
        ]:
            self.assertGreaterEqual(len(data), 36, f"{name} should have at least 36 entries")
            ids = [item["id"] for item in data]
            self.assertEqual(len(ids), len(set(ids)), f"Duplicate IDs in {name}")

    def test_full_cycle_has_zero_repeats_and_clean_rollover(self) -> None:
        history = selector.default_history()
        seen_books = set()
        seen_mkt = set()
        seen_cap = set()
        last_b = last_m = last_c = None

        for _ in range(36):
            b, cyc_b = selector.pick_unique_item(self.books, history, "used_books", "books", last_b)
            m, cyc_m = selector.pick_unique_item(self.marketing, history, "used_marketing", "marketing", last_m)
            c, cyc_c = selector.pick_unique_item(self.capital, history, "used_capital", "capital", last_c)
            self.assertEqual(cyc_b, 1)
            self.assertEqual(cyc_m, 1)
            self.assertEqual(cyc_c, 1)
            self.assertNotIn(b["id"], seen_books)
            self.assertNotIn(m["id"], seen_mkt)
            self.assertNotIn(c["id"], seen_cap)
            seen_books.add(b["id"])
            seen_mkt.add(m["id"])
            seen_cap.add(c["id"])
            last_b, last_m, last_c = b["category"], m["category"], c["category"]

        # Day 37 rolls over cleanly to Cycle 2 without repeating Day 36 immediately.
        prev_book = history["used_books"][-1]
        next_book, cyc2 = selector.pick_unique_item(self.books, history, "used_books", "books", last_b)
        self.assertEqual(cyc2, 2)
        self.assertNotEqual(next_book["id"], prev_book)

    def test_svg_generators_return_valid_markup(self) -> None:
        b = self.books[0]
        m = self.marketing[0]
        c = self.capital[0]
        self.assertIn("<svg", charts.book_cover_svg(b))
        self.assertIn("<svg", charts.compounding_chart_svg(c["annual_rate_pct"]))
        self.assertIn("<svg", charts.risk_meter_svg(c["risk_score"], c["risk_tier"]))
        self.assertIn("<svg", charts.marketing_flow_svg(m))

    def test_weekly_payload_synthesis(self) -> None:
        sample = []
        for idx in range(7):
            sample.append(
                {
                    "edition_number": idx + 1,
                    "date": f"2026-12-{22 + idx:02d}",
                    "book": self.books[idx],
                    "marketing": self.marketing[idx],
                    "capital": self.capital[idx],
                }
            )
        recap = weekly.build_weekly_payload(sample, "2026-W52")
        self.assertEqual(recap["days_covered"], 7)
        self.assertEqual(recap["metrics"]["unique_books"], 7)
        self.assertEqual(recap["metrics"]["unique_marketing"], 7)
        self.assertEqual(recap["metrics"]["unique_capital"], 7)
        self.assertEqual(len(recap["top_actions"]), 5)
        self.assertEqual(recap["language"], "English")

    def test_duplicate_uploaded_image_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "book_cover.png"
            img.write_bytes(b"fake-png-content-123")
            digest = selector.sha256_file(img)
            history = selector.default_history()
            history["used_image_hashes"].append(digest)
            with self.assertRaises(ValueError):
                selector.discover_incoming_image(img, history)

    def test_single_language_config(self) -> None:
        self.assertEqual(config.LANGUAGE_CODE, "en")
        self.assertEqual(config.LANGUAGE_NAME, "English")
        self.assertEqual(config.TIMEZONE_NAME, "Asia/Kathmandu")

    def test_agent_fuzzy_deduplication(self) -> None:
        from src import agent

        past = ["The Psychology of Money", "Decoy Pricing Architecture", "Broad Index Fund Compounding (DCA)"]
        self.assertTrue(agent.is_duplicate_topic("Psychology of Money: Summary", past))
        self.assertTrue(agent.is_duplicate_topic("decoy-pricing architecture!", past))
        self.assertFalse(agent.is_duplicate_topic("Alchemy: The Dark Art of Marketing", past))

    def test_agent_bundle_validator_blocks_repeats_and_bad_rates(self) -> None:
        from src import agent

        bad = {
            "book": dict(self.books[0]),
            "marketing": dict(self.marketing[0]),
            "capital": dict(self.capital[0], annual_rate_pct=99.0),
        }
        errs = agent.validate_agent_bundle(
            bad,
            past_books=[self.books[0]["title"]],
            past_mkt=[],
            past_cap=[],
        )
        self.assertTrue(any("DUPLICATE book" in e for e in errs))
        self.assertTrue(any("annual_rate_pct" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
