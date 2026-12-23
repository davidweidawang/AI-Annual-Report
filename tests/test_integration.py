from pathlib import Path
from datetime import timezone
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1] / "skills/ai-annual-report"
sys.path.insert(0, str(ROOT / "scripts"))
import collect
import render
import weave


class Integration(unittest.TestCase):
    def setUp(self):
        self.rows, self.links = weave.sample(render.ASSETS)
        self.story = json.loads((render.ASSETS / "research.json").read_text("utf-8"))

    def test_messages_and_events(self):
        self.assertEqual(len(self.rows), 59)
        self.assertEqual(sum(row["source"] == "codex" for row in self.rows), 17)
        result = weave.join(self.story, self.rows, self.links)
        render.validate(result)
        self.assertEqual(len(result["events"]), 48)
        self.assertEqual(result["events"][21]["sources"], ["ChatGPT", "Codex"])
        self.assertEqual(len(result["threads"]), 3)
        self.assertEqual({r["ref"] for r in self.rows},
                         {ref for refs in self.links["events"].values() for ref in refs})
        public = render.report(result)
        for row in self.rows:
            self.assertNotIn(row["ref"], public)
        self.assertNotIn("rollout-demo", public)
        self.assertNotIn(self.rows[1]["text"], render.text_report(result))

    def test_same_message_twice(self):
        self.links["events"]["E02"] = self.links["events"]["E01"]
        with self.assertRaises(ValueError):
            weave.join(self.story, self.rows, self.links)

    def test_cross_source_requires_both(self):
        self.links["threads"][0]["refs"] = ["E01", "E02"]
        with self.assertRaises(ValueError):
            weave.join(self.story, self.rows, self.links)

    def test_quote_matches_source(self):
        self.story["events"][0]["prompts"]["ChatGPT"] = "invented quotation"
        with self.assertRaises(ValueError):
            weave.join(self.story, self.rows, self.links)

    def test_missing_and_out_of_range(self):
        with self.assertRaises(ValueError):
            weave.join(self.story, self.rows[:-1], self.links)
        with self.assertRaises(ValueError):
            weave.join(dict(self.story, year=2024), self.rows, self.links)

    def test_split_archive_and_rollouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            data = render.ASSETS / "example"
            archive = folder / "test.zip"
            records = json.loads((data / "conversations.json").read_text("utf-8"))
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("conversations-001.json", json.dumps(records[:22]))
                z.writestr("export/conversations_002.json", json.dumps(records[21:]))
                z.writestr("private.json", "ignore this")
            sub = folder / "specific"
            sub.mkdir()
            (sub / "rollout-1.jsonl").write_bytes((data / "rollout-demo.jsonl").read_bytes())
            (sub / "ignore.jsonl").write_text("not a session", "utf-8")
            rows, counts = collect.shortlist(collect.selected([archive], [], [folder]), 2025, 12, timezone.utc)
            self.assertEqual(counts["疑似重复"], 1)
            self.assertEqual([r["ref"] for r in rows], [r["ref"] for r in self.rows])

    def test_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            records = folder / "records.jsonl"
            result = folder / "report.txt"
            subprocess.run([sys.executable, "-B", "scripts/collect.py", "--year", "2025", "--tz", "UTC",
                            "--chatgpt", "assets/example/conversations.json",
                            "--codex", "assets/example/rollout-demo.jsonl", "--out", str(records)],
                           check=True, capture_output=True, cwd=ROOT)
            subprocess.run([sys.executable, "-B", "scripts/render.py", "--input", "assets/research.json",
                            "--records", str(records), "--links", "assets/example/links.json",
                            "--out", str(result)], check=True, capture_output=True, cwd=ROOT)
            self.assertIn("六月 · ChatGPT + Codex", result.read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
